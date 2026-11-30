#!/usr/bin/python3
"""六爻 · 抛币记：offline GTK desktop utility (Liuyao + Xiao Liuren 6/9-palace)."""
from datetime import datetime
import math
import os
import random
import sqlite3
from pathlib import Path
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, Gio
import cairo
from core import Store, toss, export_text, NAMES, POSITIONS, XLR_MODES
from chenggu import get_verse
from daliuren import four_pillars_and_general, STEMS as DLR_STEMS, BRANCHES as DLR_BRANCHES, YUEJIANG_NAMES
from lunar import lunar_time_info, SHICHEN_NAMES


SERIF_FONT = 'Noto Serif CJK SC'
KAI_FONT = 'STKaiti'
INK = (0.110, 0.122, 0.118)        # #1c1f1e 浓松烟墨
INK_2 = (0.306, 0.325, 0.314)      # #4e5350 淡墨
INK_3 = (0.494, 0.514, 0.494)      # #7e837e 清墨
PAPER_INNER = (0.965, 0.945, 0.902)  # #f6f1e6
VERMILION = (0.635, 0.173, 0.141)  # #a22c24 朱砂印泥


CSS = b'''
window {
    background-color: #f2ece0;
    color: #1c1f1e;
    font-family: "Noto Serif CJK SC", "STSong", "SimSun", serif;
    font-size: 14px;
    font-weight: 400;
}
#title {
    font-family: "Noto Serif CJK SC", "STSong", serif;
    font-size: 26px;
    font-weight: 400;
    letter-spacing: 3px;
    color: #1c1f1e;
}
.subtitle {
    font-family: "STKaiti", "KaiTi", "Noto Serif CJK SC", serif;
    color: #4e5350;
    font-size: 13px;
    font-weight: 400;
}
.section {
    font-family: "Noto Serif CJK SC", "STSong", serif;
    font-size: 14px;
    font-weight: 500;
    letter-spacing: 1px;
    color: #1c1f1e;
}
.muted {
    font-family: "Noto Sans CJK SC", sans-serif;
    color: #7e837e;
    font-size: 12px;
    font-weight: 400;
}
.secondary {
    color: #4e5350;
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
    color: #a22c24;
    font-weight: 500;
}
.nav-track {
    background-color: transparent;
    border: none;
    padding: 0;
}
.nav-btn {
    background-image: none;
    background-color: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    color: #7e837e;
    padding: 6px 10px;
    font-family: "Noto Serif CJK SC", "STSong", serif;
    font-size: 15px;
    font-weight: 400;
    box-shadow: none;
    text-shadow: none;
}
.nav-btn:hover {
    color: #1c1f1e;
    background-color: transparent;
}
.nav-btn:checked {
    color: #1c1f1e;
    border-bottom-color: #a22c24;
    font-weight: 500;
}
.seg-track {
    background-color: transparent;
    border-bottom: 1px solid rgba(28, 31, 30, 0.16);
    border-radius: 0;
    padding: 0;
}
.seg-btn {
    background-image: none;
    background-color: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    color: #7e837e;
    padding: 4px 12px;
    font-size: 13px;
    font-weight: 400;
    box-shadow: none;
    text-shadow: none;
}
.seg-btn:hover {
    color: #1c1f1e;
    background-color: transparent;
}
.seg-btn:checked {
    background-color: transparent;
    border-bottom-color: #a22c24;
    color: #1c1f1e;
    font-weight: 500;
}
.seg-btn:disabled {
    color: #a8aba6;
}
#panel {
    background-color: rgba(246, 241, 230, 0.72);
    border: 1.5px solid rgba(28, 31, 30, 0.78);
    border-radius: 0;
    padding: 24px 28px;
    box-shadow: inset 0 0 0 3px #f6f1e6, inset 0 0 0 4px rgba(28, 31, 30, 0.28);
}
#coin-tray {
    background-color: transparent;
    border: none;
    border-bottom: 1px solid rgba(28, 31, 30, 0.14);
    border-radius: 0;
    padding: 8px 0 12px 0;
}
#xlr-board-wrap, #cg-board-wrap, #dlr-board-wrap {
    background-color: transparent;
    border: none;
    border-radius: 0;
    padding: 4px 0;
}
#history-wrap {
    background-color: transparent;
    border: none;
    border-radius: 0;
    padding: 0;
}
list {
    background-color: transparent;
    color: #1c1f1e;
}
row {
    padding: 10px 12px;
    margin: 0;
    border-radius: 0;
    border: none;
    border-left: 2.5px solid transparent;
    border-bottom: 1px solid rgba(28, 31, 30, 0.10);
    transition: background-color 140ms ease-out, border-color 140ms ease-out;
}
row:hover {
    background-color: rgba(28, 31, 30, 0.03);
}
row:selected {
    background-color: rgba(246, 241, 230, 0.90);
    border-left: 2.5px solid #a22c24;
    color: #1c1f1e;
    box-shadow: none;
}
row:selected label {
    color: #1c1f1e;
}
row:selected .muted {
    color: #7e837e;
}
.verse-box {
    background-color: transparent;
    border-top: 1px solid rgba(28, 31, 30, 0.14);
    border-bottom: 1px solid rgba(28, 31, 30, 0.14);
    border-radius: 0;
    padding: 10px 4px;
}
.verse-text {
    font-family: "STKaiti", "KaiTi", "Noto Serif CJK SC", serif;
    color: #1c1f1e;
    font-size: 15px;
    font-weight: 400;
}
row:focus {
    outline: 1px solid #1c1f1e;
    outline-offset: -2px;
}
scrolledwindow {
    border: none;
    background-color: transparent;
}
entry {
    background-image: none;
    background-color: transparent;
    color: #1c1f1e;
    font-family: "STKaiti", "KaiTi", "Noto Serif CJK SC", serif;
    font-size: 15px;
    border: none;
    border-bottom: 1px solid rgba(28, 31, 30, 0.36);
    border-radius: 0;
    padding: 6px 4px;
    min-height: 24px;
    box-shadow: none;
    transition: border-color 140ms ease-out;
}
entry:focus {
    border-bottom-color: #a22c24;
    outline: none;
}
entry:disabled {
    background-color: transparent;
    color: #4e5350;
}
entry selection {
    background-color: rgba(162, 44, 36, 0.16);
    color: #1c1f1e;
}
.num-entry {
    font-family: "Noto Sans Mono CJK SC", monospace;
    font-size: 13px;
    border: 1px solid rgba(28, 31, 30, 0.28);
    background-color: rgba(246, 241, 230, 0.65);
    padding: 4px 8px;
    min-height: 20px;
}
.num-entry:focus {
    border-color: #1c1f1e;
}
combobox button.combo {
    background-image: none;
    background-color: rgba(246, 241, 230, 0.80);
    color: #1c1f1e;
    border: 1px solid rgba(28, 31, 30, 0.28);
    border-radius: 0;
    padding: 4px 10px;
}
combobox button.combo:hover {
    background-color: #ede6d8;
}
combobox button.combo:disabled {
    background-color: rgba(237, 230, 216, 0.6);
    color: #7e837e;
}
menu, .popup menu {
    background-image: none;
    background-color: #f6f1e6;
    color: #1c1f1e;
    border: 1px solid rgba(28, 31, 30, 0.35);
    border-radius: 0;
    padding: 4px;
}
menuitem {
    background-image: none;
    background-color: transparent;
    color: #1c1f1e;
    border-radius: 0;
    padding: 6px 12px;
}
menuitem:hover {
    background-color: #eae3d4;
    color: #1c1f1e;
}
menuitem label {
    color: #1c1f1e;
}
button {
    background-image: none;
    background-color: transparent;
    border: 1px solid rgba(28, 31, 30, 0.45);
    border-radius: 0;
    color: #1c1f1e;
    padding: 8px 16px;
    box-shadow: none;
    text-shadow: none;
    font-family: "Noto Serif CJK SC", "STSong", serif;
    font-weight: 400;
    letter-spacing: 1px;
    transition: background-color 140ms ease-out, border-color 140ms ease-out, color 140ms ease-out;
}
button:hover {
    background-color: rgba(28, 31, 30, 0.05);
    border-color: rgba(28, 31, 30, 0.72);
}
button:focus {
    outline: 1px solid #1c1f1e;
    outline-offset: 2px;
}
button:disabled {
    color: #9ea29d;
    background-color: rgba(28, 31, 30, 0.03);
    border-color: rgba(28, 31, 30, 0.14);
}
#primary, #xlr-primary, #cg-primary, #dlr-primary {
    background-color: #1c1f1e;
    color: #f6f1e6;
    border-color: #1c1f1e;
    font-weight: 400;
    letter-spacing: 2px;
    padding: 11px 24px;
}
#primary:hover, #xlr-primary:hover, #cg-primary:hover, #dlr-primary:hover {
    background-color: #2f3432;
    border-color: #2f3432;
}
#primary:disabled, #xlr-primary:disabled, #cg-primary:disabled, #dlr-primary:disabled {
    background-color: #a8aba6;
    border-color: #a8aba6;
    color: #f6f1e6;
}
#secondary-action, #xlr-copy, #cg-copy, #dlr-copy {
    padding: 11px 20px;
}
.danger {
    color: #a22c24;
    border-color: rgba(162, 44, 36, 0.40);
    padding: 7px 12px;
    font-size: 13px;
}
.danger:hover {
    background-color: rgba(162, 44, 36, 0.06);
    border-color: rgba(162, 44, 36, 0.68);
}
.danger:disabled {
    color: #a8aba6;
    background-color: transparent;
    border-color: rgba(28, 31, 30, 0.12);
}
separator {
    background-color: rgba(28, 31, 30, 0.18);
    min-height: 1px;
    min-width: 1px;
}
'''


def label(text='', *styles, xalign=0):
    widget = Gtk.Label(label=text, xalign=xalign)
    ctx = widget.get_style_context()
    for style in styles:
        if style:
            ctx.add_class(style)
    return widget


def _rounded_rect(cr, x, y, w, h, r):
    if r <= 0:
        cr.rectangle(x, y, w, h)
        return
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def _make_xuan_surface(width, height):
    """Generate a cached procedural Xuan-paper texture surface."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    cr = cairo.Context(surface)
    grad = cairo.RadialGradient(width * 0.48, height * 0.45, 80, width * 0.5, height * 0.5, max(width, height) * 0.72)
    grad.add_color_stop_rgb(0.0, 0.961, 0.941, 0.898)
    grad.add_color_stop_rgb(1.0, 0.929, 0.902, 0.847)
    cr.set_source(grad)
    cr.rectangle(0, 0, width, height)
    cr.fill()
    rng = random.Random(42)
    for _ in range(900):
        x = rng.uniform(0, width)
        y = rng.uniform(0, height)
        length = rng.uniform(6, 26)
        angle = rng.uniform(-0.35, 0.35) if rng.random() < 0.7 else rng.uniform(0, math.pi)
        alpha = rng.uniform(0.015, 0.042)
        if rng.random() < 0.6:
            cr.set_source_rgba(0.45, 0.38, 0.28, alpha)
        else:
            cr.set_source_rgba(1.0, 0.99, 0.96, alpha * 1.4)
        cr.set_line_width(rng.uniform(0.4, 0.9))
        cr.move_to(x, y)
        cr.line_to(x + math.cos(angle) * length, y + math.sin(angle) * length)
        cr.stroke()
    for _ in range(1400):
        x = rng.uniform(0, width)
        y = rng.uniform(0, height)
        cr.set_source_rgba(0.35, 0.30, 0.22, rng.uniform(0.015, 0.04))
        cr.rectangle(x, y, rng.uniform(0.8, 1.8), rng.uniform(0.8, 1.8))
        cr.fill()
    return surface


class SealStamp(Gtk.DrawingArea):
    """Traditional vermilion square seal stamp (朱砂方印)."""

    def __init__(self, ch1='推', ch2='步', size=24):
        super().__init__()
        self.ch1, self.ch2, self.size = ch1, ch2, size
        self.set_size_request(size, size)
        self.set_valign(Gtk.Align.CENTER)
        self.connect('draw', self.on_draw)

    def on_draw(self, widget, cr):
        s = self.size
        cr.save()
        cr.set_source_rgb(*VERMILION)
        cr.rectangle(0, 0, s, s)
        cr.fill()
        cr.select_font_face(SERIF_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(s * 0.37)
        cr.set_source_rgb(*PAPER_INNER)
        for ch, yf in ((self.ch1, 0.43), (self.ch2, 0.84)):
            ext = cr.text_extents(ch)
            cr.move_to(s / 2 - ext.width / 2 - ext.x_bearing, s * yf)
            cr.show_text(ch)
            cr.new_path()
        cr.restore()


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

            cr.save()
            cr.new_path()
            cr.set_source_rgba(0.122, 0.106, 0.086, 0.12)
            cr.arc(cx, cy + 2, radius, 0, math.tau)
            cr.fill()
            cr.restore()

            cr.save()
            cr.new_path()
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

            cr.set_source_rgb(*rim_color)
            cr.set_line_width(1.6)
            cr.arc(cx, cy, radius - 0.8, 0, math.tau)
            cr.stroke()

            cr.set_source_rgba(1.0, 0.97, 0.90, 0.35)
            cr.set_line_width(1.0)
            cr.arc(cx, cy, radius - 3.0, 0, math.tau)
            cr.stroke()

            if coin == 2:
                cr.select_font_face(SERIF_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                cr.set_font_size(8.5)
                cr.set_source_rgba(0.28, 0.19, 0.08, 0.78)
                for char, dx, dy in (('通', 0, -11.5), ('宝', 0, 15.5)):
                    ext = cr.text_extents(char)
                    cr.move_to(cx - ext.width / 2 - ext.x_bearing, cy + dy)
                    cr.show_text(char)
                cr.new_path()

            hole = 5.8
            cr.set_source_rgb(*PAPER_INNER)
            cr.rectangle(cx - hole, cy - hole, hole * 2, hole * 2)
            cr.fill_preserve()
            cr.set_source_rgb(*rim_color)
            cr.set_line_width(1.4)
            cr.stroke()
            cr.restore()

            self._draw_caption(cr, cx, cy + radius + 14, caption, (*INK_2, 1.0))

    @staticmethod
    def _draw_caption(cr, cx, y, text, rgba):
        cr.save()
        cr.select_font_face(SERIF_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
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
        height = widget.get_allocated_height()
        cy = height / 2
        bar_w = 88
        bar_h = 7
        x0 = 0
        y0 = cy - bar_h / 2

        if self.value is None:
            cr.save()
            cr.new_path()
            cr.set_source_rgba(0.122, 0.106, 0.086, 0.16)
            cr.set_line_width(2.0)
            cr.set_dash([4, 4])
            cr.move_to(x0, cy)
            cr.line_to(x0 + bar_w, cy)
            cr.stroke()
            cr.restore()
            return

        if self.is_changed and self.moving:
            cr.set_source_rgb(*VERMILION)
        else:
            cr.set_source_rgb(*INK)

        if self.value % 2 == 1:
            cr.rectangle(x0, y0, bar_w, bar_h)
            cr.fill()
        else:
            gap = 16
            seg = (bar_w - gap) / 2
            cr.rectangle(x0, y0, seg, bar_h)
            cr.fill()
            cr.rectangle(x0 + seg + gap, y0, seg, bar_h)
            cr.fill()

        if not self.is_changed and self.moving:
            cr.save()
            cr.new_path()
            cr.set_source_rgb(*VERMILION)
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


class PalaceBoard(Gtk.DrawingArea):
    """Xiao Liuren 6-palace (3x2) or 9-palace (3x3) board drawn via Cairo."""

    def __init__(self):
        super().__init__()
        self.mode = 9
        self.steps = None
        self.set_size_request(460, 224)
        self.connect('draw', self.on_draw)

    def set_state(self, mode, steps=None):
        self.mode = int(mode)
        self.steps = list(steps) if steps else None
        self.queue_draw()

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        palaces = XLR_MODES[self.mode]
        cols = 3
        rows = 3 if self.mode == 9 else 2
        gap = 8
        cell_w = (width - gap * (cols - 1)) / cols
        cell_h = (height - gap * (rows - 1)) / rows

        marks = {}
        if self.steps:
            for label_ch, palace in zip(('初', '中', '末'), self.steps):
                marks.setdefault(palace, []).append(label_ch)

        for idx, name in enumerate(palaces):
            r = idx // cols
            c = idx % cols
            x = c * (cell_w + gap)
            y = r * (cell_h + gap)
            tags = marks.get(name, [])
            is_final = '末' in tags
            is_hit = bool(tags)

            cr.save()
            cr.new_path()
            cr.rectangle(x + 0.5, y + 0.5, cell_w - 1, cell_h - 1)
            if is_final:
                cr.set_source_rgba(0.635, 0.173, 0.141, 0.06)
            elif is_hit:
                cr.set_source_rgba(0.110, 0.122, 0.118, 0.04)
            else:
                cr.set_source_rgba(*PAPER_INNER, 0.85)
            cr.fill_preserve()

            if is_final:
                cr.set_source_rgb(*VERMILION)
                cr.set_line_width(1.5)
            elif is_hit:
                cr.set_source_rgb(*INK)
                cr.set_line_width(1.2)
            else:
                cr.set_source_rgba(*INK, 0.18)
                cr.set_line_width(0.9)
            cr.stroke()

            cr.select_font_face('Noto Sans Mono CJK SC', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            cr.set_font_size(10.0)
            cr.set_source_rgba(*INK_3, 0.78)
            cr.move_to(x + 10, y + 18)
            cr.show_text(str(idx + 1))
            cr.new_path()

            cr.select_font_face(SERIF_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            cr.set_font_size(17.0)
            if is_final:
                cr.set_source_rgb(*VERMILION)
            else:
                cr.set_source_rgb(*INK)
            ext = cr.text_extents(name)
            cr.move_to(x + (cell_w - ext.width) / 2 - ext.x_bearing,
                       y + (cell_h + ext.height) / 2)
            cr.show_text(name)
            cr.new_path()

            if tags:
                badge_text = '·'.join(tags)
                cr.select_font_face(SERIF_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                cr.set_font_size(10.5)
                bext = cr.text_extents(badge_text)
                bw = bext.width + 10
                bh = 18
                bx = x + cell_w - bw - 8
                by = y + 8
                cr.rectangle(bx, by, bw, bh)
                cr.set_source_rgb(*(VERMILION if is_final else INK))
                cr.fill()
                cr.set_source_rgb(*PAPER_INNER)
                cr.move_to(bx + (bw - bext.width) / 2 - bext.x_bearing,
                           by + (bh + bext.height) / 2 - 0.5)
                cr.show_text(badge_text)
                cr.new_path()
            cr.restore()


class BoneScaleBoard(Gtk.DrawingArea):
    """Four-pillar bone weight cards + vermilion total weight seal drawn via Cairo."""

    def __init__(self):
        super().__init__()
        self.record = None
        self.set_size_request(460, 176)
        self.connect('draw', self.on_draw)

    def set_record(self, record):
        self.record = record
        self.queue_draw()

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        gap = 8
        total_w = max(144, width * 0.30)
        left_w = width - total_w - gap * 2
        card_w = (left_w - gap * 3) / 4

        pillars = self.record['pillars'] if self.record else [
            dict(name=n, label='待测', text='—') for n in ('年骨', '月骨', '日骨', '时骨')
        ]

        for idx, p in enumerate(pillars):
            x = idx * (card_w + gap)
            cr.save()
            cr.new_path()
            cr.rectangle(x + 0.5, 0.5, card_w - 1, height - 1)
            cr.set_source_rgba(*PAPER_INNER, 0.85)
            cr.fill_preserve()
            cr.set_source_rgba(*INK, 0.18)
            cr.set_line_width(0.9)
            cr.stroke()

            self._center_text(cr, x, card_w, height * 0.24, p['name'], 11.5, (*INK_3, 1.0))
            self._center_text(
                cr, x, card_w, height * 0.54, p['label'], 16.0,
                (*INK, 1.0) if self.record else (*INK_3, 0.7),
            )
            self._center_text(
                cr, x, card_w, height * 0.80, p['text'], 13.0,
                (*INK_2, 1.0) if self.record else (*INK_3, 0.5),
            )
            cr.restore()

        # Right vermilion double-line seal frame
        tx = left_w + gap * 2
        cr.save()
        cr.new_path()
        cr.rectangle(tx + 0.5, 0.5, total_w - 1, height - 1)
        if self.record:
            cr.set_source_rgba(0.635, 0.173, 0.141, 0.05)
            cr.fill_preserve()
            cr.set_source_rgb(*VERMILION)
            cr.set_line_width(1.6)
            cr.stroke()
            cr.rectangle(tx + 4.0, 4.0, total_w - 8.0, height - 8.0)
            cr.set_source_rgba(*VERMILION, 0.40)
            cr.set_line_width(0.8)
            cr.stroke()
            self._center_text(cr, tx, total_w, height * 0.24, '总骨重', 11.5, (*VERMILION, 0.85))
            self._center_text(cr, tx, total_w, height * 0.56, self.record['total_text'], 22.0, (*VERMILION, 1.0))
            self._center_text(
                cr, tx, total_w, height * 0.82, f"{self.record['total_qian'] / 10:.1f} 两",
                12.0, (*INK_3, 1.0), mono=True,
            )
        else:
            cr.set_source_rgba(*PAPER_INNER, 0.7)
            cr.fill_preserve()
            cr.set_source_rgba(*INK, 0.22)
            cr.set_line_width(1.2)
            cr.set_dash([4, 3])
            cr.stroke()
            self._center_text(cr, tx, total_w, height * 0.36, '总骨重', 11.5, (*INK_3, 0.8))
            self._center_text(cr, tx, total_w, height * 0.62, '待测算', 15.0, (*INK_3, 0.65))
        cr.restore()

    @staticmethod
    def _center_text(cr, x, w, y, text, size, rgba, mono=False):
        family = 'Noto Sans Mono CJK SC' if mono else SERIF_FONT
        cr.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)
        cr.set_source_rgba(*rgba)
        ext = cr.text_extents(text)
        cr.move_to(x + (w - ext.width) / 2 - ext.x_bearing, y + ext.height / 2)
        cr.show_text(text)
        cr.new_path()


# Perimeter (row, col) positions for earthly branches 0(子)..11(亥) in traditional 4x4 Liuren plate
DLR_RING = {
    5: (0, 0), 6: (0, 1), 7: (0, 2), 8: (0, 3),
    4: (1, 0),                       9: (1, 3),
    3: (2, 0),                      10: (2, 3),
    2: (3, 0), 1: (3, 1), 0: (3, 2), 11: (3, 3),
}


class LiurenBoard(Gtk.DrawingArea):
    """Traditional Da Liuren 4x4 perimeter sky-earth plate + Four Lessons + Three Transmissions."""

    def __init__(self):
        super().__init__()
        self.record = None
        self.set_size_request(520, 256)
        self.connect('draw', self.on_draw)

    def set_record(self, record):
        self.record = record
        self.queue_draw()

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        gap = 8
        plate_w = min(height, width * 0.56)
        right_x = plate_w + 16
        right_w = max(180, width - right_x)

        # Left: 4x4 perimeter plate
        cell_gap = 4
        cell_s = (plate_w - cell_gap * 3) / 4
        for eb, (r, c) in DLR_RING.items():
            x = c * (cell_s + cell_gap)
            y = r * (cell_s + cell_gap)
            cr.save()
            cr.new_path()
            cr.rectangle(x + 0.5, y + 0.5, cell_s - 1, cell_s - 1)
            cr.set_source_rgba(*PAPER_INNER, 0.85)
            cr.fill_preserve()
            cr.set_source_rgba(*INK, 0.20)
            cr.set_line_width(0.9)
            cr.stroke()

            self._text(cr, x + 6, y + 14, DLR_BRANCHES[eb], 9.5, (*INK_3, 0.78))
            if self.record:
                sky_ch = self.record['sky_board'][eb]
                gen_ch = self.record['generals_by_earth'][eb]
                self._center_text(cr, x, cell_s, y + cell_s * 0.62, sky_ch, 15.5, (*INK, 1.0))
                gen_rgba = (*VERMILION, 1.0) if gen_ch == '贵' else (*INK_2, 0.92)
                self._text(cr, x + cell_s - 16, y + 14, gen_ch, 10.5, gen_rgba)
            else:
                self._center_text(cr, x, cell_s, y + cell_s * 0.62, '·', 14.0, (*INK_3, 0.4))
            cr.restore()

        cx = cell_s + cell_gap
        cy = cell_s + cell_gap
        cw = cell_s * 2 + cell_gap
        ch = cell_s * 2 + cell_gap
        cr.save()
        if self.record:
            p = self.record['pillars']
            self._center_text(cr, cx, cw, cy + ch * 0.22, f'{p[0]} {p[1]}', 11.0, (*INK_2, 1.0))
            self._center_text(cr, cx, cw, cy + ch * 0.40, f'{p[2]} {p[3]}', 11.5, (*INK, 1.0))
            self._center_text(
                cr, cx, cw, cy + ch * 0.60,
                f"{self.record['yue_jiang']}将加{self.record['zhan_shi']}时 · {self.record['guiren_mode']}",
                10.5, (*INK_2, 1.0),
            )
            self._center_text(cr, cx, cw, cy + ch * 0.78, self.record['keti'], 12.5, (*VERMILION, 1.0))
            self._center_text(
                cr, cx, cw, cy + ch * 0.93, f"空：{' '.join(self.record['xunkong'])}",
                9.5, (*INK_3, 0.95),
            )
        else:
            self._center_text(cr, cx, cw, cy + ch * 0.46, '天地盘', 13.5, (*INK_3, 0.7))
            self._center_text(cr, cx, cw, cy + ch * 0.64, '待起课', 11.0, (*INK_3, 0.5))
        cr.restore()

        top_h = (height - gap) * 0.48
        bot_y = top_h + gap
        bot_h = height - bot_y

        cr.save()
        cr.new_path()
        cr.rectangle(right_x + 0.5, 0.5, right_w - 1, top_h - 1)
        cr.set_source_rgba(*PAPER_INNER, 0.85)
        cr.fill_preserve()
        cr.set_source_rgba(*INK, 0.20)
        cr.set_line_width(0.9)
        cr.stroke()
        self._text(cr, right_x + 12, 18, '四课（右起一至四）', 10.5, (*INK_3, 0.9))
        if self.record:
            col_w = (right_w - 24) / 4
            for i, lesson in enumerate(reversed(self.record['sike'])):
                lx = right_x + 12 + i * col_w
                gen_rgba = (*VERMILION, 1.0) if lesson['general'] == '贵' else (*INK_2, 0.9)
                self._center_text(cr, lx, col_w, top_h * 0.38, lesson['general'], 11.0, gen_rgba)
                self._center_text(cr, lx, col_w, top_h * 0.62, lesson['upper'], 15.5, (*INK, 1.0))
                self._center_text(cr, lx, col_w, top_h * 0.85, lesson['lower'], 13.5, (*INK_2, 1.0))
        else:
            self._center_text(cr, right_x, right_w, top_h * 0.60, '待排四课', 12.0, (*INK_3, 0.55))
        cr.restore()

        cr.save()
        cr.new_path()
        cr.rectangle(right_x + 0.5, bot_y + 0.5, right_w - 1, bot_h - 1)
        cr.set_source_rgba(*PAPER_INNER, 0.85)
        cr.fill_preserve()
        cr.set_source_rgba(*INK, 0.20)
        cr.set_line_width(0.9)
        cr.stroke()
        self._text(cr, right_x + 12, bot_y + 18, '三传', 10.5, (*INK_3, 0.9))
        if self.record:
            row_h = (bot_h - 26) / 3
            for idx, s in enumerate(self.record['sanchuan']):
                ry = bot_y + 24 + idx * row_h + row_h * 0.56
                is_first = idx == 0
                color = (*VERMILION, 1.0) if is_first else (*INK, 1.0)
                kong = ' · 空' if s['kong'] else ''
                line_text = f"{s['stage']}　{s['liuqin']} {s['branch']}　{s['general']}{kong}"
                self._text(cr, right_x + 14, ry, line_text, 13.5, color)
        else:
            self._center_text(cr, right_x, right_w, bot_y + bot_h * 0.60, '待取三传', 12.0, (*INK_3, 0.55))
        cr.restore()

    @staticmethod
    def _text(cr, x, y, text, size, rgba):
        cr.select_font_face(SERIF_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)
        cr.set_source_rgba(*rgba)
        cr.move_to(x, y)
        cr.show_text(text)
        cr.new_path()

    @staticmethod
    def _center_text(cr, x, w, y, text, size, rgba):
        cr.select_font_face(SERIF_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)
        cr.set_source_rgba(*rgba)
        ext = cr.text_extents(text)
        cr.move_to(x + (w - ext.width) / 2 - ext.x_bearing, y + ext.height / 2)
        cr.show_text(text)
        cr.new_path()


class Window(Gtk.ApplicationWindow):
    def __init__(self, app, store):
        super().__init__(application=app, title='指间 · 推步记')
        self.store = store
        self.current = None
        self.active_tab = 'liuyao'
        self.xlr_mode = 9
        self.xlr_method = 'time'
        self.cg_calendar = 'solar'
        self.cg_gender = '通用'
        self.dlr_mode = 'now'
        self._syncing_tabs = False
        self.set_default_size(960, 720)
        self.set_size_request(864, 664)
        self.set_app_paintable(True)
        self._xuan_cache = None
        self.connect('draw', self._on_window_draw)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        outer.set_border_width(24)
        self.add(outer)

        # Header with title, vermilion square seal, subtitle & quiet ink underline tabs
        header = Gtk.Box(spacing=12)
        heading = label('指间 · 推步记')
        heading.set_name('title')
        self.subtitle = label('三枚硬币，六次成卦，保留原始记录', 'subtitle')
        self.subtitle.set_valign(Gtk.Align.END)
        self.subtitle.set_margin_bottom(4)
        header.pack_start(heading, False, False, 0)
        header.pack_start(SealStamp('推', '步', 24), False, False, 2)
        header.pack_start(self.subtitle, False, False, 4)

        tab_track = Gtk.Box(spacing=8)
        tab_track.get_style_context().add_class('nav-track')
        tab_track.set_valign(Gtk.Align.END)
        self.tab_liuyao = Gtk.RadioButton.new_with_label(None, '六爻')
        self.tab_liuyao.set_mode(False)
        self.tab_liuyao.get_style_context().add_class('nav-btn')
        self.tab_xlr = Gtk.RadioButton.new_with_label_from_widget(self.tab_liuyao, '小六壬')
        self.tab_xlr.set_mode(False)
        self.tab_xlr.get_style_context().add_class('nav-btn')
        self.tab_cg = Gtk.RadioButton.new_with_label_from_widget(self.tab_liuyao, '称骨')
        self.tab_cg.set_mode(False)
        self.tab_cg.get_style_context().add_class('nav-btn')
        self.tab_dlr = Gtk.RadioButton.new_with_label_from_widget(self.tab_liuyao, '大六壬')
        self.tab_dlr.set_mode(False)
        self.tab_dlr.get_style_context().add_class('nav-btn')
        self.tab_liuyao.connect('toggled', lambda b: self._on_tab_toggled('liuyao', b))
        self.tab_xlr.connect('toggled', lambda b: self._on_tab_toggled('xiaoliuren', b))
        self.tab_cg.connect('toggled', lambda b: self._on_tab_toggled('chenggu', b))
        self.tab_dlr.connect('toggled', lambda b: self._on_tab_toggled('daliuren', b))
        tab_track.pack_start(self.tab_liuyao, False, False, 0)
        tab_track.pack_start(self.tab_xlr, False, False, 0)
        tab_track.pack_start(self.tab_dlr, False, False, 0)
        tab_track.pack_start(self.tab_cg, False, False, 0)
        header.pack_end(tab_track, False, False, 0)
        outer.pack_start(header, False, False, 0)
        outer.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)

        body = Gtk.Box(spacing=16)
        outer.pack_start(body, True, True, 4)

        # Left sidebar (236px) + vertical ink rule
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        sidebar.set_size_request(236, -1)
        body.pack_start(sidebar, False, False, 0)
        body.pack_start(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL), False, False, 0)

        sidebar_header = Gtk.Box(spacing=8)
        sidebar_header.pack_start(label('记录簿', 'section'), True, True, 0)
        self.count_label = label('0 条', 'muted', 'mono', xalign=1)
        sidebar_header.pack_end(self.count_label, False, False, 0)
        sidebar.pack_start(sidebar_header, False, False, 0)

        self.new_button = Gtk.Button(label='＋ 新起一卦')
        self.new_button.connect('clicked', self.new)
        sidebar.pack_start(self.new_button, False, False, 0)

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

        # Main workspace card with Gtk.Stack
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        panel.set_name('panel')
        body.pack_start(panel, True, True, 0)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.NONE)
        panel.pack_start(self.stack, True, True, 0)

        self._build_liuyao_page()
        self._build_xlr_page()
        self._build_cg_page()
        self._build_dlr_page()

        bottom_bar = Gtk.Box(spacing=12)
        self.status = label('每次起卦自动保存，关闭后可继续', 'muted')
        self.status.set_line_wrap(True)
        bottom_bar.pack_start(self.status, True, True, 0)
        bottom_bar.pack_end(label('传统文化学习与娱乐参考，不作为决策依据', 'muted', xalign=1), False, False, 0)
        outer.pack_start(bottom_bar, False, False, 0)

        self.reload_history()
        records = self.store.records()
        if records:
            self.current = records[0]
            self.history.select_row(self.history.get_row_at_index(0))
        self.render()

    def _on_window_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        if self._xuan_cache is None or self._xuan_cache.get_width() != w or self._xuan_cache.get_height() != h:
            self._xuan_cache = _make_xuan_surface(max(w, 1), max(h, 1))
        cr.set_source_surface(self._xuan_cache, 0, 0)
        cr.paint()
        return False

    def _build_liuyao_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)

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
        page.pack_start(question_block, False, False, 0)

        coin_box = Gtk.Box(spacing=16)
        coin_box.set_name('coin-tray')
        self.coin_tray = CoinTray()
        coin_box.pack_start(self.coin_tray, True, True, 0)
        self.coins_summary = label('准备抛币', 'secondary', 'tnum', xalign=1)
        self.coins_summary.set_justify(Gtk.Justification.RIGHT)
        self.coins_summary.set_valign(Gtk.Align.CENTER)
        coin_box.pack_end(self.coins_summary, False, False, 0)
        page.pack_start(coin_box, False, False, 0)

        ledger_header = Gtk.Box(spacing=12)
        self.progress = label('由下往上逐爻记录', 'section')
        self.progress_count = label('0 / 6', 'muted', 'mono', xalign=1)
        ledger_header.pack_start(self.progress, False, False, 0)
        ledger_header.pack_end(self.progress_count, False, False, 0)
        page.pack_start(ledger_header, False, False, 0)

        grid = Gtk.Grid(column_spacing=24, row_spacing=8)
        page.pack_start(grid, True, True, 0)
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

        page.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)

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
        page.pack_start(footer_block, False, False, 0)

        self.stack.add_named(page, 'liuyao')

    def _build_xlr_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)

        q_block = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        q_head = Gtk.Box(spacing=12)
        q_head.pack_start(label('所问事项', 'section'), False, False, 0)
        self.xlr_timestamp = label('起课时记录本地时间与时区', 'muted', 'mono', xalign=1)
        q_head.pack_end(self.xlr_timestamp, True, True, 0)
        q_block.pack_start(q_head, False, False, 0)
        self.xlr_question = Gtk.Entry()
        self.xlr_question.set_placeholder_text('选填，例如：今天出行是否顺利')
        self.xlr_question.set_max_length(500)
        q_block.pack_start(self.xlr_question, False, False, 0)
        page.pack_start(q_block, False, False, 0)

        # Controls row: palace mode (9 / 6) + method (time / numbers / random)
        ctrl_row = Gtk.Box(spacing=16)
        mode_track = Gtk.Box(spacing=4)
        mode_track.get_style_context().add_class('seg-track')
        self.xlr_mode_9 = Gtk.RadioButton.new_with_label(None, '九宫')
        self.xlr_mode_9.set_mode(False)
        self.xlr_mode_9.get_style_context().add_class('seg-btn')
        self.xlr_mode_6 = Gtk.RadioButton.new_with_label_from_widget(self.xlr_mode_9, '六宫')
        self.xlr_mode_6.set_mode(False)
        self.xlr_mode_6.get_style_context().add_class('seg-btn')
        self.xlr_mode_9.connect('toggled', lambda b: self._on_xlr_mode(9, b))
        self.xlr_mode_6.connect('toggled', lambda b: self._on_xlr_mode(6, b))
        mode_track.pack_start(self.xlr_mode_9, False, False, 0)
        mode_track.pack_start(self.xlr_mode_6, False, False, 0)
        ctrl_row.pack_start(mode_track, False, False, 0)

        method_track = Gtk.Box(spacing=4)
        method_track.get_style_context().add_class('seg-track')
        self.xlr_m_time = Gtk.RadioButton.new_with_label(None, '时间起课')
        self.xlr_m_time.set_mode(False)
        self.xlr_m_time.get_style_context().add_class('seg-btn')
        self.xlr_m_num = Gtk.RadioButton.new_with_label_from_widget(self.xlr_m_time, '报数起课')
        self.xlr_m_num.set_mode(False)
        self.xlr_m_num.get_style_context().add_class('seg-btn')
        self.xlr_m_rand = Gtk.RadioButton.new_with_label_from_widget(self.xlr_m_time, '随机起课')
        self.xlr_m_rand.set_mode(False)
        self.xlr_m_rand.get_style_context().add_class('seg-btn')
        self.xlr_m_time.connect('toggled', lambda b: self._on_xlr_method('time', b))
        self.xlr_m_num.connect('toggled', lambda b: self._on_xlr_method('numbers', b))
        self.xlr_m_rand.connect('toggled', lambda b: self._on_xlr_method('random', b))
        method_track.pack_start(self.xlr_m_time, False, False, 0)
        method_track.pack_start(self.xlr_m_num, False, False, 0)
        method_track.pack_start(self.xlr_m_rand, False, False, 0)
        ctrl_row.pack_end(method_track, False, False, 0)
        page.pack_start(ctrl_row, False, False, 0)

        # Method-specific input / preview strip
        self.xlr_input_stack = Gtk.Stack()
        self.xlr_input_stack.set_transition_type(Gtk.StackTransitionType.NONE)
        self.xlr_time_hint = label('', 'secondary', 'tnum')
        self.xlr_input_stack.add_named(self.xlr_time_hint, 'time')

        num_box = Gtk.Box(spacing=8)
        num_box.pack_start(label('输入三数', 'secondary'), False, False, 0)
        self.xlr_num_entries = []
        for idx, placeholder in enumerate(('第一数', '第二数', '第三数')):
            entry = Gtk.Entry()
            entry.get_style_context().add_class('num-entry')
            entry.get_style_context().add_class('mono')
            entry.set_width_chars(7)
            entry.set_max_length(6)
            entry.set_placeholder_text(placeholder)
            num_box.pack_start(entry, False, False, 0)
            self.xlr_num_entries.append(entry)
        self.xlr_input_stack.add_named(num_box, 'numbers')

        self.xlr_rand_hint = label('点击下方「起一课」，由操作系统加密随机源独立抽取三数', 'secondary')
        self.xlr_input_stack.add_named(self.xlr_rand_hint, 'random')
        page.pack_start(self.xlr_input_stack, False, False, 0)

        # Moment: Cairo Palace Board
        board_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        board_wrap.set_name('xlr-board-wrap')
        self.palace_board = PalaceBoard()
        board_wrap.pack_start(self.palace_board, True, True, 0)
        page.pack_start(board_wrap, True, True, 0)

        # Three-step summary strip
        summary_row = Gtk.Box(spacing=16)
        self.xlr_step_labels = []
        for idx, name in enumerate(('初传', '中传', '末传')):
            lbl = label(f'{name} · 等待', 'muted', 'tnum')
            summary_row.pack_start(lbl, True, True, 0)
            self.xlr_step_labels.append(lbl)
        page.pack_start(summary_row, False, False, 0)

        page.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)

        footer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        actions = Gtk.Box(spacing=12)
        self.xlr_cast_button = Gtk.Button(label='起一课')
        self.xlr_cast_button.set_name('xlr-primary')
        self.xlr_cast_button.connect('clicked', self.cast_xlr)
        self.xlr_copy_button = Gtk.Button(label='复制给 AI')
        self.xlr_copy_button.set_name('xlr-copy')
        self.xlr_copy_button.connect('clicked', self.copy)
        actions.pack_start(self.xlr_cast_button, True, True, 0)
        actions.pack_start(self.xlr_copy_button, False, False, 0)
        footer.pack_start(actions, False, False, 0)
        self.xlr_rule_hint = label('', 'muted')
        footer.pack_start(self.xlr_rule_hint, False, False, 0)
        page.pack_start(footer, False, False, 0)

        self.stack.add_named(page, 'xiaoliuren')

    def _build_cg_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)

        q_block = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        q_head = Gtk.Box(spacing=12)
        q_head.pack_start(label('备注 / 姓名', 'section'), False, False, 0)
        self.cg_timestamp = label('测算时记录本地时间与时区', 'muted', 'mono', xalign=1)
        q_head.pack_end(self.cg_timestamp, True, True, 0)
        q_block.pack_start(q_head, False, False, 0)
        self.cg_question = Gtk.Entry()
        self.cg_question.set_placeholder_text('选填，例如：本人 / 某人称骨')
        self.cg_question.set_max_length(500)
        q_block.pack_start(self.cg_question, False, False, 0)
        page.pack_start(q_block, False, False, 0)

        # Calendar & gender segmented controls
        ctrl_row = Gtk.Box(spacing=16)
        cal_track = Gtk.Box(spacing=4)
        cal_track.get_style_context().add_class('seg-track')
        self.cg_cal_solar = Gtk.RadioButton.new_with_label(None, '公历')
        self.cg_cal_solar.set_mode(False)
        self.cg_cal_solar.get_style_context().add_class('seg-btn')
        self.cg_cal_lunar = Gtk.RadioButton.new_with_label_from_widget(self.cg_cal_solar, '农历')
        self.cg_cal_lunar.set_mode(False)
        self.cg_cal_lunar.get_style_context().add_class('seg-btn')
        self.cg_cal_solar.connect('toggled', lambda b: self._on_cg_cal('solar', b))
        self.cg_cal_lunar.connect('toggled', lambda b: self._on_cg_cal('lunar', b))
        cal_track.pack_start(self.cg_cal_solar, False, False, 0)
        cal_track.pack_start(self.cg_cal_lunar, False, False, 0)
        ctrl_row.pack_start(cal_track, False, False, 0)

        gen_track = Gtk.Box(spacing=4)
        gen_track.get_style_context().add_class('seg-track')
        self.cg_gen_buttons = {}
        first_gen = None
        for g in ('通用', '男命', '女命'):
            btn = Gtk.RadioButton.new_with_label(None, g) if first_gen is None else Gtk.RadioButton.new_with_label_from_widget(first_gen, g)
            if first_gen is None:
                first_gen = btn
            btn.set_mode(False)
            btn.get_style_context().add_class('seg-btn')
            btn.connect('toggled', lambda b, val=g: self._on_cg_gender(val, b))
            gen_track.pack_start(btn, False, False, 0)
            self.cg_gen_buttons[g] = btn
        ctrl_row.pack_end(gen_track, False, False, 0)
        page.pack_start(ctrl_row, False, False, 0)

        # Birth date & shichen input row
        birth_row = Gtk.Box(spacing=8)
        birth_row.pack_start(label('出生时间', 'secondary'), False, False, 0)
        self.cg_year = Gtk.Entry()
        self.cg_year.get_style_context().add_class('num-entry')
        self.cg_year.get_style_context().add_class('mono')
        self.cg_year.set_width_chars(6)
        self.cg_year.set_max_length(4)
        self.cg_year.set_placeholder_text('1996')
        self.cg_month = Gtk.Entry()
        self.cg_month.get_style_context().add_class('num-entry')
        self.cg_month.get_style_context().add_class('mono')
        self.cg_month.set_width_chars(4)
        self.cg_month.set_max_length(2)
        self.cg_month.set_placeholder_text('10')
        self.cg_day = Gtk.Entry()
        self.cg_day.get_style_context().add_class('num-entry')
        self.cg_day.get_style_context().add_class('mono')
        self.cg_day.set_width_chars(4)
        self.cg_day.set_max_length(2)
        self.cg_day.set_placeholder_text('15')
        self.cg_shichen = Gtk.ComboBoxText()
        shichen_ranges = [
            '23-01', '01-03', '03-05', '05-07', '07-09', '09-11',
            '11-13', '13-15', '15-17', '17-19', '19-21', '21-23',
        ]
        for idx, (sc, rng) in enumerate(zip(SHICHEN_NAMES, shichen_ranges), 1):
            self.cg_shichen.append(str(idx), f'{sc}时 ({rng})')
        self.cg_shichen.set_active(0)

        birth_row.pack_start(self.cg_year, False, False, 0)
        birth_row.pack_start(label('年', 'muted'), False, False, 0)
        birth_row.pack_start(self.cg_month, False, False, 0)
        birth_row.pack_start(label('月', 'muted'), False, False, 0)
        birth_row.pack_start(self.cg_day, False, False, 0)
        birth_row.pack_start(label('日', 'muted'), False, False, 0)
        birth_row.pack_start(self.cg_shichen, False, False, 4)
        page.pack_start(birth_row, False, False, 0)

        # Moment: Cairo four-pillar bone scale + vermilion seal
        board_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        board_wrap.set_name('cg-board-wrap')
        self.bone_board = BoneScaleBoard()
        board_wrap.pack_start(self.bone_board, True, True, 0)
        page.pack_start(board_wrap, True, True, 0)

        self.cg_source_label = label('输入出生年月日与时辰后点击「称骨测算」', 'secondary', 'tnum')
        page.pack_start(self.cg_source_label, False, False, 0)

        verse_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        verse_box.get_style_context().add_class('verse-box')
        verse_box.pack_start(label('称骨评语', 'muted'), False, False, 0)
        self.cg_verse_label = label('测算后显示传统称骨歌评语', 'muted')
        self.cg_verse_label.set_line_wrap(True)
        verse_box.pack_start(self.cg_verse_label, False, False, 0)
        page.pack_start(verse_box, False, False, 0)

        page.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)

        footer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        actions = Gtk.Box(spacing=12)
        self.cg_cast_button = Gtk.Button(label='称骨测算')
        self.cg_cast_button.set_name('cg-primary')
        self.cg_cast_button.connect('clicked', self.cast_cg)
        self.cg_copy_button = Gtk.Button(label='复制给 AI')
        self.cg_copy_button.set_name('cg-copy')
        self.cg_copy_button.connect('clicked', self.copy)
        actions.pack_start(self.cg_cast_button, True, True, 0)
        actions.pack_start(self.cg_copy_button, False, False, 0)
        footer.pack_start(actions, False, False, 0)
        footer.pack_start(label('依袁天罡称骨表，公历自动转离线农历 · 1 两 = 10 钱，结果可一键复制给 AI 解读', 'muted'), False, False, 0)
        page.pack_start(footer, False, False, 0)

        self.stack.add_named(page, 'chenggu')

    def _on_cg_cal(self, cal, button):
        if self._syncing_tabs or not button.get_active():
            return
        self.cg_calendar = cal
        if self.current and self.current.get('kind') == 'chenggu':
            self.history.unselect_all()
            self.current = None
        self.render()

    def _on_cg_gender(self, gender, button):
        if self._syncing_tabs or not button.get_active():
            return
        self.cg_gender = gender
        if self.current and self.current.get('kind') == 'chenggu':
            self.history.unselect_all()
            self.current = None
        self.render()

    def _build_dlr_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)

        q_block = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        q_head = Gtk.Box(spacing=12)
        q_head.pack_start(label('所问事项', 'section'), False, False, 0)
        self.dlr_timestamp = label('起课时记录本地时间与时区', 'muted', 'mono', xalign=1)
        q_head.pack_end(self.dlr_timestamp, True, True, 0)
        q_block.pack_start(q_head, False, False, 0)
        self.dlr_question = Gtk.Entry()
        self.dlr_question.set_placeholder_text('选填，例如：本月合作推进如何')
        self.dlr_question.set_max_length(500)
        q_block.pack_start(self.dlr_question, False, False, 0)
        page.pack_start(q_block, False, False, 0)

        ctrl_row = Gtk.Box(spacing=12)
        mode_track = Gtk.Box(spacing=4)
        mode_track.get_style_context().add_class('seg-track')
        self.dlr_m_now = Gtk.RadioButton.new_with_label(None, '实时起课')
        self.dlr_m_now.set_mode(False)
        self.dlr_m_now.get_style_context().add_class('seg-btn')
        self.dlr_m_custom = Gtk.RadioButton.new_with_label_from_widget(self.dlr_m_now, '指定时间')
        self.dlr_m_custom.set_mode(False)
        self.dlr_m_custom.get_style_context().add_class('seg-btn')
        self.dlr_m_now.connect('toggled', lambda b: self._on_dlr_mode('now', b))
        self.dlr_m_custom.connect('toggled', lambda b: self._on_dlr_mode('custom', b))
        mode_track.pack_start(self.dlr_m_now, False, False, 0)
        mode_track.pack_start(self.dlr_m_custom, False, False, 0)
        ctrl_row.pack_start(mode_track, False, False, 0)

        self.dlr_input_stack = Gtk.Stack()
        self.dlr_input_stack.set_transition_type(Gtk.StackTransitionType.NONE)
        self.dlr_now_hint = label('', 'secondary', 'tnum', xalign=1)
        self.dlr_input_stack.add_named(self.dlr_now_hint, 'now')

        custom_box = Gtk.Box(spacing=6)
        self.dlr_year = Gtk.Entry()
        self.dlr_month = Gtk.Entry()
        self.dlr_day = Gtk.Entry()
        self.dlr_hour = Gtk.Entry()
        for e, w, ml, ph in (
            (self.dlr_year, 5, 4, '2026'),
            (self.dlr_month, 3, 2, '11'),
            (self.dlr_day, 3, 2, '30'),
            (self.dlr_hour, 3, 2, '15'),
        ):
            e.get_style_context().add_class('num-entry')
            e.get_style_context().add_class('mono')
            e.set_width_chars(w)
            e.set_max_length(ml)
            e.set_placeholder_text(ph)
        for widget in (self.dlr_year, label('年', 'muted'), self.dlr_month, label('月', 'muted'),
                       self.dlr_day, label('日', 'muted'), self.dlr_hour, label('时', 'muted')):
            custom_box.pack_start(widget, False, False, 0)
        self.dlr_input_stack.add_named(custom_box, 'custom')
        ctrl_row.pack_end(self.dlr_input_stack, True, True, 0)
        page.pack_start(ctrl_row, False, False, 0)

        board_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        board_wrap.set_name('dlr-board-wrap')
        self.liuren_board = LiurenBoard()
        board_wrap.pack_start(self.liuren_board, True, True, 0)
        page.pack_start(board_wrap, True, True, 0)

        page.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)

        footer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        actions = Gtk.Box(spacing=12)
        self.dlr_cast_button = Gtk.Button(label='起大六壬课')
        self.dlr_cast_button.set_name('dlr-primary')
        self.dlr_cast_button.connect('clicked', self.cast_dlr)
        self.dlr_copy_button = Gtk.Button(label='复制给 AI')
        self.dlr_copy_button.set_name('dlr-copy')
        self.dlr_copy_button.connect('clicked', self.copy)
        actions.pack_start(self.dlr_cast_button, True, True, 0)
        actions.pack_start(self.dlr_copy_button, False, False, 0)
        footer.pack_start(actions, False, False, 0)
        footer.pack_start(label('中气换月将 · 九宗门取三传（《大六壬指南》）· 朱砂标初传与贵人', 'muted'), False, False, 0)
        page.pack_start(footer, False, False, 0)

        self.stack.add_named(page, 'daliuren')

    def _on_dlr_mode(self, mode, button):
        if self._syncing_tabs or not button.get_active():
            return
        self.dlr_mode = mode
        if self.current and self.current.get('kind') == 'daliuren':
            self.history.unselect_all()
            self.current = None
        self.render()

    def _on_tab_toggled(self, tab_name, button):
        if self._syncing_tabs or not button.get_active():
            return
        self.active_tab = tab_name
        if self.current and self.current.get('kind', 'liuyao') != tab_name:
            self.history.unselect_all()
            self.current = None
        self.render()

    def _on_xlr_mode(self, mode, button):
        if self._syncing_tabs or not button.get_active():
            return
        self.xlr_mode = mode
        if self.current and self.current.get('kind') == 'xiaoliuren':
            self.history.unselect_all()
            self.current = None
        self.render()

    def _on_xlr_method(self, method, button):
        if self._syncing_tabs or not button.get_active():
            return
        self.xlr_method = method
        if self.current and self.current.get('kind') == 'xiaoliuren':
            self.history.unselect_all()
            self.current = None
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
            if record.get('kind') == 'xiaoliuren':
                mode_tag = '九宫' if record['mode'] == 9 else '六宫'
                state_text = f"{mode_tag}·{record['steps'][2]}"
            elif record.get('kind') == 'chenggu':
                state_text = f"称骨·{record['total_text']}"
            elif record.get('kind') == 'daliuren':
                state_text = f"六壬·{record['keti']}"
            else:
                count = len(record['casts'])
                state_text = f'六爻·{count}/6'
            meta.pack_end(label(state_text, 'muted', 'tnum', xalign=1), False, False, 0)
            box.pack_start(meta, False, False, 0)
            row.add(box)
            self.history.add(row)
        self.history.show_all()

    def select(self, _, row):
        if row:
            self.current = row.record
            kind = self.current.get('kind', 'liuyao')
            self._syncing_tabs = True
            self.active_tab = kind
            if kind == 'xiaoliuren':
                self.tab_xlr.set_active(True)
                self.xlr_mode = int(self.current['mode'])
                self.xlr_method = self.current['method']
                (self.xlr_mode_9 if self.xlr_mode == 9 else self.xlr_mode_6).set_active(True)
                {'time': self.xlr_m_time, 'numbers': self.xlr_m_num, 'random': self.xlr_m_rand}[self.xlr_method].set_active(True)
            elif kind == 'chenggu':
                self.tab_cg.set_active(True)
                self.cg_calendar = self.current['calendar']
                self.cg_gender = self.current.get('gender', '通用')
                (self.cg_cal_solar if self.cg_calendar == 'solar' else self.cg_cal_lunar).set_active(True)
                self.cg_gen_buttons.get(self.cg_gender, self.cg_gen_buttons['通用']).set_active(True)
            elif kind == 'daliuren':
                self.tab_dlr.set_active(True)
            else:
                self.tab_liuyao.set_active(True)
            self._syncing_tabs = False
            self.render()
            if kind == 'xiaoliuren':
                self.status.set_text('已载入小六壬记录 · 可复制给 AI')
            elif kind == 'chenggu':
                self.status.set_text('已载入称骨记录 · 可复制给 AI')
            elif kind == 'daliuren':
                self.status.set_text('已载入大六壬记录 · 可复制给 AI')
            else:
                self.status.set_text('已载入记录 · ' + ('可复制给 AI' if len(self.current['casts']) == 6 else '可继续抛币'))

    def new(self, *_):
        self.history.unselect_all()
        self.current = None
        if self.active_tab == 'xiaoliuren':
            self.xlr_question.set_text('')
            for entry in self.xlr_num_entries:
                entry.set_text('')
            self.render()
            self.xlr_question.grab_focus()
            self.status.set_text('新起一课 · 之前的记录已保留在左侧')
        elif self.active_tab == 'chenggu':
            self.cg_question.set_text('')
            self.cg_year.set_text('')
            self.cg_month.set_text('')
            self.cg_day.set_text('')
            self.render()
            self.cg_year.grab_focus()
            self.status.set_text('新的称骨测算 · 之前的记录已保留在左侧')
        elif self.active_tab == 'daliuren':
            self.dlr_question.set_text('')
            self.render()
            self.dlr_question.grab_focus()
            self.status.set_text('新起大六壬课 · 之前的记录已保留在左侧')
        else:
            self.question.set_text('')
            self.render()
            self.question.grab_focus()
            self.status.set_text('新起一卦 · 之前的记录已保留在左侧')

    def render(self):
        self.stack.set_visible_child_name(self.active_tab)
        if self.active_tab == 'xiaoliuren':
            self.subtitle.set_text('三步顺推落宫，保留原始记录')
            self.new_button.set_label('＋ 新起一课')
            self._render_xiaoliuren()
        elif self.active_tab == 'chenggu':
            self.subtitle.set_text('四柱称骨计重，保留原始明细')
            self.new_button.set_label('＋ 新的测算')
            self._render_chenggu()
        elif self.active_tab == 'daliuren':
            self.subtitle.set_text('中气换将，九宗门取三传')
            self.new_button.set_label('＋ 新起一课')
            self._render_daliuren()
        else:
            self.subtitle.set_text('三枚硬币，六次成卦，保留原始记录')
            self.new_button.set_label('＋ 新起一卦')
            self._render_liuyao()
        self.delete_button.set_sensitive(self.current is not None)
        self.clear_button.set_sensitive(len(self.history.get_children()) > 0)

    def _render_liuyao(self):
        rec = self.current if (self.current and self.current.get('kind', 'liuyao') == 'liuyao') else None
        casts = rec['casts'] if rec else []
        n = len(casts)
        if rec:
            self.question.set_text(rec['question'])
        self.question.set_editable(n == 0)
        self.question.set_sensitive(True)
        self.timestamp.set_text(
            rec['started'].replace('T', ' ') if rec else '首次抛币时记录本地时间与时区'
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

    def _render_xiaoliuren(self):
        rec = self.current if (self.current and self.current.get('kind') == 'xiaoliuren') else None
        mode = int(rec['mode']) if rec else self.xlr_mode
        method = rec['method'] if rec else self.xlr_method
        self.xlr_input_stack.set_visible_child_name(method)

        if rec:
            self.xlr_question.set_text(rec['question'])
            self.xlr_question.set_editable(False)
            self.xlr_timestamp.set_text(rec['started'].replace('T', ' '))
            if method == 'time':
                nums = '、'.join(map(str, rec['numbers']))
                self.xlr_time_hint.set_text(f"{rec.get('meta', '')} → 取数 {nums}")
            elif method == 'numbers':
                for entry, val in zip(self.xlr_num_entries, rec['numbers']):
                    entry.set_text(str(val))
                    entry.set_editable(False)
            self.palace_board.set_state(mode, rec['steps'])
            for idx, (title, lbl) in enumerate(zip(('初传', '中传', '末传'), self.xlr_step_labels)):
                ctx = lbl.get_style_context()
                ctx.remove_class('muted')
                ctx.remove_class('secondary')
                ctx.remove_class('moving-text')
                lbl.set_text(f"{title}（{rec['numbers'][idx]}）· {rec['steps'][idx]}")
                ctx.add_class('moving-text' if idx == 2 else 'secondary')
            self.xlr_cast_button.set_sensitive(False)
            self.xlr_cast_button.set_label('本课已完成')
            self.xlr_copy_button.set_sensitive(True)
        else:
            self.xlr_question.set_editable(True)
            self.xlr_timestamp.set_text('起课时记录本地时间与时区')
            if method == 'time':
                info = lunar_time_info(datetime.now().astimezone())
                nums = '、'.join(map(str, info['numbers']))
                self.xlr_time_hint.set_text(f"当前：{info['label']} → 取数 {nums}")
            elif method == 'numbers':
                for entry in self.xlr_num_entries:
                    entry.set_editable(True)
            self.palace_board.set_state(mode, None)
            for title, lbl in zip(('初传', '中传', '末传'), self.xlr_step_labels):
                ctx = lbl.get_style_context()
                ctx.remove_class('secondary')
                ctx.remove_class('moving-text')
                ctx.add_class('muted')
                lbl.set_text(f'{title} · 等待')
            self.xlr_cast_button.set_sensitive(True)
            self.xlr_cast_button.set_label('起一课')
            self.xlr_copy_button.set_sensitive(False)

        palaces = '、'.join(XLR_MODES[mode])
        prefix = '九宫' if mode == 9 else '六宫'
        self.xlr_rule_hint.set_text(f'{prefix}：{palaces} · 三步顺推，朱砂标末传')

    def _render_chenggu(self):
        rec = self.current if (self.current and self.current.get('kind') == 'chenggu') else None
        if rec:
            self.cg_question.set_text(rec['question'])
            self.cg_question.set_editable(False)
            self.cg_timestamp.set_text(rec['started'].replace('T', ' '))
            y = rec.get('input_year', rec['lunar_year'])
            m = rec.get('input_month', rec['lunar_month'])
            d = rec.get('input_day', rec['lunar_day'])
            self.cg_year.set_text(str(y))
            self.cg_month.set_text(str(m))
            self.cg_day.set_text(str(d))
            for e in (self.cg_year, self.cg_month, self.cg_day):
                e.set_editable(False)
            self.cg_shichen.set_sensitive(False)
            self.cg_shichen.set_active(rec['shichen'] - 1)
            self.bone_board.set_record(rec)
            self.cg_source_label.set_text(f"{rec['source_label']} · {rec.get('gender', '通用')}")
            verse = rec.get('verse') or get_verse(rec['total_qian'])
            vctx = self.cg_verse_label.get_style_context()
            vctx.remove_class('muted')
            vctx.add_class('verse-text')
            self.cg_verse_label.set_text(verse or '暂无对应评语')
            self.cg_cast_button.set_sensitive(False)
            self.cg_cast_button.set_label('已保存测算')
            self.cg_copy_button.set_sensitive(True)
        else:
            self.cg_question.set_editable(True)
            self.cg_timestamp.set_text('测算时记录本地时间与时区')
            for e in (self.cg_year, self.cg_month, self.cg_day):
                e.set_editable(True)
            self.cg_shichen.set_sensitive(True)
            self.bone_board.set_record(None)
            self.cg_source_label.set_text('输入出生年月日与时辰后点击「称骨测算」')
            vctx = self.cg_verse_label.get_style_context()
            vctx.remove_class('verse-text')
            vctx.add_class('muted')
            self.cg_verse_label.set_text('测算后显示传统称骨歌评语')
            self.cg_cast_button.set_sensitive(True)
            self.cg_cast_button.set_label('称骨测算')
            self.cg_copy_button.set_sensitive(False)

    def _render_daliuren(self):
        rec = self.current if (self.current and self.current.get('kind') == 'daliuren') else None
        self.dlr_input_stack.set_visible_child_name('now' if rec else self.dlr_mode)
        if rec:
            self.dlr_question.set_text(rec['question'])
            self.dlr_question.set_editable(False)
            self.dlr_timestamp.set_text(rec['started'].replace('T', ' '))
            self.dlr_now_hint.set_text(
                f"{rec['yue_jiang']}将（{rec['yue_jiang_name']}）加{rec['zhan_shi']}时 · {rec['keti']}"
            )
            self.liuren_board.set_record(rec)
            self.dlr_cast_button.set_sensitive(False)
            self.dlr_cast_button.set_label('本课已完成')
            self.dlr_copy_button.set_sensitive(True)
        else:
            self.dlr_question.set_editable(True)
            self.dlr_timestamp.set_text('起课时记录本地时间与时区')
            if self.dlr_mode == 'now':
                now = datetime.now().astimezone()
                info = four_pillars_and_general(now)
                yj = DLR_BRANCHES[info['yue_jiang']]
                zs = DLR_BRANCHES[info['hour'][1]]
                ds = DLR_STEMS[info['day'][0]] + DLR_BRANCHES[info['day'][1]]
                self.dlr_now_hint.set_text(f"当前：{ds}日 · {yj}将（{YUEJIANG_NAMES[info['yue_jiang']]}）加{zs}时")
            self.liuren_board.set_record(None)
            self.dlr_cast_button.set_sensitive(True)
            self.dlr_cast_button.set_label('起大六壬课')
            self.dlr_copy_button.set_sensitive(False)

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
        if not self.confirm('删除当前记录？', f'将永久删除「{title}」，此操作不可撤销。', '删除'):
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
                self.xlr_question.set_text('')
                self.render()
                self.status.set_text('已删除该条记录 · 当前无历史记录')
        except (OSError, sqlite3.Error) as exc:
            self.status.set_text(f'删除失败：{exc}')

    def clear_all(self, *_):
        count = len(self.history.get_children())
        if count == 0:
            return
        if not self.confirm('清空全部记录？', f'将永久删除全部 {count} 条记录，此操作不可撤销。', '清空全部'):
            return
        try:
            deleted = self.store.clear()
            self.reload_history()
            self.current = None
            self.question.set_text('')
            self.xlr_question.set_text('')
            self.render()
            self.status.set_text(f'已清空 {deleted} 条历史记录')
        except (OSError, sqlite3.Error) as exc:
            self.status.set_text(f'清空失败：{exc}')

    def cast(self, *_):
        try:
            rec = self.current if (self.current and self.current.get('kind', 'liuyao') == 'liuyao') else None
            self.current = self.store.append(rec, self.question.get_text(), toss())
            self.reload_history()
            for row in self.history.get_children():
                if row.record['id'] == self.current['id']:
                    self.history.select_row(row)
                    break
            self.render()
            self.status.set_text('六爻已成 · 可复制给 AI' if len(self.current['casts']) == 6 else '已保存 · 可继续抛币')
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.set_text(f'保存失败，未确认本次结果：{exc}')

    def cast_xlr(self, *_):
        try:
            numbers = None
            if self.xlr_method == 'numbers':
                raw = [e.get_text().strip() for e in self.xlr_num_entries]
                if any(not s or not s.isdigit() or int(s) < 1 for s in raw):
                    raise ValueError('请在三个输入框中填入正整数（≥ 1）')
                numbers = [int(s) for s in raw]
            self.current = self.store.add_xiaoliuren(
                self.xlr_question.get_text(), self.xlr_mode, self.xlr_method, numbers=numbers
            )
            self.reload_history()
            for row in self.history.get_children():
                if row.record['id'] == self.current['id']:
                    self.history.select_row(row)
                    break
            self.render()
            self.status.set_text(f"小六壬已起课（{' → '.join(self.current['steps'])}）· 可复制给 AI")
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.set_text(f'起课失败：{exc}')

    def cast_cg(self, *_):
        try:
            raw = [e.get_text().strip() for e in (self.cg_year, self.cg_month, self.cg_day)]
            if any(not s or not s.isdigit() for s in raw):
                raise ValueError('请完整输入出生年、月、日数字')
            year, month, day = (int(s) for s in raw)
            sc = int(self.cg_shichen.get_active_id() or '1')
            self.current = self.store.add_chenggu(
                self.cg_question.get_text(), self.cg_calendar, year, month, day, sc, gender=self.cg_gender
            )
            self.reload_history()
            for row in self.history.get_children():
                if row.record['id'] == self.current['id']:
                    self.history.select_row(row)
                    break
            self.render()
            self.status.set_text(f"称骨测算已保存（{self.current['total_text']}）· 可复制给 AI")
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.set_text(f'测算失败：{exc}')

    def cast_dlr(self, *_):
        try:
            target = None
            if self.dlr_mode == 'custom':
                raw = [e.get_text().strip() for e in (self.dlr_year, self.dlr_month, self.dlr_day, self.dlr_hour)]
                if any(not s or not s.isdigit() for s in raw):
                    raise ValueError('请完整输入年、月、日、时（0–23）')
                y, m, d, h = (int(s) for s in raw)
                tz = datetime.now().astimezone().tzinfo
                target = datetime(y, m, d, h, 0, tzinfo=tz)
            self.current = self.store.add_daliuren(self.dlr_question.get_text(), dt=target)
            self.reload_history()
            for row in self.history.get_children():
                if row.record['id'] == self.current['id']:
                    self.history.select_row(row)
                    break
            self.render()
            self.status.set_text(f"大六壬已起课（{self.current['keti']}）· 可复制给 AI")
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.set_text(f'起课失败：{exc}')

    def copy(self, *_):
        if not self.current:
            return
        if self.current.get('kind') == 'xiaoliuren':
            clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            clipboard.set_text(export_text(self.current), -1)
            clipboard.store()
            self.status.set_text('已复制小六壬问题、宫制、三数与三传落宫结果')
        elif self.current.get('kind') == 'chenggu':
            clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            clipboard.set_text(export_text(self.current), -1)
            clipboard.store()
            self.status.set_text('已复制称骨四项骨重明细与总骨重')
        elif self.current.get('kind') == 'daliuren':
            clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            clipboard.set_text(export_text(self.current), -1)
            clipboard.store()
            self.status.set_text('已复制大六壬四柱、天地盘、四课与三传')
        elif len(self.current['casts']) == 6:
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
                                       text='指间 · 推步记启动失败')
            dialog.format_secondary_text(str(exc))
            dialog.run()
            dialog.destroy()
            application.quit()
    app.connect('activate', activate)
    return app.run(None)


if __name__ == '__main__':
    raise SystemExit(run())
