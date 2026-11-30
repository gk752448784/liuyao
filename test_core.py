import itertools
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from core import Store, toss, export_text, compute_xiaoliuren
from chenggu import compute_chenggu, format_weight, YEAR_WEIGHTS
from daliuren import compute_daliuren, _compute_sanchuan, JIGONG
from lunar import solar_to_lunar, shichen_index, lunar_time_info


class CoreTests(unittest.TestCase):
    def test_eight_coin_outcomes(self):
        counts = {6: 0, 7: 0, 8: 0, 9: 0}
        for bits in itertools.product((0, 1), repeat=3):
            with patch('core.secrets.randbelow', side_effect=bits):
                coins = toss()
            self.assertEqual(coins, [2 + b for b in bits])
            counts[sum(coins)] += 1
        self.assertEqual(counts, {6: 1, 7: 3, 8: 3, 9: 1})

    def test_persistence_export_and_limits(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'records.sqlite3'
            store = Store(path)
            record = store.append(None, '测试问题', [2, 2, 2])
            store.close()
            store = Store(path)
            record = store.records()[0]
            self.assertEqual(record['casts'], [[2, 2, 2]])
            for coins in ([3, 3, 3], [2, 2, 3], [2, 3, 3], [2, 2, 3], [2, 3, 3]):
                record = store.append(record, '不能改问题', coins)
            text = export_text(record)
            self.assertIn('测试问题', text)
            self.assertIn('6、9、7、8、7、8', text)
            self.assertIn('初爻：数字面(2)、数字面(2)、数字面(2)', text)
            self.assertIn('上爻：', text)
            self.assertIn('已完成', text)
            self.assertIsNotNone(datetime.fromisoformat(record['started']).utcoffset())
            with self.assertRaises(ValueError):
                store.append(record, '', [2, 2, 2])
            with self.assertRaises(ValueError):
                store.append(None, '', [2, 3, 4])
            self.assertEqual(len(store.records()), 1)
            store.close()

    def test_stale_record_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / 'records.sqlite3')
            old = store.append(None, '', [2, 2, 2])
            store.append(old, '', [3, 3, 3])
            with self.assertRaises(ValueError):
                store.append(old, '', [2, 3, 3])
            self.assertEqual(len(store.records()[0]['casts']), 2)
            store.close()

    def test_delete_and_clear(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / 'records.sqlite3')
            first = store.append(None, '第一卦', [2, 2, 2])
            second = store.append(None, '第二卦', [3, 3, 3])
            third = store.append(None, '第三卦', [2, 2, 3])
            self.assertTrue(store.delete(second['id']))
            self.assertFalse(store.delete(second['id']))
            self.assertEqual([r['id'] for r in store.records()], [third['id'], first['id']])
            self.assertEqual(store.clear(), 2)
            self.assertEqual(store.records(), [])
            self.assertEqual(store.clear(), 0)
            store.close()

    def test_lunar_calendar_known_dates(self):
        self.assertEqual(solar_to_lunar(date(2024, 2, 10)), (2024, 1, 1, False))
        self.assertEqual(solar_to_lunar(date(2025, 1, 29)), (2025, 1, 1, False))
        self.assertEqual(solar_to_lunar(date(2025, 7, 25)), (2025, 6, 1, True))
        self.assertEqual(solar_to_lunar(date(2026, 2, 17)), (2026, 1, 1, False))
        self.assertEqual(solar_to_lunar(date(2026, 11, 30)), (2026, 10, 22, False))
        self.assertEqual(shichen_index(23), 1)
        self.assertEqual(shichen_index(0), 1)
        self.assertEqual(shichen_index(15), 9)
        info = lunar_time_info(datetime(2026, 11, 30, 15, 14, tzinfo=timezone(timedelta(hours=8))))
        self.assertEqual(info['numbers'], [10, 22, 9])
        self.assertIn('十月廿二', info['label'])
        self.assertIn('申时', info['label'])

    def test_xiaoliuren_math_persistence_and_export(self):
        self.assertEqual(compute_xiaoliuren([1, 1, 1], 6), ['大安', '大安', '大安'])
        self.assertEqual(compute_xiaoliuren([3, 5, 2], 6), ['速喜', '大安', '留连'])
        self.assertEqual(compute_xiaoliuren([7, 2, 2], 9), ['病符', '桃花', '天德'])
        self.assertEqual(compute_xiaoliuren([9, 1, 1], 9), ['天德', '天德', '天德'])
        with self.assertRaises(ValueError):
            compute_xiaoliuren([0, 1, 1], 9)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'records.sqlite3'
            # Simulate legacy DB without kind/payload columns
            legacy = sqlite3.connect(str(path))
            legacy.execute('CREATE TABLE records (id INTEGER PRIMARY KEY, question TEXT NOT NULL, started TEXT NOT NULL, casts TEXT NOT NULL)')
            legacy.execute("INSERT INTO records VALUES (1, '旧六爻', '2026-11-30T10:00:00+08:00', '[[2,2,2]]')")
            legacy.commit()
            legacy.close()

            store = Store(path)
            dt = datetime(2026, 11, 30, 15, 14, tzinfo=timezone(timedelta(hours=8)))
            r_time = store.add_xiaoliuren('出行顺利吗', 9, 'time', now=dt)
            r_num = store.add_xiaoliuren('报数测试', 6, 'numbers', numbers=[3, 5, 2], now=dt)
            r_rand = store.add_xiaoliuren('随机测试', 9, 'random', now=dt)
            self.assertEqual(r_time['numbers'], [10, 22, 9])
            self.assertEqual(r_num['steps'], ['速喜', '大安', '留连'])
            self.assertEqual(len(r_rand['steps']), 3)
            text = export_text(r_time)
            self.assertIn('道家九宫小六壬', text)
            self.assertIn('十月廿二', text)
            self.assertIn('病符 → 桃花 → 天德', text)
            records = store.records()
            self.assertEqual(len(records), 4)
            self.assertEqual(records[-1]['kind'], 'liuyao')
            self.assertEqual(records[0]['kind'], 'xiaoliuren')
            store.close()

    def test_chenggu_calculation_and_storage(self):
        self.assertEqual(len(YEAR_WEIGHTS), 60)
        self.assertEqual(format_weight(21), '二两一钱')
        self.assertEqual(format_weight(40), '四两')
        self.assertEqual(format_weight(8), '八钱')
        # 2026-11-30 申时(9) -> 丙午(13) + 十月(8) + 廿二(9) + 申时(8) = 38 (三两八钱)
        res = compute_chenggu('solar', 2026, 11, 30, 9)
        self.assertEqual(res['total_qian'], 38)
        self.assertEqual(res['total_text'], '三两八钱')
        self.assertEqual(res['pillars'][0]['label'], '丙午年')
        with self.assertRaises(ValueError):
            compute_chenggu('solar', 2026, 2, 30, 1)
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / 'records.sqlite3')
            rec = store.add_chenggu('演示称骨', 'solar', 2026, 11, 30, 9, gender='男命')
            self.assertEqual(rec['kind'], 'chenggu')
            self.assertEqual(rec['total_text'], '三两八钱')
            text = export_text(rec)
            self.assertIn('丙午年', text)
            self.assertIn('三两八钱', text)
            self.assertIn('男命', text)
            loaded = store.records()[0]
            self.assertEqual(loaded['kind'], 'chenggu')
            self.assertEqual(loaded['total_qian'], 38)
            store.close()

    def test_daliuren_all_720_and_storage(self):
        ketis = set()
        for day_idx in range(60):
            day_s, day_b = day_idx % 10, day_idx % 12
            g = JIGONG[day_s]
            for offset in range(12):
                sky = lambda eb, o=offset: (eb + o) % 12
                earth = lambda sb, o=offset: (sb - o) % 12
                c1 = sky(g)
                c2 = sky(c1)
                c3 = sky(day_b)
                c4 = sky(c3)
                sc, kt = _compute_sanchuan(day_s, day_b, offset, 0, sky, earth,
                                           [(c1, g), (c2, c1), (c3, day_b), (c4, c3)])
                self.assertEqual(len(sc), 3)
                ketis.add(kt)
        for must_have in ('重审', '元首', '比用', '涉害', '遥克·蒿矢', '昴星·虎视', '别责', '八专', '伏吟', '返吟'):
            self.assertIn(must_have, ketis)

        dt = datetime(2026, 11, 30, 15, 14, tzinfo=timezone(timedelta(hours=8)))
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / 'records.sqlite3')
            rec = store.add_daliuren('项目推进如何', dt=dt)
            self.assertEqual(rec['pillars'], ['丙午', '己亥', '戊申', '庚申'])
            self.assertEqual(rec['yue_jiang'], '寅')
            self.assertEqual(rec['zhan_shi'], '申')
            self.assertEqual(rec['keti'], '返吟·比用')
            self.assertEqual([s['branch'] for s in rec['sanchuan']], ['寅', '申', '寅'])
            text = export_text(rec)
            self.assertIn('寅将（功曹）加申时', text)
            self.assertIn('返吟·比用', text)
            self.assertIn('官鬼 寅 · 后（空）', text)
            loaded = store.records()[0]
            self.assertEqual(loaded['kind'], 'daliuren')
            store.close()


if __name__ == '__main__':
    unittest.main()
