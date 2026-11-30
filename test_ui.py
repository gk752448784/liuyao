"""Exercise actual GTK button signals, clipboard and record restoration."""
from pathlib import Path
import tempfile
from unittest.mock import patch
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib
from core import Store
from liuyao import Window, CSS


def drain():
    while Gtk.events_pending():
        Gtk.main_iteration_do(False)


with tempfile.TemporaryDirectory() as folder:
    app = Gtk.Application(application_id='local.tools.liuyao.test')
    app.register(None)
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, 600)
    path = Path(folder) / 'records.sqlite3'
    store = Store(path)
    window = Window(app, store)
    window.show_all()
    drain()
    assert not window.copy_button.get_sensitive()
    assert not window.delete_button.get_sensitive()
    assert not window.clear_button.get_sensitive()
    window.question.set_text('未来三个月，学习计划进展如何？')
    outcomes = [[2, 2, 2], [3, 3, 3], [2, 2, 3], [2, 3, 3], [3, 3, 3], [2, 2, 2]]
    with patch('liuyao.toss', side_effect=outcomes):
        for _ in range(6):
            window.cast_button.clicked()
            drain()
    assert not window.cast_button.get_sensitive()
    assert not window.question.get_editable()
    assert window.copy_button.get_sensitive()
    assert len(store.records()) == 1
    window.copy_button.clicked()
    clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text()
    assert '6、9、7、8、9、6' in clipboard
    assert '未来三个月' in clipboard
    assert window.rows[0][3].get_text() == '6 · 老阴 · 动爻'
    assert window.rows[5][3].get_text() == '6 · 老阴 · 动爻'
    loop = GLib.MainLoop()
    GLib.timeout_add(150, lambda: (loop.quit(), False)[1])
    loop.run()
    pixbuf = Gdk.pixbuf_get_from_window(window.get_window(), 0, 0, window.get_allocated_width(), window.get_allocated_height())
    pixbuf.savev('/tmp/liuyao-ui.png', 'png', [], [])
    window.new()
    window.question.set_text('未完成恢复测试')
    window.cast_button.clicked()
    assert len(store.records()) == 2
    window.history.select_row(window.history.get_row_at_index(1))
    assert len(window.current['casts']) == 6
    window.destroy()
    store.close()
    store = Store(path)
    restored = Window(app, store)
    restored.show_all()
    drain()
    assert restored.question.get_text() == '未完成恢复测试'
    assert len(restored.current['casts']) == 1
    assert restored.cast_button.get_sensitive()
    restored.cast_button.clicked()
    assert len(restored.current['casts']) == 2
    assert restored.delete_button.get_sensitive()
    assert restored.clear_button.get_sensitive()
    restored.new()
    assert not restored.delete_button.get_sensitive()
    assert restored.clear_button.get_sensitive()
    restored.history.select_row(restored.history.get_row_at_index(0))
    drain()
    with patch.object(restored, 'confirm', return_value=False):
        restored.delete_button.clicked()
        drain()
    assert len(store.records()) == 2
    with patch.object(restored, 'confirm', return_value=True):
        restored.delete_button.clicked()
        drain()
    assert len(store.records()) == 1
    assert restored.question.get_text() == '未来三个月，学习计划进展如何？'
    with patch.object(restored, 'confirm', return_value=False):
        restored.clear_button.clicked()
        drain()
    assert len(store.records()) == 1
    with patch.object(restored, 'confirm', return_value=True):
        restored.clear_button.clicked()
        drain()
    assert len(store.records()) == 0
    assert restored.current is None
    assert restored.question.get_text() == ''
    assert not restored.delete_button.get_sensitive()
    assert not restored.clear_button.get_sensitive()

    # Exercise Xiao Liuren (9-palace numbers + 6-palace random + clipboard + screenshot)
    restored.tab_xlr.set_active(True)
    drain()
    restored.xlr_m_num.set_active(True)
    drain()
    restored.xlr_question.set_text('今天下午出发是否顺利？')
    for entry, val in zip(restored.xlr_num_entries, ('7', '2', '2')):
        entry.set_text(val)
    restored.xlr_cast_button.clicked()
    drain()
    assert len(store.records()) == 1
    assert restored.current['kind'] == 'xiaoliuren'
    assert restored.current['steps'] == ['病符', '桃花', '天德']
    assert restored.xlr_copy_button.get_sensitive()
    restored.xlr_copy_button.clicked()
    xlr_clip = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text()
    assert '道家九宫小六壬' in xlr_clip
    assert '病符 → 桃花 → 天德' in xlr_clip
    loop2 = GLib.MainLoop()
    GLib.timeout_add(150, lambda: (loop2.quit(), False)[1])
    loop2.run()
    pixbuf2 = Gdk.pixbuf_get_from_window(restored.get_window(), 0, 0, restored.get_allocated_width(), restored.get_allocated_height())
    pixbuf2.savev('/tmp/liuyao-xlr.png', 'png', [], [])

    # Exercise Chenggu (solar birth -> lunar -> bone weight + screenshot)
    restored.tab_cg.set_active(True)
    drain()
    restored.cg_question.set_text('演示称骨')
    restored.cg_year.set_text('2026')
    restored.cg_month.set_text('11')
    restored.cg_day.set_text('30')
    restored.cg_shichen.set_active(8)  # 申时 (9)
    restored.cg_cast_button.clicked()
    drain()
    assert len(store.records()) == 2
    assert restored.current['kind'] == 'chenggu'
    assert restored.current['total_text'] == '三两八钱'
    assert restored.cg_copy_button.get_sensitive()
    restored.cg_copy_button.clicked()
    cg_clip = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text()
    assert '三两八钱' in cg_clip
    assert '丙午年' in cg_clip
    loop3 = GLib.MainLoop()
    GLib.timeout_add(150, lambda: (loop3.quit(), False)[1])
    loop3.run()
    pixbuf3 = Gdk.pixbuf_get_from_window(restored.get_window(), 0, 0, restored.get_allocated_width(), restored.get_allocated_height())
    pixbuf3.savev('/tmp/liuyao-cg.png', 'png', [], [])

    # Exercise Da Liuren (custom datetime -> sky-earth plate + 4 lessons + 3 transmissions + screenshot)
    restored.tab_dlr.set_active(True)
    drain()
    restored.dlr_m_custom.set_active(True)
    drain()
    restored.dlr_question.set_text('本月项目合作推进如何？')
    restored.dlr_year.set_text('2026')
    restored.dlr_month.set_text('11')
    restored.dlr_day.set_text('30')
    restored.dlr_hour.set_text('15')
    restored.dlr_cast_button.clicked()
    drain()
    assert len(store.records()) == 3
    assert restored.current['kind'] == 'daliuren'
    assert restored.current['keti'] == '返吟·比用'
    assert restored.dlr_copy_button.get_sensitive()
    restored.dlr_copy_button.clicked()
    dlr_clip = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text()
    assert '寅将（功曹）加申时' in dlr_clip
    assert '官鬼 寅 · 后（空）' in dlr_clip
    loop4 = GLib.MainLoop()
    GLib.timeout_add(150, lambda: (loop4.quit(), False)[1])
    loop4.run()
    pixbuf4 = Gdk.pixbuf_get_from_window(restored.get_window(), 0, 0, restored.get_allocated_width(), restored.get_allocated_height())
    pixbuf4.savev('/tmp/liuyao-dlr.png', 'png', [], [])

    restored.destroy()
    store.close()
    print('PASS: GTK 六爻 + 小六壬 + 称骨 + 大六壬全部通过。')
