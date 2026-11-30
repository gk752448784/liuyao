"""Exercise Tkinter UI buttons, clipboard, persistence, delete and clear."""
from pathlib import Path
import tempfile
import tkinter as tk
from unittest.mock import patch
from core import Store
from liuyao_win import LiuyaoApp


with tempfile.TemporaryDirectory() as folder:
    root = tk.Tk()
    path = Path(folder) / 'records.sqlite3'
    store = Store(path)
    app = LiuyaoApp(root, store)
    root.update()

    assert app.copy_button['state'] == 'disabled'
    assert app.delete_button['state'] == 'disabled'
    assert app.clear_button['state'] == 'disabled'

    app.question_var.set('未来三个月，学习计划进展如何？')
    outcomes = [[2, 2, 2], [3, 3, 3], [2, 2, 3], [2, 3, 3], [3, 3, 3], [2, 2, 2]]
    with patch('liuyao_win.toss', side_effect=outcomes):
        for _ in range(6):
            app.cast()
            root.update()

    assert app.cast_button['state'] == 'disabled'
    assert app.question['state'] == 'readonly'
    assert app.copy_button['state'] == 'normal'
    assert len(store.records()) == 1
    assert app.rows[0][3]['text'] == '6 · 老阴 · 动爻'
    assert app.rows[5][3]['text'] == '6 · 老阴 · 动爻'

    app.copy()
    clipboard = root.clipboard_get()
    assert '6、9、7、8、9、6' in clipboard
    assert '未来三个月' in clipboard

    app.new()
    assert app.delete_button['state'] == 'disabled'
    assert app.clear_button['state'] == 'normal'
    app.question_var.set('未完成恢复测试')
    app.cast()
    assert len(store.records()) == 2
    root.destroy()
    store.close()

    # Restart and verify restoration + delete + clear
    root2 = tk.Tk()
    store = Store(path)
    restored = LiuyaoApp(root2, store)
    root2.update()
    assert restored.question_var.get() == '未完成恢复测试'
    assert len(restored.current['casts']) == 1
    assert restored.cast_button['state'] == 'normal'
    restored.cast()
    assert len(restored.current['casts']) == 2

    with patch.object(restored, 'confirm', return_value=False):
        restored.delete_current()
    assert len(store.records()) == 2

    with patch.object(restored, 'confirm', return_value=True):
        restored.delete_current()
    assert len(store.records()) == 1
    assert restored.question_var.get() == '未来三个月，学习计划进展如何？'

    with patch.object(restored, 'confirm', return_value=False):
        restored.clear_all()
    assert len(store.records()) == 1

    with patch.object(restored, 'confirm', return_value=True):
        restored.clear_all()
    assert len(store.records()) == 0
    assert restored.current is None
    assert restored.question_var.get() == ''
    assert not restored.delete_button['state'] == 'normal'
    assert restored.clear_button['state'] == 'disabled'

    # Exercise Xiao Liuren on Tkinter UI
    restored.switch_tab('xiaoliuren')
    restored.set_xlr_mode(9)
    restored.set_xlr_method('numbers')
    restored.xlr_question_var.set('Tkinter 九宫测试')
    for v, val in zip(restored.xlr_num_vars, ('7', '2', '2')):
        v.set(val)
    restored.cast_xlr()
    root2.update()
    assert len(store.records()) == 1
    assert restored.current['steps'] == ['病符', '桃花', '天德']
    restored.copy()
    xlr_clip = root2.clipboard_get()
    assert '道家九宫小六壬' in xlr_clip
    assert '病符 → 桃花 → 天德' in xlr_clip

    # Exercise Chenggu on Tkinter UI
    restored.switch_tab('chenggu')
    restored.cg_question_var.set('Tkinter 称骨测试')
    restored.cg_year_var.set('2026')
    restored.cg_month_var.set('11')
    restored.cg_day_var.set('30')
    restored.cg_shichen_var.set(restored.cg_shichen_options[8])
    restored.cast_cg()
    root2.update()
    assert len(store.records()) == 2
    assert restored.current['total_text'] == '三两八钱'
    restored.copy()
    cg_clip = root2.clipboard_get()
    assert '三两八钱' in cg_clip

    # Exercise Da Liuren on Tkinter UI
    restored.switch_tab('daliuren')
    restored.set_dlr_mode('custom')
    restored.dlr_question_var.set('Tkinter 大六壬测试')
    restored.dlr_year_var.set('2026')
    restored.dlr_month_var.set('11')
    restored.dlr_day_var.set('30')
    restored.dlr_hour_var.set('15')
    restored.cast_dlr()
    root2.update()
    assert len(store.records()) == 3
    assert restored.current['keti'] == '返吟·比用'
    restored.copy()
    dlr_clip = root2.clipboard_get()
    assert '寅将（功曹）加申时' in dlr_clip

    root2.destroy()
    store.close()
    print('PASS: Tkinter 六爻 + 小六壬 + 称骨 + 大六壬全部通过。')
