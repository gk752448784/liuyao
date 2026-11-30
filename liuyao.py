#!/usr/bin/python3
"""六爻 · 抛币记：offline GTK desktop utility."""
import math
import os
import sqlite3
from pathlib import Path
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, Gio
import cairo
from core import Store, toss, export_text, NAMES, POSITIONS


CSS = b'''
window {
    background-color: #f6f3ec;
    color: #1f1b16;
    font-family: "Noto Sans CJK SC", sans-serif;
    font-size: 14px;
    font-weight: 400;
}
#title {
    font-size: 24px;
    font-weight: 500;
    color: #1f1b16;
}
.subtitle {
    color: #5c5347;
    font-size: 13px;
    font-weight: 400;
}
.section {
    font-size: 14px;
    font-weight: 500;
    color: #1f1b16;
}
.muted {
    color: #7a7064;
    font-size: 12px;
    font-weight: 400;
}
.secondary {
    color: #5c5347;
    font-size: 13px;
    font-weight: 400;
}
.mono {
    font-family: "Noto Sans Mono CJK SC", monospace;
    font-feature-settings: "tnum";
}
.tnum {
    font-feature-settings: "tnum";
}
.moving-text {
    color: #a63d2f;
    font-weight: 500;
}
#panel {
    background-color: #fdfbf7;
    border: 1px solid rgba(31, 27, 22, 0.08);
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 1px 2px rgba(31, 27, 22, 0.04);
}
#coin-tray {
    background-color: #f6f2ea;
    border: 1px solid rgba(31, 27, 22, 0.08);
    border-radius: 8px;
    padding: 12px 20px;
}
#history-wrap {
    background-color: #efeae0;
    border: 1px solid rgba(31, 27, 22, 0.08);
    border-radius: 12px;
    padding: 4px;
}
list {
    background-color: transparent;
    color: #1f1b16;
}
row {
    padding: 12px;
    margin: 2px 0;
    border-radius: 8px;
    border: 1px solid transparent;
    transition: background-color 140ms ease-out, border-color 140ms ease-out;
}
row:hover {
    background-color: rgba(31, 27, 22, 0.04);
}
row:selected {
    background-color: #fdfbf7;
    border-color: rgba(31, 27, 22, 0.10);
    color: #1f1b16;
    box-shadow: 0 1px 2px rgba(31, 27, 22, 0.04);
}
row:focus {
    outline: 2px solid #22382f;
    outline-offset: -2px;
}
scrolledwindow {
    border: none;
    background-color: transparent;
}
entry {
    background-color: #fdfbf7;
    color: #1f1b16;
    border: 1px solid rgba(31, 27, 22, 0.14);
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 24px;
    box-shadow: none;
    transition: border-color 140ms ease-out, background-color 140ms ease-out;
}
entry:focus {
    border-color: #22382f;
    outline: none;
}
entry:disabled {
    background-color: #f6f2ea;
    color: #5c5347;
}
entry selection {
    background-color: #dce4de;
    color: #1f1b16;
}
button {
    background-image: none;
    background-color: #fdfbf7;
    border: 1px solid rgba(31, 27, 22, 0.14);
    border-radius: 8px;
    color: #1f1b16;
    padding: 8px 16px;
    box-shadow: none;
    text-shadow: none;
    font-weight: 400;
    transition: background-color 140ms ease-out, border-color 140ms ease-out, color 140ms ease-out;
}
button:hover {
    background-color: #f2ede3;
    border-color: rgba(31, 27, 22, 0.22);
}
button:focus {
    outline: 2px solid #22382f;
    outline-offset: 2px;
}
button:disabled {
    color: #a69e92;
    background-color: #f2eee6;
    border-color: rgba(31, 27, 22, 0.06);
}
#primary {
    background-color: #22382f;
    color: #fdfbf7;
    border-color: #22382f;
    font-weight: 500;
    padding: 12px 24px;
}
#primary:hover {
    background-color: #2d4a3e;
    border-color: #2d4a3e;
}
#primary:disabled {
    background-color: #b8b1a5;
    border-color: #b8b1a5;
    color: #fdfbf7;
}
#secondary-action {
    padding: 12px 20px;
}
.danger {
    color: #9e3a2e;
    border-color: rgba(158, 58, 46, 0.22);
    padding: 8px 12px;
    font-size: 13px;
}
.danger:hover {
    background-color: #f9ecea;
    border-color: rgba(158, 58, 46, 0.40);
}
.danger:disabled {
    color: #a69e92;
    background-color: #f2eee6;
    border-color: rgba(31, 27, 22, 0.06);
}
separator {
    background-color: rgba(31, 27, 22, 0.08);
    min-height: 1px;
}
'''


def label(text='', *styles, xalign=0):
    widget = Gtk.Label(label=text, xalign=xalign)
    ctx = widget.get_style_context()
    for style in styles:
        if style:
            ctx.add_class(style)
    return widget


class CoinTray(Gtk.DrawingArea):
    """Three tactile bronze square-hole coins rendered via Cairo."""

    def __init__(self):
        super().__init__()
        self.coins = None
        self.set_size_request(240, 72)
        self.connect('draw', self.on_draw)

    def set_coins(self, coins):
        self.coins = list(coins) if coins else None
        self.queue_draw()

    def on_draw(self, widget, cr):
        height = widget.get_allocated_height()
        radius = 22
        cy = height / 2 - 6
        spacing = 76
        start_x = 32

        for idx in range(3):
            cx = start_x + idx * spacing
            coin = self.coins[idx] if self.coins else None
            if coin is None:
                cr.save()
                cr.new_path()
                cr.set_source_rgba(0.122, 0.106, 0.086, 0.18)
                cr.set_line_width(1.5)
                cr.set_dash([4, 3])
                cr.arc(cx, cy, radius, 0, math.tau)
                cr.stroke()
                cr.new_path()
                cr.set_dash([])
                hole = 6.5
                cr.rectangle(cx - hole, cy - hole, hole * 2, hole * 2)
                cr.stroke()
                cr.restore()
                self._draw_caption(cr, cx, cy + radius + 14, '待抛', (0.478, 0.439, 0.392, 0.9))
                continue

            # Soft neutral drop shadow
            cr.save()
            cr.new_path()
            cr.set_source_rgba(0.122, 0.106, 0.086, 0.12)
            cr.arc(cx, cy + 2, radius, 0, math.tau)
            cr.fill()
            cr.restore()

            # Coin body: warm brass for 字面(2), aged bronze for 背面(3)
            cr.save()
            grad = cairo.LinearGradient(cx - radius, cy - radius, cx + radius, cy + radius)
            if coin == 2:
                grad.add_color_stop_rgb(0.0, 0.855, 0.729, 0.494)
                grad.add_color_stop_rgb(0.55, 0.745, 0.592, 0.345)
                grad.add_color_stop_rgb(1.0, 0.584, 0.439, 0.224)
                rim_color = (0.478, 0.349, 0.169)
                caption = '字 · 2'
            else:
                grad.add_color_stop_rgb(0.0, 0.749, 0.678, 0.569)
                grad.add_color_stop_rgb(0.55, 0.612, 0.537, 0.427)
                grad.add_color_stop_rgb(1.0, 0.467, 0.396, 0.302)
                rim_color = (0.376, 0.314, 0.235)
                caption = '背 · 3'
            cr.set_source(grad)
            cr.arc(cx, cy, radius, 0, math.tau)
            cr.fill()

            # Outer and inner raised rims
            cr.set_source_rgb(*rim_color)
            cr.set_line_width(1.6)
            cr.arc(cx, cy, radius - 0.8, 0, math.tau)
            cr.stroke()

            cr.set_source_rgba(1.0, 0.97, 0.90, 0.35)
            cr.set_line_width(1.0)
            cr.arc(cx, cy, radius - 3.0, 0, math.tau)
            cr.stroke()

            # Subtle character mark on 字面(2)
            if coin == 2:
                cr.select_font_face('Noto Sans CJK SC', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                cr.set_font_size(8.5)
                cr.set_source_rgba(0.32, 0.22, 0.10, 0.72)
                for char, dx, dy in (('通', 0, -11.5), ('宝', 0, 15.5)):
                    ext = cr.text_extents(char)
                    cr.move_to(cx - ext.width / 2 - ext.x_bearing, cy + dy)
                    cr.show_text(char)
                cr.new_path()

            # Square center hole (方孔)
            hole = 6.0
            cr.set_source_rgb(0.965, 0.949, 0.918)
            cr.rectangle(cx - hole, cy - hole, hole * 2, hole * 2)
            cr.fill_preserve()
            cr.set_source_rgb(*rim_color)
            cr.set_line_width(1.4)
            cr.stroke()
            cr.restore()

            self._draw_caption(cr, cx, cy + radius + 14, caption, (0.361, 0.325, 0.278, 1.0))

    @staticmethod
    def _draw_caption(cr, cx, y, text, rgba):
        cr.save()
        cr.select_font_face('Noto Sans CJK SC', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(11.5)
        cr.set_source_rgba(*rgba)
        ext = cr.text_extents(text)
        cr.move_to(cx - ext.width / 2 - ext.x_bearing, y)
        cr.show_text(text)
        cr.new_path()
        cr.restore()


class YaoBar(Gtk.DrawingArea):
    """Single hexagram line drawn with crisp ink geometry and vermilion moving mark."""

    def __init__(self, is_changed=False):
        super().__init__()
        self.value = None
        self.moving = False
        self.is_changed = is_changed
        self.set_size_request(92 if is_changed else 112, 24)
        self.connect('draw', self.on_draw)

    def set_state(self, value, moving=False):
        self.value = value
        self.moving = moving
        self.queue_draw()

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        cy = height / 2
        bar_w = 88
        bar_h = 7
        x0 = 0
        y0 = cy - bar_h / 2

        if self.value is None:
            cr.save()
            cr.set_source_rgba(0.122, 0.106, 0.086, 0.16)
            cr.set_line_width(2.0)
            cr.set_dash([4, 4])
            cr.move_to(x0, cy)
            cr.line_to(x0 + bar_w, cy)
            cr.stroke()
            cr.restore()
            return

        # Ink color: vermilion-ink on changed line of 变卦, deep pine-soot ink otherwise
        if self.is_changed and self.moving:
            cr.set_source_rgb(0.651, 0.239, 0.184)
        else:
            cr.set_source_rgb(0.145, 0.129, 0.110)

        if self.value % 2 == 1:
            self._rounded_rect(cr, x0, y0, bar_w, bar_h, 2)
            cr.fill()
        else:
            gap = 16
            seg = (bar_w - gap) / 2
            self._rounded_rect(cr, x0, y0, seg, bar_h, 2)
            cr.fill()
            self._rounded_rect(cr, x0 + seg + gap, y0, seg, bar_h, 2)
            cr.fill()

        # Signature detail: vermilion seal mark on moving lines in 本卦
        if not self.is_changed and self.moving:
            cr.save()
            cr.set_source_rgb(0.651, 0.239, 0.184)
            mark_x = x0 + bar_w + 12
            if self.value == 9:
                cr.set_line_width(1.6)
                cr.arc(mark_x, cy, 4.0, 0, math.tau)
                cr.stroke()
            else:
                cr.set_line_width(1.6)
                cr.move_to(mark_x - 3.5, cy - 3.5)
                cr.line_to(mark_x + 3.5, cy + 3.5)
                cr.move_to(mark_x + 3.5, cy - 3.5)
                cr.line_to(mark_x - 3.5, cy + 3.5)
                cr.stroke()
            cr.restore()

    @staticmethod
    def _rounded_rect(cr, x, y, w, h, r):
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()


class Window(Gtk.ApplicationWindow):
    def __init__(self, app, store):
        super().__init__(application=app, title='六爻 · 抛币记')
        self.store, self.current = store, None
        self.set_default_size(960, 720)
        self.set_size_request(864, 664)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        outer.set_border_width(24)
        self.add(outer)

        header = Gtk.Box(spacing=16)
        heading = label('六爻 · 抛币记')
        heading.set_name('title')
        subtitle = label('三枚硬币，六次成卦，保留原始记录', 'subtitle')
        subtitle.set_valign(Gtk.Align.END)
        subtitle.set_margin_bottom(3)
        header.pack_start(heading, False, False, 0)
        header.pack_start(subtitle, False, False, 0)
        outer.pack_start(header, False, False, 0)

        body = Gtk.Box(spacing=24)
        outer.pack_start(body, True, True, 0)

        # Left sidebar (256px)
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        sidebar.set_size_request(256, -1)
        body.pack_start(sidebar, False, False, 0)

        sidebar_header = Gtk.Box(spacing=8)
        sidebar_header.pack_start(label('起卦记录', 'section'), True, True, 0)
        self.count_label = label('0 条', 'muted', 'mono', xalign=1)
        sidebar_header.pack_end(self.count_label, False, False, 0)
        sidebar.pack_start(sidebar_header, False, False, 0)

        new_button = Gtk.Button(label='＋ 新起一卦')
        new_button.connect('clicked', self.new)
        sidebar.pack_start(new_button, False, False, 0)

        self.history = Gtk.ListBox()
        self.history.connect('row-selected', self.select)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self.history)
        history_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        history_wrap.set_name('history-wrap')
        history_wrap.pack_start(scroll, True, True, 0)
        sidebar.pack_start(history_wrap, True, True, 0)

        history_actions = Gtk.Box(spacing=8)
        self.delete_button = Gtk.Button(label='删除当前')
        self.delete_button.get_style_context().add_class('danger')
        self.delete_button.connect('clicked', self.delete_current)
        self.clear_button = Gtk.Button(label='清空全部')
        self.clear_button.get_style_context().add_class('danger')
        self.clear_button.connect('clicked', self.clear_all)
        history_actions.pack_start(self.delete_button, True, True, 0)
        history_actions.pack_start(self.clear_button, True, True, 0)
        sidebar.pack_start(history_actions, False, False, 0)

        # Main workspace card
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        panel.set_name('panel')
        body.pack_start(panel, True, True, 0)

        # Question block
        question_block = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        question_header = Gtk.Box(spacing=12)
        question_header.pack_start(label('所问事项', 'section'), False, False, 0)
        self.timestamp = label('首次抛币时记录本地时间与时区', 'muted', 'mono', xalign=1)
        question_header.pack_end(self.timestamp, True, True, 0)
        question_block.pack_start(question_header, False, False, 0)
        self.question = Gtk.Entry()
        self.question.set_placeholder_text('选填，例如：未来三个月工作进展')
        self.question.set_max_length(500)
        question_block.pack_start(self.question, False, False, 0)
        panel.pack_start(question_block, False, False, 0)

        # Moment 1: Bronze coin tray
        coin_box = Gtk.Box(spacing=16)
        coin_box.set_name('coin-tray')
        self.coin_tray = CoinTray()
        coin_box.pack_start(self.coin_tray, True, True, 0)
        self.coins_summary = label('准备抛币', 'secondary', 'tnum', xalign=1)
        self.coins_summary.set_justify(Gtk.Justification.RIGHT)
        self.coins_summary.set_valign(Gtk.Align.CENTER)
        coin_box.pack_end(self.coins_summary, False, False, 0)
        panel.pack_start(coin_box, False, False, 0)

        # Moment 2: Hexagram ledger
        ledger_header = Gtk.Box(spacing=12)
        self.progress = label('由下往上逐爻记录', 'section')
        self.progress_count = label('0 / 6', 'muted', 'mono', xalign=1)
        ledger_header.pack_start(self.progress, False, False, 0)
        ledger_header.pack_end(self.progress_count, False, False, 0)
        panel.pack_start(ledger_header, False, False, 0)

        grid = Gtk.Grid(column_spacing=24, row_spacing=8)
        panel.pack_start(grid, True, True, 0)
        for col, text in enumerate(['爻位', '本卦', '变卦', '结果']):
            grid.attach(label(text, 'muted'), col, 0, 1, 1)
        self.rows = {}
        for row_idx, i in enumerate(reversed(range(6)), 1):
            pos_label = label(POSITIONS[i], 'secondary')
            pos_label.set_valign(Gtk.Align.CENTER)
            base_bar = YaoBar(is_changed=False)
            changed_bar = YaoBar(is_changed=True)
            result_label = label('等待', 'muted', 'tnum')
            result_label.set_valign(Gtk.Align.CENTER)
            widgets = [pos_label, base_bar, changed_bar, result_label]
            for col, widget in enumerate(widgets):
                grid.attach(widget, col, row_idx, 1, 1)
            self.rows[i] = widgets

        panel.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)

        # Primary / secondary actions + rule caption
        footer_block = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        actions = Gtk.Box(spacing=12)
        self.cast_button = Gtk.Button(label='抛三枚硬币 · 第 1 次')
        self.cast_button.set_name('primary')
        self.cast_button.connect('clicked', self.cast)
        self.copy_button = Gtk.Button(label='复制给 AI')
        self.copy_button.set_name('secondary-action')
        self.copy_button.connect('clicked', self.copy)
        actions.pack_start(self.cast_button, True, True, 0)
        actions.pack_start(self.copy_button, False, False, 0)
        footer_block.pack_start(actions, False, False, 0)
        footer_block.pack_start(label('字面 = 2，背面 = 3 · 6 老阴、9 老阳为动爻 · 初爻在下，上爻在上', 'muted'), False, False, 0)
        panel.pack_start(footer_block, False, False, 0)

        self.status = label('每次抛币自动保存，关闭后可继续', 'muted')
        self.status.set_line_wrap(True)
        outer.pack_start(self.status, False, False, 0)

        self.reload_history()
        records = self.store.records()
        if records:
            self.current = records[0]
            self.history.select_row(self.history.get_row_at_index(0))
        self.render()

    def reload_history(self):
        for row in self.history.get_children():
            self.history.remove(row)
        records = self.store.records()
        self.count_label.set_text(f'{len(records)} 条')
        for record in records:
            row = Gtk.ListBoxRow()
            row.record = record
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            title = label(record['question'] or '未填写问题')
            title.set_max_width_chars(18)
            title.set_ellipsize(3)
            box.pack_start(title, False, False, 0)
            meta = Gtk.Box(spacing=8)
            meta.pack_start(label(record['started'][:16].replace('T', ' '), 'muted', 'mono'), False, False, 0)
            count = len(record['casts'])
            state_text = '6/6' if count == 6 else f'{count}/6'
            meta.pack_end(label(state_text, 'muted', 'mono', xalign=1), False, False, 0)
            box.pack_start(meta, False, False, 0)
            row.add(box)
            self.history.add(row)
        self.history.show_all()

    def select(self, _, row):
        if row:
            self.current = row.record
            self.render()
            self.status.set_text('已载入记录 · ' + ('可复制给 AI' if len(self.current['casts']) == 6 else '可继续抛币'))

    def new(self, *_):
        self.history.unselect_all()
        self.current = None
        self.question.set_text('')
        self.render()
        self.question.grab_focus()
        self.status.set_text('新起一卦 · 之前的记录已保留在左侧')

    def render(self):
        casts = self.current['casts'] if self.current else []
        n = len(casts)
        if self.current:
            self.question.set_text(self.current['question'])
        self.question.set_editable(n == 0)
        self.question.set_sensitive(n == 0 or self.current is not None)
        self.timestamp.set_text(
            self.current['started'].replace('T', ' ') if self.current else '首次抛币时记录本地时间与时区'
        )
        if casts:
            latest = casts[-1]
            total = sum(latest)
            self.coin_tray.set_coins(latest)
            self.coins_summary.set_text(f'第 {n} 次 · 合计 {total}\n{NAMES[total]}')
        else:
            self.coin_tray.set_coins(None)
            self.coins_summary.set_text('准备抛币')

        self.progress.set_text('六爻已成' if n == 6 else '由下往上逐爻记录')
        self.progress_count.set_text(f'{n} / 6')

        for i, widgets in self.rows.items():
            v = sum(casts[i]) if i < n else None
            moving = v in (6, 9)
            changed = {6: 7, 9: 8}.get(v, v) if v is not None else None
            widgets[1].set_state(v, moving=moving)
            widgets[2].set_state(changed, moving=moving)
            result_label = widgets[3]
            ctx = result_label.get_style_context()
            ctx.remove_class('muted')
            ctx.remove_class('secondary')
            ctx.remove_class('moving-text')
            if v is not None:
                result_label.set_text(f'{v} · {NAMES[v]}')
                ctx.add_class('moving-text' if moving else 'secondary')
            else:
                result_label.set_text('等待')
                ctx.add_class('muted')

        self.cast_button.set_sensitive(n < 6)
        self.cast_button.set_label('本卦已完成' if n == 6 else f'抛三枚硬币 · 第 {n + 1} 次')
        self.copy_button.set_sensitive(n == 6)
        self.delete_button.set_sensitive(self.current is not None)
        self.clear_button.set_sensitive(len(self.history.get_children()) > 0)

    def confirm(self, title, detail, action_label):
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.WARNING,
                                   buttons=Gtk.ButtonsType.NONE, text=title)
        dialog.format_secondary_text(detail)
        dialog.add_button('取消', Gtk.ResponseType.CANCEL)
        confirm_button = dialog.add_button(action_label, Gtk.ResponseType.OK)
        confirm_button.get_style_context().add_class('danger')
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        response = dialog.run()
        dialog.destroy()
        return response == Gtk.ResponseType.OK

    def delete_current(self, *_):
        if not self.current:
            return
        title = self.current['question'] or '未填写问题'
        if not self.confirm('删除当前起卦记录？', f'将永久删除「{title}」，此操作不可撤销。', '删除'):
            return
        try:
            self.store.delete(self.current['id'])
            self.reload_history()
            first = self.history.get_row_at_index(0)
            if first:
                self.history.select_row(first)
                self.status.set_text('已删除该条记录')
            else:
                self.current = None
                self.question.set_text('')
                self.render()
                self.status.set_text('已删除该条记录 · 当前无历史记录')
        except (OSError, sqlite3.Error) as exc:
            self.status.set_text(f'删除失败：{exc}')

    def clear_all(self, *_):
        count = len(self.history.get_children())
        if count == 0:
            return
        if not self.confirm('清空全部起卦记录？', f'将永久删除全部 {count} 条记录，此操作不可撤销。', '清空全部'):
            return
        try:
            deleted = self.store.clear()
            self.reload_history()
            self.current = None
            self.question.set_text('')
            self.render()
            self.status.set_text(f'已清空 {deleted} 条历史记录')
        except (OSError, sqlite3.Error) as exc:
            self.status.set_text(f'清空失败：{exc}')

    def cast(self, *_):
        try:
            self.current = self.store.append(self.current, self.question.get_text(), toss())
            self.reload_history()
            for row in self.history.get_children():
                if row.record['id'] == self.current['id']:
                    self.history.select_row(row)
                    break
            self.render()
            self.status.set_text('六爻已成 · 可复制给 AI' if len(self.current['casts']) == 6 else '已保存 · 可继续抛币')
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.set_text(f'保存失败，未确认本次结果：{exc}')

    def copy(self, *_):
        if self.current and len(self.current['casts']) == 6:
            clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            clipboard.set_text(export_text(self.current), -1)
            clipboard.store()
            self.status.set_text('已复制问题、时间、规则、六次结果与本卦/变卦')


def run():
    data = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
    if not data.is_absolute():
        raise ValueError('XDG_DATA_HOME 必须为绝对路径')
    app = Gtk.Application(application_id='local.tools.liuyao', flags=Gio.ApplicationFlags.FLAGS_NONE)
    def activate(application):
        if application.get_active_window():
            application.get_active_window().present()
            return
        try:
            store = Store(data / 'liuyao/records.sqlite3')
            provider = Gtk.CssProvider()
            provider.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            window = Window(application, store)
            window.connect('destroy', lambda *_: store.close())
            window.show_all()
        except Exception as exc:
            dialog = Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE,
                                       text='六爻 · 抛币记启动失败')
            dialog.format_secondary_text(str(exc))
            dialog.run()
            dialog.destroy()
            application.quit()
    app.connect('activate', activate)
    return app.run(None)


if __name__ == '__main__':
    raise SystemExit(run())
