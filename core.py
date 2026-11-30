"""Local coin casting and durable records. No divination interpretation."""
from datetime import datetime
import json
from pathlib import Path
import secrets
import sqlite3


NAMES = {6: '老阴 · 动爻', 7: '少阳', 8: '少阴', 9: '老阳 · 动爻'}
POSITIONS = ['初爻', '二爻', '三爻', '四爻', '五爻', '上爻']


def toss():
    return [2 + secrets.randbelow(2) for _ in range(3)]


def line(value):
    return '━━━━━━━' if value % 2 else '━━━　━━━'


def export_text(record):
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
        lines.extend(['', '请依据以上原始记录排盘并解释，说明采用的历法和换日规则；不确定处请明确指出。'])
    return '\n'.join(lines)


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.path), timeout=5)
        self.db.execute('CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, '
                        'question TEXT NOT NULL, started TEXT NOT NULL, casts TEXT NOT NULL)')
        self.db.commit()

    def records(self):
        return [dict(id=r[0], question=r[1], started=r[2], casts=json.loads(r[3]))
                for r in self.db.execute('SELECT id, question, started, casts FROM records ORDER BY id DESC')]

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
                record_id = self.db.execute('INSERT INTO records(question, started, casts) VALUES (?, ?, ?)',
                                            (question, started, json.dumps(casts))).lastrowid
        return dict(id=record_id, question=question, started=started, casts=casts)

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
