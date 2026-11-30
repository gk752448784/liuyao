import itertools
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from core import Store, toss, export_text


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


if __name__ == '__main__':
    unittest.main()
