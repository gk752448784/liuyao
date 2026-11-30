"""Local coin casting, Xiao Liuren (6/9-palace) and durable SQLite records."""
from datetime import datetime
import json
from pathlib import Path
import secrets
import sqlite3
from lunar import lunar_time_info
from chenggu import compute_chenggu, get_verse
from daliuren import compute_daliuren, BRANCHES as DLR_BRANCHES


NAMES = {6: '老阴 · 动爻', 7: '少阳', 8: '少阴', 9: '老阳 · 动爻'}
POSITIONS = ['初爻', '二爻', '三爻', '四爻', '五爻', '上爻']

PALACES_6 = ['大安', '留连', '速喜', '赤口', '小吉', '空亡']
PALACES_9 = ['大安', '留连', '速喜', '赤口', '小吉', '空亡', '病符', '桃花', '天德']
XLR_MODES = {6: PALACES_6, 9: PALACES_9}
XLR_METHODS = {
    'time': '时间起课（离线农历月、日、时辰）',
    'numbers': '报数起课（手动输入三个正整数）',
    'random': '随机起课（操作系统加密随机源独立抽取三数）',
}


def toss():
    return [2 + secrets.randbelow(2) for _ in range(3)]


def line(value):
    return '━━━━━━━' if value % 2 else '━━━　━━━'


def random_xlr_numbers(mode=9):
    palaces = XLR_MODES.get(int(mode))
    if not palaces:
        raise ValueError('宫制仅支持 6（传统六宫）或 9（道家九宫）')
    return [1 + secrets.randbelow(len(palaces)) for _ in range(3)]


def compute_xiaoliuren(numbers, mode=9):
    palaces = XLR_MODES.get(int(mode))
    if not palaces:
        raise ValueError('宫制仅支持 6（传统六宫）或 9（道家九宫）')
    if len(numbers) != 3 or any(type(n) is not int or n < 1 for n in numbers):
        raise ValueError('起课需要三个正整数（≥ 1）')
    total = len(palaces)
    idx1 = (numbers[0] - 1) % total
    idx2 = (idx1 + numbers[1] - 1) % total
    idx3 = (idx2 + numbers[2] - 1) % total
    return [palaces[idx1], palaces[idx2], palaces[idx3]]


def export_text(record):
    kind = record.get('kind', 'liuyao')
    if kind == 'xiaoliuren':
        return _export_xiaoliuren(record)
    if kind == 'chenggu':
        return _export_chenggu(record)
    if kind == 'daliuren':
        return _export_daliuren(record)
    return _export_liuyao(record)


def _export_liuyao(record):
    lines = [f"问题：{record['question'] or '未填写'}", f"起卦时间：{record['started']}",
             '方式：程序模拟三枚独立、公平硬币；数字面=2，另一面=3。',
             '顺序：第一次为初爻（最下），第六次为上爻（最上）。',
             '规则：6=老阴（变阳），7=少阳，8=少阴，9=老阳（变阴）。', '']
    for i, coins in enumerate(record['casts']):
        faces = '、'.join('数字面(2)' if x == 2 else '另一面(3)' for x in coins)
        lines.append(f'第{i + 1}次 / {POSITIONS[i]}：{faces}；合计 {sum(coins)}，{NAMES[sum(coins)]}')
    values = [sum(c) for c in record['casts']]
    lines.extend(['', '六次结果（从下往上）：' + '、'.join(map(str, values)),
                  f"状态：{'已完成' if len(values) == 6 else f'未完成（{len(values)}/6）'}"])
    if len(values) == 6:
        lines.extend(['', '卦象（从上往下）：', '本卦　　　　　变卦'])
        for v in reversed(values):
            changed = {6: 7, 9: 8}.get(v, v)
            lines.append(f'{line(v)}　 {line(changed)}' + ('　动' if v in (6, 9) else ''))
        lines.extend(['', '请依据以上原始记录排盘并解释，说明采用的历法和换日规则；不确定处请明确指出。',
                      '注：传统术数推演仅供文化研究与娱乐参考，请理性看待，不作为现实决策依据。'])
    return '\n'.join(lines)


def _export_xiaoliuren(record):
    mode = int(record['mode'])
    palaces = XLR_MODES[mode]
    mode_name = '道家九宫小六壬' if mode == 9 else '传统六宫小六壬'
    method = record['method']
    numbers = record['numbers']
    steps = record['steps']
    lines = [
        f"问题：{record['question'] or '未填写'}",
        f"起课时间：{record['started']}",
        f"宫制：{mode_name}（{' → '.join(palaces)}）",
        f"方式：{XLR_METHODS.get(method, method)}",
    ]
    if record.get('meta'):
        lines.append(f"历法换算：{record['meta']}（按本地公历日界与时辰）")
    lines.extend([
        f"起课三数：{'、'.join(map(str, numbers))}",
        '',
        '三步落宫：',
        f"初传（第一数 {numbers[0]}）：{steps[0]}",
        f"中传（第二数 {numbers[1]}）：{steps[1]}",
        f"末传（第三数 {numbers[2]}）：{steps[2]}",
        '',
        f"结果：{' → '.join(steps)}（终宫：{steps[2]}）",
        '',
        '请依据以上小六壬原始记录进行解读，结合三传宫位与生克关系说明思路；不确定处请明确指出。',
        '注：传统术数推演仅供文化研究与娱乐参考，请理性看待，不作为现实决策依据。',
    ])
    return '\n'.join(lines)


def _export_chenggu(record):
    pillars = record['pillars']
    lines = [
        f"备注/姓名：{record['question'] or '未填写'}",
        f"记录时间：{record['started']}",
        f"出生信息：{record['source_label']}",
        f"性别选项：{record.get('gender', '通用')}",
        '',
        '四项骨重明细（袁天罡称骨表）：',
    ]
    for p in pillars:
        lines.append(f"{p['name']}（{p['label']}）：{p['text']}")
    verse = record.get('verse') or get_verse(record['total_qian'])
    lines.extend([
        '',
        f"总骨重：{record['total_text']}（合 {record['total_qian'] / 10:.1f} 两）",
        f"传统称骨歌：{verse}",
        '',
        '请依据以上称骨原始明细与称骨歌，给出白话解读；若男命/女命版本存在差异请一并说明。',
        '注：传统术数推演仅供文化研究与娱乐参考，请理性看待，不作为现实决策依据。',
    ])
    return '\n'.join(lines)


def _export_daliuren(record):
    p = record['pillars']
    sike_upper = '　'.join(k['upper'] for k in reversed(record['sike']))
    sike_lower = '　'.join(k['lower'] for k in reversed(record['sike']))
    sike_gen = '　'.join(k['general'] for k in reversed(record['sike']))
    lines = [
        f"问题：{record['question'] or '未填写'}",
        f"起课时间：{record['started']}",
        f"四柱：{p[0]}年　{p[1]}月　{p[2]}日　{p[3]}时（旬空：{'、'.join(record['xunkong'])}）",
        f"月将占时：{record['yue_jiang']}将（{record['yue_jiang_name']}）加{record['zhan_shi']}时 · {record['guiren_mode']} · 课体：{record['keti']}",
        '历法规则：节气换月、中气换月将（天文黄经推算），九宗门按《大六壬指南》取三传。',
        '',
        '四课（自右向左：一课至四课）：',
        f'天将：{sike_gen}',
        f'上神：{sike_upper}',
        f'下神：{sike_lower}',
        '',
        '三传：',
    ]
    for s in record['sanchuan']:
        kong = '（空）' if s['kong'] else ''
        lines.append(f"{s['stage']}：{s['liuqin']} {s['branch']} · {s['general']}{kong}")
    sky_pairs = '、'.join(f"{DLR_BRANCHES[i]}上{record['sky_board'][i]}({record['generals_by_earth'][i]})" for i in range(12))
    lines.extend([
        '',
        f'天地盘（地盘上临天盘与天将）：{sky_pairs}',
        '',
        '请依据以上大六壬排盘进行断课解读，结合课体、四课、三传、天将与神煞说明思路；不确定处请明确指出。',
        '注：传统术数推演仅供文化研究与娱乐参考，请理性看待，不作为现实决策依据。',
    ])
    return '\n'.join(lines)


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.path), timeout=5)
        self.db.execute('CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, '
                        'question TEXT NOT NULL, started TEXT NOT NULL, casts TEXT NOT NULL)')
        cols = {r[1] for r in self.db.execute('PRAGMA table_info(records)')}
        if 'kind' not in cols:
            self.db.execute("ALTER TABLE records ADD COLUMN kind TEXT NOT NULL DEFAULT 'liuyao'")
        if 'payload' not in cols:
            self.db.execute("ALTER TABLE records ADD COLUMN payload TEXT NOT NULL DEFAULT ''")
        self.db.commit()

    def records(self):
        items = []
        for r in self.db.execute(
            'SELECT id, question, started, casts, kind, payload FROM records ORDER BY id DESC'
        ):
            kind = r[4] or 'liuyao'
            if kind == 'xiaoliuren':
                data = json.loads(r[5])
                items.append(dict(
                    id=r[0],
                    kind='xiaoliuren',
                    question=r[1],
                    started=r[2],
                    casts=[],
                    mode=data['mode'],
                    method=data['method'],
                    numbers=data['numbers'],
                    steps=data['steps'],
                    meta=data.get('meta', ''),
                ))
            elif kind == 'chenggu':
                data = json.loads(r[5])
                items.append(dict(
                    id=r[0],
                    kind='chenggu',
                    question=r[1],
                    started=r[2],
                    casts=[],
                    **data,
                ))
            elif kind == 'daliuren':
                data = json.loads(r[5])
                items.append(dict(
                    id=r[0],
                    kind='daliuren',
                    question=r[1],
                    started=r[2],
                    casts=[],
                    **data,
                ))
            else:
                items.append(dict(
                    id=r[0],
                    kind='liuyao',
                    question=r[1],
                    started=r[2],
                    casts=json.loads(r[3]),
                ))
        return items

    def append(self, record, question, coins):
        if len(coins) != 3 or any(type(c) is not int or c not in (2, 3) for c in coins):
            raise ValueError('每次必须包含三枚硬币，每枚取值为 2 或 3')
        if record is not None and len(record['casts']) >= 6:
            raise ValueError('此卦已完成，请新起一卦')
        casts = (record['casts'] if record else []) + [list(coins)]
        started = record['started'] if record else datetime.now().astimezone().isoformat(timespec='seconds')
        question = record['question'] if record else question.strip()
        with self.db:
            if record:
                row = self.db.execute('UPDATE records SET casts=? WHERE id=? AND casts=?',
                                      (json.dumps(casts), record['id'], json.dumps(record['casts'])))
                if row.rowcount != 1:
                    raise ValueError('记录已被其他窗口更新，请重启后继续')
                record_id = record['id']
            else:
                record_id = self.db.execute(
                    "INSERT INTO records(question, started, casts, kind, payload) VALUES (?, ?, ?, 'liuyao', '')",
                    (question, started, json.dumps(casts)),
                ).lastrowid
        return dict(id=record_id, kind='liuyao', question=question, started=started, casts=casts)

    def add_xiaoliuren(self, question, mode, method, numbers=None, now=None):
        mode = int(mode)
        if method not in XLR_METHODS:
            raise ValueError('不支持的起课方式')
        dt = now or datetime.now().astimezone()
        started = dt.isoformat(timespec='seconds')
        meta = ''
        if method == 'time':
            info = lunar_time_info(dt)
            numbers = info['numbers']
            meta = info['label']
        elif method == 'random':
            numbers = random_xlr_numbers(mode)
        else:
            if numbers is None:
                raise ValueError('请输入三个正整数')
        steps = compute_xiaoliuren(numbers, mode)
        payload = dict(mode=mode, method=method, numbers=list(numbers), steps=steps, meta=meta)
        question = question.strip()
        with self.db:
            record_id = self.db.execute(
                "INSERT INTO records(question, started, casts, kind, payload) VALUES (?, ?, '[]', 'xiaoliuren', ?)",
                (question, started, json.dumps(payload, ensure_ascii=False)),
            ).lastrowid
        return dict(
            id=record_id,
            kind='xiaoliuren',
            question=question,
            started=started,
            casts=[],
            mode=mode,
            method=method,
            numbers=list(numbers),
            steps=steps,
            meta=meta,
        )

    def add_chenggu(self, question, calendar, year, month, day, shichen, gender='通用', now=None):
        result = compute_chenggu(calendar, int(year), int(month), int(day), int(shichen))
        result['gender'] = gender
        dt = now or datetime.now().astimezone()
        started = dt.isoformat(timespec='seconds')
        question = question.strip()
        with self.db:
            record_id = self.db.execute(
                "INSERT INTO records(question, started, casts, kind, payload) VALUES (?, ?, '[]', 'chenggu', ?)",
                (question, started, json.dumps(result, ensure_ascii=False)),
            ).lastrowid
        return dict(id=record_id, kind='chenggu', question=question, started=started, casts=[], **result)

    def add_daliuren(self, question, dt=None, yue_jiang_override=None, is_day_override=None):
        target = dt or datetime.now().astimezone()
        chart = compute_daliuren(target, yue_jiang_override=yue_jiang_override, is_day_override=is_day_override)
        started = target.isoformat(timespec='seconds')
        question = question.strip()
        with self.db:
            record_id = self.db.execute(
                "INSERT INTO records(question, started, casts, kind, payload) VALUES (?, ?, '[]', 'daliuren', ?)",
                (question, started, json.dumps(chart, ensure_ascii=False)),
            ).lastrowid
        return dict(id=record_id, kind='daliuren', question=question, started=started, casts=[], **chart)

    def delete(self, record_id):
        with self.db:
            row = self.db.execute('DELETE FROM records WHERE id=?', (record_id,))
        return row.rowcount == 1

    def clear(self):
        with self.db:
            row = self.db.execute('DELETE FROM records')
        return row.rowcount

    def close(self):
        self.db.close()
