#!/usr/bin/env python3
"""六爻 · 抛币记：cross-platform Tkinter UI (Liuyao + Xiao Liuren 6/9-palace)."""
import ctypes
from datetime import datetime
import os
from pathlib import Path
import sqlite3
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from core import Store, toss, export_text, NAMES, POSITIONS, XLR_MODES
from chenggu import get_verse
from daliuren import four_pillars_and_general, STEMS as DLR_STEMS, BRANCHES as DLR_BRANCHES, YUEJIANG_NAMES
from lunar import lunar_time_info, SHICHEN_NAMES


COLORS = {
    'bg': '#f2ece0',
    'panel': '#f6f1e6',
    'tray': '#f6f1e6',
    'well': '#f2ece0',
    'track': '#f2ece0',
    'selected': '#f6f1e6',
    'hover': '#eae3d4',
    'border': '#d8d2c5',
    'border_strong': '#4e5350',
    'ink_outer': '#2c302e',
    'text': '#1c1f1e',
    'secondary': '#4e5350',
    'muted': '#7e837e',
    'primary': '#1c1f1e',
    'primary_hover': '#2f3432',
    'primary_disabled': '#a8aba6',
    'hit_bg': '#edf0ed',
    'final_bg': '#f8eeec',
    'danger': '#a22c24',
    'danger_bg': '#f6e7e5',
    'vermilion': '#a22c24',
    'disabled_bg': '#ece6da',
    'disabled_fg': '#9ea29d',
}


def ui_font():
    return 'STSong' if sys.platform == 'win32' else 'Noto Serif CJK SC'


def kai_font():
    return 'KaiTi' if sys.platform == 'win32' else 'STKaiti'


def mono_font():
    return 'Consolas' if sys.platform == 'win32' else 'Noto Sans Mono CJK SC'


def default_db_path():
    if sys.platform == 'win32':
        base = os.environ.get('LOCALAPPDATA') or str(Path.home() / 'AppData/Local')
        return Path(base) / 'liuyao/records.sqlite3'
    data = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
    if not data.is_absolute():
        raise ValueError('XDG_DATA_HOME 必须为绝对路径')
    return data / 'liuyao/records.sqlite3'


def enable_windows_dpi():
    if sys.platform != 'win32':
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class CoinTray(tk.Canvas):
    """Three tactile bronze square-hole coins drawn on Tk Canvas."""

    def __init__(self, master):
        super().__init__(master, width=248, height=76, bg=COLORS['tray'],
                         highlightthickness=0, bd=0)
        self.coins = None
        self.font_family = ui_font()
        self.redraw()

    def set_coins(self, coins):
        self.coins = list(coins) if coins else None
        self.redraw()

    def redraw(self):
        self.delete('all')
        radius = 22
        cy = 30
        spacing = 76
        start_x = 34
        for idx in range(3):
            cx = start_x + idx * spacing
            coin = self.coins[idx] if self.coins else None
            if coin is None:
                self.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                                 outline='#ccc5b8', width=1.5, dash=(4, 3))
                hole = 6.5
                self.create_rectangle(cx - hole, cy - hole, cx + hole, cy + hole,
                                      outline='#ccc5b8', width=1.4)
                self.create_text(cx, cy + radius + 13, text='待抛',
                                 fill=COLORS['muted'], font=(self.font_family, 9))
                continue

            self.create_oval(cx - radius, cy - radius + 2, cx + radius, cy + radius + 2,
                             fill='#dfd8cc', outline='')
            if coin == 2:
                fill, inner, rim, caption = '#c49d5d', '#d4b277', '#7a592b', '字 · 2'
            else:
                fill, inner, rim, caption = '#a39074', '#b5a389', '#60503c', '背 · 3'

            self.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                             fill=fill, outline=rim, width=1.5)
            self.create_oval(cx - radius + 3, cy - radius + 3, cx + radius - 3, cy + radius - 3,
                             fill=inner, outline='#e7d9bf', width=1)
            if coin == 2:
                self.create_text(cx, cy - 13, text='通', fill='#553a19', font=(self.font_family, 7))
                self.create_text(cx, cy + 13, text='宝', fill='#553a19', font=(self.font_family, 7))
            hole = 6
            self.create_rectangle(cx - hole, cy - hole, cx + hole, cy + hole,
                                  fill=COLORS['tray'], outline=rim, width=1.4)
            self.create_text(cx, cy + radius + 13, text=caption,
                             fill=COLORS['secondary'], font=(self.font_family, 9))


class YaoBar(tk.Canvas):
    """Single hexagram line with vermilion moving-line signature mark."""

    def __init__(self, master, is_changed=False):
        width = 96 if is_changed else 116
        super().__init__(master, width=width, height=24, bg=COLORS['panel'],
                         highlightthickness=0, bd=0)
        self.is_changed = is_changed
        self.value = None
        self.moving = False
        self.redraw()

    def set_state(self, value, moving=False):
        self.value = value
        self.moving = moving
        self.redraw()

    def redraw(self):
        self.delete('all')
        cy = 12
        bar_w = 88
        bar_h = 7
        y0, y1 = cy - bar_h / 2, cy + bar_h / 2

        if self.value is None:
            self.create_line(0, cy, bar_w, cy, fill='#d6cfc3', width=2, dash=(4, 4))
            return

        color = COLORS['vermilion'] if (self.is_changed and self.moving) else '#25211c'
        if self.value % 2 == 1:
            self.create_rectangle(0, y0, bar_w, y1, fill=color, outline=color)
        else:
            gap = 16
            seg = (bar_w - gap) / 2
            self.create_rectangle(0, y0, seg, y1, fill=color, outline=color)
            self.create_rectangle(seg + gap, y0, bar_w, y1, fill=color, outline=color)

        if not self.is_changed and self.moving:
            mark_x = bar_w + 13
            if self.value == 9:
                self.create_oval(mark_x - 4, cy - 4, mark_x + 4, cy + 4,
                                 outline=COLORS['vermilion'], width=1.6)
            else:
                self.create_line(mark_x - 3.5, cy - 3.5, mark_x + 3.5, cy + 3.5,
                                 fill=COLORS['vermilion'], width=1.6)
                self.create_line(mark_x + 3.5, cy - 3.5, mark_x - 3.5, cy + 3.5,
                                 fill=COLORS['vermilion'], width=1.6)


class PalaceBoard(tk.Canvas):
    """Xiao Liuren 6-palace (3x2) or 9-palace (3x3) board on Tk Canvas."""

    def __init__(self, master):
        super().__init__(master, width=480, height=224, bg=COLORS['tray'],
                         highlightthickness=0, bd=0)
        self.mode = 9
        self.steps = None
        self.font_ui = ui_font()
        self.font_mono = mono_font()
        self.bind('<Configure>', lambda _e: self.redraw())
        self.redraw()

    def set_state(self, mode, steps=None):
        self.mode = int(mode)
        self.steps = list(steps) if steps else None
        self.redraw()

    def redraw(self):
        self.delete('all')
        width = max(self.winfo_width(), 420)
        height = max(self.winfo_height(), 200)
        palaces = XLR_MODES[self.mode]
        cols = 3
        rows = 3 if self.mode == 9 else 2
        gap = 8
        cell_w = (width - gap * (cols - 1)) / cols
        cell_h = (height - gap * (rows - 1)) / rows

        marks = {}
        if self.steps:
            for ch, palace in zip(('初', '中', '末'), self.steps):
                marks.setdefault(palace, []).append(ch)

        for idx, name in enumerate(palaces):
            r, c = divmod(idx, cols)
            x0 = c * (cell_w + gap)
            y0 = r * (cell_h + gap)
            x1, y1 = x0 + cell_w, y0 + cell_h
            tags = marks.get(name, [])
            is_final = '末' in tags
            is_hit = bool(tags)

            bg = COLORS['final_bg'] if is_final else (COLORS['hit_bg'] if is_hit else COLORS['panel'])
            outline = COLORS['vermilion'] if is_final else (COLORS['primary'] if is_hit else COLORS['border'])
            lw = 1.6 if is_final else (1.2 if is_hit else 1.0)
            self.create_rectangle(x0 + 1, y0 + 1, x1 - 1, y1 - 1, fill=bg, outline=outline, width=lw)

            self.create_text(x0 + 12, y0 + 14, text=str(idx + 1), fill=COLORS['muted'],
                             font=(self.font_mono, 8), anchor='nw')
            fg = COLORS['vermilion'] if is_final else (COLORS['primary'] if is_hit else COLORS['text'])
            self.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=name, fill=fg,
                             font=(self.font_ui, 13, 'bold' if is_final else 'normal'))

            if tags:
                badge = '·'.join(tags)
                badge_bg = COLORS['vermilion'] if is_final else COLORS['primary']
                bw = 14 * len(tags) + 12
                bx1 = x1 - 8
                bx0 = bx1 - bw
                by0, by1 = y0 + 8, y0 + 26
                self.create_rectangle(bx0, by0, bx1, by1, fill=badge_bg, outline=badge_bg)
                self.create_text((bx0 + bx1) / 2, (by0 + by1) / 2, text=badge,
                                 fill=COLORS['panel'], font=(self.font_ui, 8))


class BoneScaleBoard(tk.Canvas):
    """Four-pillar bone weights + vermilion total weight seal on Tk Canvas."""

    def __init__(self, master):
        super().__init__(master, width=480, height=176, bg=COLORS['tray'],
                         highlightthickness=0, bd=0)
        self.record = None
        self.font_ui = ui_font()
        self.font_mono = mono_font()
        self.bind('<Configure>', lambda _e: self.redraw())
        self.redraw()

    def set_record(self, record):
        self.record = record
        self.redraw()

    def redraw(self):
        self.delete('all')
        width = max(self.winfo_width(), 440)
        height = max(self.winfo_height(), 168)
        gap = 8
        total_w = max(144, width * 0.30)
        left_w = width - total_w - gap * 2
        card_w = (left_w - gap * 3) / 4

        pillars = self.record['pillars'] if self.record else [
            dict(name=n, label='待测', text='—') for n in ('年骨', '月骨', '日骨', '时骨')
        ]
        for idx, p in enumerate(pillars):
            x0 = idx * (card_w + gap)
            x1 = x0 + card_w
            cx = (x0 + x1) / 2
            self.create_rectangle(x0 + 1, 1, x1 - 1, height - 1,
                                  fill=COLORS['panel'], outline=COLORS['border'], width=1)
            self.create_text(cx, height * 0.24, text=p['name'], fill=COLORS['muted'], font=(self.font_ui, 9))
            self.create_text(cx, height * 0.54, text=p['label'],
                             fill=COLORS['text'] if self.record else COLORS['muted'],
                             font=(self.font_ui, 12))
            self.create_text(cx, height * 0.80, text=p['text'],
                             fill=COLORS['secondary'] if self.record else COLORS['muted'],
                             font=(self.font_ui, 10))

        tx0 = left_w + gap * 2
        tx1 = width
        tcx = (tx0 + tx1) / 2
        if self.record:
            self.create_rectangle(tx0 + 1, 1, tx1 - 1, height - 1,
                                  fill=COLORS['final_bg'], outline=COLORS['vermilion'], width=1.6)
            self.create_text(tcx, height * 0.24, text='总骨重', fill=COLORS['vermilion'], font=(self.font_ui, 9))
            self.create_text(tcx, height * 0.55, text=self.record['total_text'],
                             fill=COLORS['vermilion'], font=(self.font_ui, 17, 'bold'))
            self.create_text(tcx, height * 0.82, text=f"{self.record['total_qian'] / 10:.1f} 两",
                             fill=COLORS['muted'], font=(self.font_mono, 9))
        else:
            self.create_rectangle(tx0 + 1, 1, tx1 - 1, height - 1,
                                  fill=COLORS['panel'], outline=COLORS['border_strong'],
                                  width=1.2, dash=(4, 3))
            self.create_text(tcx, height * 0.38, text='总骨重', fill=COLORS['muted'], font=(self.font_ui, 9))
            self.create_text(tcx, height * 0.62, text='待测算', fill=COLORS['muted'], font=(self.font_ui, 12))


DLR_RING = {
    5: (0, 0), 6: (0, 1), 7: (0, 2), 8: (0, 3),
    4: (1, 0),                       9: (1, 3),
    3: (2, 0),                      10: (2, 3),
    2: (3, 0), 1: (3, 1), 0: (3, 2), 11: (3, 3),
}


class LiurenBoard(tk.Canvas):
    """Da Liuren 4x4 sky-earth plate + Four Lessons + Three Transmissions on Tk Canvas."""

    def __init__(self, master):
        super().__init__(master, width=520, height=256, bg=COLORS['tray'],
                         highlightthickness=0, bd=0)
        self.record = None
        self.font_ui = ui_font()
        self.bind('<Configure>', lambda _e: self.redraw())
        self.redraw()

    def set_record(self, record):
        self.record = record
        self.redraw()

    def redraw(self):
        self.delete('all')
        width = max(self.winfo_width(), 500)
        height = max(self.winfo_height(), 248)
        gap = 8
        plate_w = min(height, width * 0.56)
        right_x = plate_w + 16
        right_w = max(180, width - right_x)

        cell_gap = 4
        cell_s = (plate_w - cell_gap * 3) / 4
        for eb, (r, c) in DLR_RING.items():
            x0 = c * (cell_s + cell_gap)
            y0 = r * (cell_s + cell_gap)
            x1, y1 = x0 + cell_s, y0 + cell_s
            self.create_rectangle(x0 + 1, y0 + 1, x1 - 1, y1 - 1,
                                  fill=COLORS['panel'], outline=COLORS['border'], width=1)
            self.create_text(x0 + 6, y0 + 6, text=DLR_BRANCHES[eb], fill=COLORS['muted'],
                             font=(self.font_ui, 7), anchor='nw')
            if self.record:
                sky_ch = self.record['sky_board'][eb]
                gen_ch = self.record['generals_by_earth'][eb]
                self.create_text((x0 + x1) / 2, y0 + cell_s * 0.62, text=sky_ch,
                                 fill=COLORS['text'], font=(self.font_ui, 12))
                gen_fg = COLORS['vermilion'] if gen_ch == '贵' else COLORS['primary']
                self.create_text(x1 - 6, y0 + 6, text=gen_ch, fill=gen_fg,
                                 font=(self.font_ui, 8), anchor='ne')
            else:
                self.create_text((x0 + x1) / 2, y0 + cell_s * 0.62, text='·',
                                 fill=COLORS['muted'], font=(self.font_ui, 11))

        cx = cell_s + cell_gap + (cell_s * 2 + cell_gap) / 2
        cy = cell_s + cell_gap
        ch = cell_s * 2 + cell_gap
        if self.record:
            p = self.record['pillars']
            self.create_text(cx, cy + ch * 0.20, text=f'{p[0]} {p[1]}', fill=COLORS['secondary'], font=(self.font_ui, 9))
            self.create_text(cx, cy + ch * 0.38, text=f'{p[2]} {p[3]}', fill=COLORS['text'], font=(self.font_ui, 9, 'bold'))
            self.create_text(cx, cy + ch * 0.58,
                             text=f"{self.record['yue_jiang']}将加{self.record['zhan_shi']}时 · {self.record['guiren_mode']}",
                             fill=COLORS['primary'], font=(self.font_ui, 8))
            self.create_text(cx, cy + ch * 0.76, text=self.record['keti'],
                             fill=COLORS['vermilion'], font=(self.font_ui, 10, 'bold'))
            self.create_text(cx, cy + ch * 0.92, text=f"空：{' '.join(self.record['xunkong'])}",
                             fill=COLORS['muted'], font=(self.font_ui, 8))
        else:
            self.create_text(cx, cy + ch * 0.45, text='天地盘', fill=COLORS['muted'], font=(self.font_ui, 10))
            self.create_text(cx, cy + ch * 0.65, text='待起课', fill=COLORS['muted'], font=(self.font_ui, 9))

        top_h = (height - gap) * 0.48
        bot_y = top_h + gap
        bot_h = height - bot_y

        self.create_rectangle(right_x + 1, 1, right_x + right_w - 1, top_h - 1,
                              fill=COLORS['panel'], outline=COLORS['border'], width=1)
        self.create_text(right_x + 10, 8, text='四课（右起一至四）', fill=COLORS['muted'],
                         font=(self.font_ui, 8), anchor='nw')
        if self.record:
            col_w = (right_w - 20) / 4
            for i, lesson in enumerate(reversed(self.record['sike'])):
                lx = right_x + 10 + i * col_w + col_w / 2
                gen_fg = COLORS['vermilion'] if lesson['general'] == '贵' else COLORS['primary']
                self.create_text(lx, top_h * 0.38, text=lesson['general'], fill=gen_fg, font=(self.font_ui, 9))
                self.create_text(lx, top_h * 0.62, text=lesson['upper'], fill=COLORS['text'], font=(self.font_ui, 12))
                self.create_text(lx, top_h * 0.85, text=lesson['lower'], fill=COLORS['secondary'], font=(self.font_ui, 10))
        else:
            self.create_text(right_x + right_w / 2, top_h * 0.60, text='待排四课',
                             fill=COLORS['muted'], font=(self.font_ui, 10))

        self.create_rectangle(right_x + 1, bot_y + 1, right_x + right_w - 1, height - 1,
                              fill=COLORS['panel'], outline=COLORS['border'], width=1)
        self.create_text(right_x + 10, bot_y + 8, text='三传', fill=COLORS['muted'],
                         font=(self.font_ui, 8), anchor='nw')
        if self.record:
            row_h = (bot_h - 24) / 3
            for idx, s in enumerate(self.record['sanchuan']):
                ry = bot_y + 24 + idx * row_h + row_h / 2
                fg = COLORS['vermilion'] if idx == 0 else COLORS['text']
                kong = ' · 空' if s['kong'] else ''
                self.create_text(right_x + 12, ry,
                                 text=f"{s['stage']}　{s['liuqin']} {s['branch']}　{s['general']}{kong}",
                                 fill=fg, font=(self.font_ui, 10, 'bold' if idx == 0 else 'normal'), anchor='w')
        else:
            self.create_text(right_x + right_w / 2, bot_y + bot_h * 0.60, text='待取三传',
                             fill=COLORS['muted'], font=(self.font_ui, 10))


class LiuyaoApp:
    def __init__(self, root, store):
        self.root = root
        self.store = store
        self.current = None
        self.records_cache = []
        self.active_tab = 'liuyao'
        self.xlr_mode = 9
        self.xlr_method = 'time'
        self.cg_calendar = 'solar'
        self.cg_gender = '通用'
        self.dlr_mode = 'now'
        self.font_ui = ui_font()
        self.font_kai = kai_font()
        self.font_mono = mono_font()

        self.root.title('指间 · 推步记')
        self.root.geometry('960x720')
        self.root.minsize(864, 664)
        self.root.configure(bg=COLORS['bg'])

        outer = tk.Frame(self.root, bg=COLORS['bg'], padx=24, pady=20)
        outer.pack(fill='both', expand=True)

        # Header with serif title + vermilion seal + quiet ink tabs
        header = tk.Frame(outer, bg=COLORS['bg'])
        header.pack(fill='x', pady=(0, 10))
        tk.Label(header, text='指 间 · 推 步 记', bg=COLORS['bg'], fg=COLORS['text'],
                 font=(self.font_ui, 19)).pack(side='left')
        seal = tk.Canvas(header, width=24, height=24, bg=COLORS['vermilion'], highlightthickness=0, bd=0)
        seal.create_text(12, 7, text='推', fill=COLORS['panel'], font=(self.font_ui, 7))
        seal.create_text(12, 17, text='步', fill=COLORS['panel'], font=(self.font_ui, 7))
        seal.pack(side='left', padx=(8, 12), pady=(4, 0))
        self.subtitle = tk.Label(header, text='三枚硬币，六次成卦，保留原始记录', bg=COLORS['bg'],
                                 fg=COLORS['secondary'], font=(self.font_kai, 10))
        self.subtitle.pack(side='left', pady=(6, 0))

        tab_track = tk.Frame(header, bg=COLORS['bg'])
        tab_track.pack(side='right')
        self.tab_buttons = {}
        for key, text in (('liuyao', '六爻'), ('xiaoliuren', '小六壬'), ('daliuren', '大六壬'), ('chenggu', '称骨')):
            btn = tk.Button(tab_track, text=text, command=lambda k=key: self.switch_tab(k),
                            relief='flat', bd=0, padx=10, pady=4, cursor='hand2',
                            bg=COLORS['bg'], activebackground=COLORS['bg'],
                            font=(self.font_ui, 11))
            btn.pack(side='left', padx=4)
            self.tab_buttons[key] = btn

        tk.Frame(outer, bg=COLORS['border_strong'], height=1).pack(fill='x', pady=(0, 14))

        # Body: left sidebar + vertical ink divider + 乌丝栏 double-line main frame
        body = tk.Frame(outer, bg=COLORS['bg'])
        body.pack(fill='both', expand=True)

        sidebar = tk.Frame(body, bg=COLORS['bg'], width=236)
        sidebar.pack(side='left', fill='y', padx=(0, 14))
        sidebar.pack_propagate(False)

        tk.Frame(body, bg=COLORS['border'], width=1).pack(side='left', fill='y', padx=(0, 18))

        side_head = tk.Frame(sidebar, bg=COLORS['bg'])
        side_head.pack(fill='x', pady=(0, 10))
        tk.Label(side_head, text='记 录 簿', bg=COLORS['bg'], fg=COLORS['text'],
                 font=(self.font_ui, 11)).pack(side='left')
        self.count_label = tk.Label(side_head, text='0 条', bg=COLORS['bg'],
                                    fg=COLORS['muted'], font=(self.font_mono, 9))
        self.count_label.pack(side='right')

        self.new_button = tk.Button(
            sidebar, text='＋ 新起一卦', command=self.new,
            bg=COLORS['bg'], fg=COLORS['text'], activebackground=COLORS['hover'],
            activeforeground=COLORS['text'], relief='solid', bd=1,
            highlightthickness=0, cursor='hand2', pady=6, font=(self.font_ui, 10),
        )
        self.new_button.pack(fill='x', pady=(0, 12))

        well = tk.Frame(sidebar, bg=COLORS['bg'], bd=0)
        well.pack(fill='both', expand=True, pady=(0, 12))

        self.history_canvas = tk.Canvas(well, bg=COLORS['bg'], highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(well, orient='vertical', command=self.history_canvas.yview)
        self.history_inner = tk.Frame(self.history_canvas, bg=COLORS['bg'])
        self.history_window = self.history_canvas.create_window((0, 0), window=self.history_inner, anchor='nw')
        self.history_canvas.configure(yscrollcommand=scrollbar.set)
        self.history_canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        self.history_inner.bind('<Configure>', lambda _e: self.history_canvas.configure(
            scrollregion=self.history_canvas.bbox('all')))
        self.history_canvas.bind('<Configure>', lambda e: self.history_canvas.itemconfigure(
            self.history_window, width=e.width))

        side_actions = tk.Frame(sidebar, bg=COLORS['bg'])
        side_actions.pack(fill='x')
        self.delete_button = tk.Button(
            side_actions, text='删除当前', command=self.delete_current,
            bg=COLORS['bg'], fg=COLORS['danger'], activebackground=COLORS['danger_bg'],
            activeforeground=COLORS['danger'], disabledforeground=COLORS['disabled_fg'],
            relief='solid', bd=1, highlightthickness=0, cursor='hand2', pady=5, font=(self.font_ui, 9),
        )
        self.clear_button = tk.Button(
            side_actions, text='清空全部', command=self.clear_all,
            bg=COLORS['bg'], fg=COLORS['danger'], activebackground=COLORS['danger_bg'],
            activeforeground=COLORS['danger'], disabledforeground=COLORS['disabled_fg'],
            relief='solid', bd=1, highlightthickness=0, cursor='hand2', pady=5, font=(self.font_ui, 9),
        )
        self.delete_button.pack(side='left', fill='x', expand=True, padx=(0, 4))
        self.clear_button.pack(side='left', fill='x', expand=True, padx=(4, 0))

        # Right workspace: traditional 乌丝栏 double-line frame (outer 2px + 3px gap + inner 1px)
        wusilan_outer = tk.Frame(body, bg=COLORS['panel'], highlightbackground=COLORS['ink_outer'],
                                 highlightthickness=2, padx=3, pady=3)
        wusilan_outer.pack(side='left', fill='both', expand=True)
        self.panel = tk.Frame(wusilan_outer, bg=COLORS['panel'], highlightbackground=COLORS['border'],
                              highlightthickness=1, padx=22, pady=18)
        self.panel.pack(fill='both', expand=True)

        self._build_liuyao_page()
        self._build_xlr_page()
        self._build_cg_page()
        self._build_dlr_page()

        bottom_bar = tk.Frame(outer, bg=COLORS['bg'])
        bottom_bar.pack(fill='x', pady=(12, 0))
        self.status = tk.Label(bottom_bar, text='每次起卦自动保存，关闭后可继续',
                               bg=COLORS['bg'], fg=COLORS['muted'], font=(self.font_ui, 9), anchor='w')
        self.status.pack(side='left', fill='x', expand=True)
        tk.Label(bottom_bar, text='传统文化学习与娱乐参考，不作为决策依据',
                 bg=COLORS['bg'], fg=COLORS['muted'], font=(self.font_ui, 9), anchor='e').pack(side='right')

        self.reload_history()
        if self.records_cache:
            self.current = self.records_cache[0]
            self.active_tab = self.current.get('kind', 'liuyao')
            if self.active_tab == 'xiaoliuren':
                self.xlr_mode = int(self.current['mode'])
                self.xlr_method = self.current['method']
            self.reload_history()
        self.render()

    def _build_liuyao_page(self):
        self.liuyao_page = tk.Frame(self.panel, bg=COLORS['panel'])
        q_head = tk.Frame(self.liuyao_page, bg=COLORS['panel'])
        q_head.pack(fill='x', pady=(0, 8))
        tk.Label(q_head, text='所问事项', bg=COLORS['panel'], fg=COLORS['text'],
                 font=(self.font_ui, 11, 'bold')).pack(side='left')
        self.timestamp = tk.Label(q_head, text='首次抛币时记录本地时间与时区',
                                  bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_mono, 9))
        self.timestamp.pack(side='right')

        self.question_var = tk.StringVar()
        self.question = tk.Entry(
            self.liuyao_page, textvariable=self.question_var,
            bg=COLORS['panel'], fg=COLORS['text'], insertbackground=COLORS['text'],
            readonlybackground=COLORS['tray'], relief='solid', bd=1,
            highlightthickness=1, highlightbackground=COLORS['border_strong'],
            highlightcolor=COLORS['primary'], font=(self.font_ui, 10),
        )
        self.question.pack(fill='x', ipady=6, pady=(0, 16))

        tray = tk.Frame(self.liuyao_page, bg=COLORS['tray'], highlightbackground=COLORS['border'],
                        highlightthickness=1, padx=16, pady=10)
        tray.pack(fill='x', pady=(0, 16))
        self.coin_tray = CoinTray(tray)
        self.coin_tray.pack(side='left')
        self.coins_summary = tk.Label(tray, text='准备抛币', bg=COLORS['tray'],
                                      fg=COLORS['secondary'], justify='right', font=(self.font_ui, 10))
        self.coins_summary.pack(side='right', padx=(12, 4))

        ledger_head = tk.Frame(self.liuyao_page, bg=COLORS['panel'])
        ledger_head.pack(fill='x', pady=(0, 8))
        self.progress = tk.Label(ledger_head, text='由下往上逐爻记录', bg=COLORS['panel'],
                                 fg=COLORS['text'], font=(self.font_ui, 11, 'bold'))
        self.progress.pack(side='left')
        self.progress_count = tk.Label(ledger_head, text='0 / 6', bg=COLORS['panel'],
                                       fg=COLORS['muted'], font=(self.font_mono, 9))
        self.progress_count.pack(side='right')

        grid = tk.Frame(self.liuyao_page, bg=COLORS['panel'])
        grid.pack(fill='both', expand=True, pady=(0, 12))
        for text, col in (('爻位', 0), ('本卦', 1), ('变卦', 2), ('结果', 3)):
            tk.Label(grid, text=text, bg=COLORS['panel'], fg=COLORS['muted'],
                     font=(self.font_ui, 9), anchor='w').grid(row=0, column=col, sticky='w', padx=(0, 20), pady=(0, 6))

        self.rows = {}
        for row_idx, i in enumerate(reversed(range(6)), 1):
            pos = tk.Label(grid, text=POSITIONS[i], bg=COLORS['panel'], fg=COLORS['secondary'],
                           font=(self.font_ui, 10), anchor='w')
            base_bar = YaoBar(grid, is_changed=False)
            changed_bar = YaoBar(grid, is_changed=True)
            result = tk.Label(grid, text='等待', bg=COLORS['panel'], fg=COLORS['muted'],
                              font=(self.font_ui, 10), anchor='w')
            pos.grid(row=row_idx, column=0, sticky='w', padx=(0, 20), pady=4)
            base_bar.grid(row=row_idx, column=1, sticky='w', padx=(0, 20), pady=4)
            changed_bar.grid(row=row_idx, column=2, sticky='w', padx=(0, 20), pady=4)
            result.grid(row=row_idx, column=3, sticky='w', pady=4)
            self.rows[i] = (pos, base_bar, changed_bar, result)

        tk.Frame(self.liuyao_page, bg=COLORS['border'], height=1).pack(fill='x', pady=(4, 16))

        actions = tk.Frame(self.liuyao_page, bg=COLORS['panel'])
        actions.pack(fill='x', pady=(0, 8))
        self.cast_button = tk.Button(
            actions, text='抛三枚硬币 · 第 1 次', command=self.cast,
            bg=COLORS['primary'], fg=COLORS['panel'],
            activebackground=COLORS['primary_hover'], activeforeground=COLORS['panel'],
            disabledforeground=COLORS['panel'], relief='flat', bd=0,
            cursor='hand2', pady=10, font=(self.font_ui, 11, 'bold'),
        )
        self.copy_button = tk.Button(
            actions, text='复制给 AI', command=self.copy,
            bg=COLORS['panel'], fg=COLORS['text'],
            activebackground=COLORS['hover'], activeforeground=COLORS['text'],
            disabledforeground=COLORS['disabled_fg'], relief='solid', bd=1,
            cursor='hand2', padx=16, pady=10, font=(self.font_ui, 10),
        )
        self.cast_button.pack(side='left', fill='x', expand=True, padx=(0, 12))
        self.copy_button.pack(side='right')

        tk.Label(self.liuyao_page, text='字面 = 2，背面 = 3 · 6 老阴、9 老阳为动爻 · 初爻在下，上爻在上',
                 bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_ui, 9), anchor='w').pack(fill='x')

    def _build_xlr_page(self):
        self.xlr_page = tk.Frame(self.panel, bg=COLORS['panel'])
        q_head = tk.Frame(self.xlr_page, bg=COLORS['panel'])
        q_head.pack(fill='x', pady=(0, 8))
        tk.Label(q_head, text='所问事项', bg=COLORS['panel'], fg=COLORS['text'],
                 font=(self.font_ui, 11, 'bold')).pack(side='left')
        self.xlr_timestamp = tk.Label(q_head, text='起课时记录本地时间与时区',
                                      bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_mono, 9))
        self.xlr_timestamp.pack(side='right')

        self.xlr_question_var = tk.StringVar()
        self.xlr_question = tk.Entry(
            self.xlr_page, textvariable=self.xlr_question_var,
            bg=COLORS['panel'], fg=COLORS['text'], insertbackground=COLORS['text'],
            readonlybackground=COLORS['tray'], relief='solid', bd=1,
            highlightthickness=1, highlightbackground=COLORS['border_strong'],
            highlightcolor=COLORS['primary'], font=(self.font_ui, 10),
        )
        self.xlr_question.pack(fill='x', ipady=6, pady=(0, 12))

        # Controls row: palace mode + method
        ctrl_row = tk.Frame(self.xlr_page, bg=COLORS['panel'])
        ctrl_row.pack(fill='x', pady=(0, 12))

        mode_track = tk.Frame(ctrl_row, bg=COLORS['track'], highlightbackground=COLORS['border'],
                              highlightthickness=1, padx=3, pady=3)
        mode_track.pack(side='left')
        self.xlr_mode_buttons = {}
        for m, text in ((9, '九宫'), (6, '六宫')):
            btn = tk.Button(mode_track, text=text, command=lambda v=m: self.set_xlr_mode(v),
                            relief='flat', bd=0, padx=12, pady=3, cursor='hand2', font=(self.font_ui, 9))
            btn.pack(side='left', padx=1)
            self.xlr_mode_buttons[m] = btn

        method_track = tk.Frame(ctrl_row, bg=COLORS['track'], highlightbackground=COLORS['border'],
                                highlightthickness=1, padx=3, pady=3)
        method_track.pack(side='right')
        self.xlr_method_buttons = {}
        for k, text in (('time', '时间起课'), ('numbers', '报数起课'), ('random', '随机起课')):
            btn = tk.Button(method_track, text=text, command=lambda v=k: self.set_xlr_method(v),
                            relief='flat', bd=0, padx=10, pady=3, cursor='hand2', font=(self.font_ui, 9))
            btn.pack(side='left', padx=1)
            self.xlr_method_buttons[k] = btn

        # Method-specific input bar
        self.xlr_context = tk.Frame(self.xlr_page, bg=COLORS['panel'], height=32)
        self.xlr_context.pack(fill='x', pady=(0, 12))
        self.xlr_time_hint = tk.Label(self.xlr_context, text='', bg=COLORS['panel'],
                                      fg=COLORS['secondary'], font=(self.font_ui, 9), anchor='w')
        self.xlr_rand_hint = tk.Label(self.xlr_context, text='点击下方「起一课」，由操作系统加密随机源独立抽取三数',
                                      bg=COLORS['panel'], fg=COLORS['secondary'], font=(self.font_ui, 9), anchor='w')
        self.xlr_num_frame = tk.Frame(self.xlr_context, bg=COLORS['panel'])
        tk.Label(self.xlr_num_frame, text='输入三数', bg=COLORS['panel'], fg=COLORS['secondary'],
                 font=(self.font_ui, 9)).pack(side='left', padx=(0, 8))
        self.xlr_num_vars = [tk.StringVar(), tk.StringVar(), tk.StringVar()]
        self.xlr_num_entries = []
        for var in self.xlr_num_vars:
            e = tk.Entry(self.xlr_num_frame, textvariable=var, width=8,
                         bg=COLORS['panel'], fg=COLORS['text'], readonlybackground=COLORS['tray'],
                         relief='solid', bd=1, highlightthickness=1,
                         highlightbackground=COLORS['border_strong'], highlightcolor=COLORS['primary'],
                         font=(self.font_mono, 10))
            e.pack(side='left', padx=(0, 8), ipady=2)
            self.xlr_num_entries.append(e)

        # Moment: Palace Board
        board_wrap = tk.Frame(self.xlr_page, bg=COLORS['tray'], highlightbackground=COLORS['border'],
                              highlightthickness=1, padx=12, pady=12)
        board_wrap.pack(fill='both', expand=True, pady=(0, 12))
        self.palace_board = PalaceBoard(board_wrap)
        self.palace_board.pack(fill='both', expand=True)

        # Summary strip
        summary = tk.Frame(self.xlr_page, bg=COLORS['panel'])
        summary.pack(fill='x', pady=(0, 12))
        self.xlr_step_labels = []
        for title in ('初传', '中传', '末传'):
            lbl = tk.Label(summary, text=f'{title} · 等待', bg=COLORS['panel'],
                           fg=COLORS['muted'], font=(self.font_ui, 10), anchor='w')
            lbl.pack(side='left', fill='x', expand=True)
            self.xlr_step_labels.append(lbl)

        tk.Frame(self.xlr_page, bg=COLORS['border'], height=1).pack(fill='x', pady=(0, 16))

        actions = tk.Frame(self.xlr_page, bg=COLORS['panel'])
        actions.pack(fill='x', pady=(0, 8))
        self.xlr_cast_button = tk.Button(
            actions, text='起一课', command=self.cast_xlr,
            bg=COLORS['primary'], fg=COLORS['panel'],
            activebackground=COLORS['primary_hover'], activeforeground=COLORS['panel'],
            disabledforeground=COLORS['panel'], relief='flat', bd=0,
            cursor='hand2', pady=10, font=(self.font_ui, 11, 'bold'),
        )
        self.xlr_copy_button = tk.Button(
            actions, text='复制给 AI', command=self.copy,
            bg=COLORS['panel'], fg=COLORS['text'],
            activebackground=COLORS['hover'], activeforeground=COLORS['text'],
            disabledforeground=COLORS['disabled_fg'], relief='solid', bd=1,
            cursor='hand2', padx=16, pady=10, font=(self.font_ui, 10),
        )
        self.xlr_cast_button.pack(side='left', fill='x', expand=True, padx=(0, 12))
        self.xlr_copy_button.pack(side='right')

        self.xlr_rule_hint = tk.Label(self.xlr_page, text='', bg=COLORS['panel'],
                                      fg=COLORS['muted'], font=(self.font_ui, 9), anchor='w')
        self.xlr_rule_hint.pack(fill='x')

    def _build_cg_page(self):
        self.cg_page = tk.Frame(self.panel, bg=COLORS['panel'])
        q_head = tk.Frame(self.cg_page, bg=COLORS['panel'])
        q_head.pack(fill='x', pady=(0, 8))
        tk.Label(q_head, text='备注 / 姓名', bg=COLORS['panel'], fg=COLORS['text'],
                 font=(self.font_ui, 11, 'bold')).pack(side='left')
        self.cg_timestamp = tk.Label(q_head, text='测算时记录本地时间与时区',
                                     bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_mono, 9))
        self.cg_timestamp.pack(side='right')

        self.cg_question_var = tk.StringVar()
        self.cg_question = tk.Entry(
            self.cg_page, textvariable=self.cg_question_var,
            bg=COLORS['panel'], fg=COLORS['text'], insertbackground=COLORS['text'],
            readonlybackground=COLORS['tray'], relief='solid', bd=1,
            highlightthickness=1, highlightbackground=COLORS['border_strong'],
            highlightcolor=COLORS['primary'], font=(self.font_ui, 10),
        )
        self.cg_question.pack(fill='x', ipady=6, pady=(0, 12))

        ctrl_row = tk.Frame(self.cg_page, bg=COLORS['panel'])
        ctrl_row.pack(fill='x', pady=(0, 12))
        cal_track = tk.Frame(ctrl_row, bg=COLORS['track'], highlightbackground=COLORS['border'],
                             highlightthickness=1, padx=3, pady=3)
        cal_track.pack(side='left')
        self.cg_cal_buttons = {}
        for k, text in (('solar', '公历'), ('lunar', '农历')):
            btn = tk.Button(cal_track, text=text, command=lambda v=k: self.set_cg_calendar(v),
                            relief='flat', bd=0, padx=12, pady=3, cursor='hand2', font=(self.font_ui, 9))
            btn.pack(side='left', padx=1)
            self.cg_cal_buttons[k] = btn

        gen_track = tk.Frame(ctrl_row, bg=COLORS['track'], highlightbackground=COLORS['border'],
                             highlightthickness=1, padx=3, pady=3)
        gen_track.pack(side='right')
        self.cg_gen_buttons = {}
        for g in ('通用', '男命', '女命'):
            btn = tk.Button(gen_track, text=g, command=lambda v=g: self.set_cg_gender(v),
                            relief='flat', bd=0, padx=10, pady=3, cursor='hand2', font=(self.font_ui, 9))
            btn.pack(side='left', padx=1)
            self.cg_gen_buttons[g] = btn

        birth_row = tk.Frame(self.cg_page, bg=COLORS['panel'])
        birth_row.pack(fill='x', pady=(0, 12))
        tk.Label(birth_row, text='出生时间', bg=COLORS['panel'], fg=COLORS['secondary'],
                 font=(self.font_ui, 9)).pack(side='left', padx=(0, 8))
        self.cg_year_var = tk.StringVar()
        self.cg_month_var = tk.StringVar()
        self.cg_day_var = tk.StringVar()
        self.cg_year = tk.Entry(birth_row, textvariable=self.cg_year_var, width=6,
                                bg=COLORS['panel'], fg=COLORS['text'], readonlybackground=COLORS['tray'],
                                relief='solid', bd=1, font=(self.font_mono, 10))
        self.cg_month = tk.Entry(birth_row, textvariable=self.cg_month_var, width=4,
                                 bg=COLORS['panel'], fg=COLORS['text'], readonlybackground=COLORS['tray'],
                                 relief='solid', bd=1, font=(self.font_mono, 10))
        self.cg_day = tk.Entry(birth_row, textvariable=self.cg_day_var, width=4,
                               bg=COLORS['panel'], fg=COLORS['text'], readonlybackground=COLORS['tray'],
                               relief='solid', bd=1, font=(self.font_mono, 10))
        self.cg_year.pack(side='left', ipady=2)
        tk.Label(birth_row, text='年', bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_ui, 9)).pack(side='left', padx=(4, 8))
        self.cg_month.pack(side='left', ipady=2)
        tk.Label(birth_row, text='月', bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_ui, 9)).pack(side='left', padx=(4, 8))
        self.cg_day.pack(side='left', ipady=2)
        tk.Label(birth_row, text='日', bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_ui, 9)).pack(side='left', padx=(4, 8))

        shichen_ranges = [
            '23-01', '01-03', '03-05', '05-07', '07-09', '09-11',
            '11-13', '13-15', '15-17', '17-19', '19-21', '21-23',
        ]
        self.cg_shichen_options = [f'{sc}时 ({rng})' for sc, rng in zip(SHICHEN_NAMES, shichen_ranges)]
        self.cg_shichen_var = tk.StringVar(value=self.cg_shichen_options[0])
        self.cg_shichen = ttk.Combobox(birth_row, textvariable=self.cg_shichen_var,
                                       values=self.cg_shichen_options, state='readonly', width=13)
        self.cg_shichen.pack(side='left', padx=(4, 0))

        board_wrap = tk.Frame(self.cg_page, bg=COLORS['tray'], highlightbackground=COLORS['border'],
                              highlightthickness=1, padx=12, pady=12)
        board_wrap.pack(fill='both', expand=True, pady=(0, 12))
        self.bone_board = BoneScaleBoard(board_wrap)
        self.bone_board.pack(fill='both', expand=True)

        self.cg_source_label = tk.Label(self.cg_page, text='输入出生年月日与时辰后点击「称骨测算」',
                                        bg=COLORS['panel'], fg=COLORS['secondary'], font=(self.font_ui, 9), anchor='w')
        self.cg_source_label.pack(fill='x', pady=(0, 8))

        verse_box = tk.Frame(self.cg_page, bg=COLORS['tray'], highlightbackground=COLORS['border'],
                             highlightthickness=1, padx=14, pady=10)
        verse_box.pack(fill='x', pady=(0, 12))
        tk.Label(verse_box, text='称骨评语', bg=COLORS['tray'], fg=COLORS['muted'],
                 font=(self.font_ui, 8), anchor='w').pack(fill='x', pady=(0, 4))
        self.cg_verse_label = tk.Label(verse_box, text='测算后显示传统称骨歌评语',
                                       bg=COLORS['tray'], fg=COLORS['muted'],
                                       font=(self.font_ui, 10), anchor='w', justify='left', wraplength=540)
        self.cg_verse_label.pack(fill='x')

        tk.Frame(self.cg_page, bg=COLORS['border'], height=1).pack(fill='x', pady=(0, 16))

        actions = tk.Frame(self.cg_page, bg=COLORS['panel'])
        actions.pack(fill='x', pady=(0, 8))
        self.cg_cast_button = tk.Button(
            actions, text='称骨测算', command=self.cast_cg,
            bg=COLORS['primary'], fg=COLORS['panel'],
            activebackground=COLORS['primary_hover'], activeforeground=COLORS['panel'],
            disabledforeground=COLORS['panel'], relief='flat', bd=0,
            cursor='hand2', pady=10, font=(self.font_ui, 11, 'bold'),
        )
        self.cg_copy_button = tk.Button(
            actions, text='复制给 AI', command=self.copy,
            bg=COLORS['panel'], fg=COLORS['text'],
            activebackground=COLORS['hover'], activeforeground=COLORS['text'],
            disabledforeground=COLORS['disabled_fg'], relief='solid', bd=1,
            cursor='hand2', padx=16, pady=10, font=(self.font_ui, 10),
        )
        self.cg_cast_button.pack(side='left', fill='x', expand=True, padx=(0, 12))
        self.cg_copy_button.pack(side='right')

        tk.Label(self.cg_page, text='依袁天罡称骨表，公历自动转离线农历 · 1 两 = 10 钱，结果可一键复制给 AI 解读',
                 bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_ui, 9), anchor='w').pack(fill='x')

    def set_cg_calendar(self, cal):
        self.cg_calendar = cal
        if self.current and self.current.get('kind') == 'chenggu':
            self.current = None
            self.reload_history()
        self.render()

    def set_cg_gender(self, gender):
        self.cg_gender = gender
        if self.current and self.current.get('kind') == 'chenggu':
            self.current = None
            self.reload_history()
        self.render()

    def _build_dlr_page(self):
        self.dlr_page = tk.Frame(self.panel, bg=COLORS['panel'])
        q_head = tk.Frame(self.dlr_page, bg=COLORS['panel'])
        q_head.pack(fill='x', pady=(0, 8))
        tk.Label(q_head, text='所问事项', bg=COLORS['panel'], fg=COLORS['text'],
                 font=(self.font_ui, 11, 'bold')).pack(side='left')
        self.dlr_timestamp = tk.Label(q_head, text='起课时记录本地时间与时区',
                                      bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_mono, 9))
        self.dlr_timestamp.pack(side='right')

        self.dlr_question_var = tk.StringVar()
        self.dlr_question = tk.Entry(
            self.dlr_page, textvariable=self.dlr_question_var,
            bg=COLORS['panel'], fg=COLORS['text'], insertbackground=COLORS['text'],
            readonlybackground=COLORS['tray'], relief='solid', bd=1,
            highlightthickness=1, highlightbackground=COLORS['border_strong'],
            highlightcolor=COLORS['primary'], font=(self.font_ui, 10),
        )
        self.dlr_question.pack(fill='x', ipady=6, pady=(0, 12))

        ctrl_row = tk.Frame(self.dlr_page, bg=COLORS['panel'])
        ctrl_row.pack(fill='x', pady=(0, 12))
        mode_track = tk.Frame(ctrl_row, bg=COLORS['track'], highlightbackground=COLORS['border'],
                              highlightthickness=1, padx=3, pady=3)
        mode_track.pack(side='left')
        self.dlr_mode_buttons = {}
        for k, text in (('now', '实时起课'), ('custom', '指定时间')):
            btn = tk.Button(mode_track, text=text, command=lambda v=k: self.set_dlr_mode(v),
                            relief='flat', bd=0, padx=10, pady=3, cursor='hand2', font=(self.font_ui, 9))
            btn.pack(side='left', padx=1)
            self.dlr_mode_buttons[k] = btn

        self.dlr_now_hint = tk.Label(ctrl_row, text='', bg=COLORS['panel'],
                                     fg=COLORS['secondary'], font=(self.font_ui, 9), anchor='e')
        self.dlr_custom_frame = tk.Frame(ctrl_row, bg=COLORS['panel'])
        self.dlr_year_var = tk.StringVar()
        self.dlr_month_var = tk.StringVar()
        self.dlr_day_var = tk.StringVar()
        self.dlr_hour_var = tk.StringVar()
        for var, w, suffix in ((self.dlr_year_var, 5, '年'), (self.dlr_month_var, 3, '月'),
                               (self.dlr_day_var, 3, '日'), (self.dlr_hour_var, 3, '时')):
            tk.Entry(self.dlr_custom_frame, textvariable=var, width=w,
                     bg=COLORS['panel'], fg=COLORS['text'], relief='solid', bd=1,
                     font=(self.font_mono, 9)).pack(side='left', ipady=2)
            tk.Label(self.dlr_custom_frame, text=suffix, bg=COLORS['panel'],
                     fg=COLORS['muted'], font=(self.font_ui, 9)).pack(side='left', padx=(2, 6))

        board_wrap = tk.Frame(self.dlr_page, bg=COLORS['tray'], highlightbackground=COLORS['border'],
                              highlightthickness=1, padx=12, pady=12)
        board_wrap.pack(fill='both', expand=True, pady=(0, 12))
        self.liuren_board = LiurenBoard(board_wrap)
        self.liuren_board.pack(fill='both', expand=True)

        tk.Frame(self.dlr_page, bg=COLORS['border'], height=1).pack(fill='x', pady=(0, 16))

        actions = tk.Frame(self.dlr_page, bg=COLORS['panel'])
        actions.pack(fill='x', pady=(0, 8))
        self.dlr_cast_button = tk.Button(
            actions, text='起大六壬课', command=self.cast_dlr,
            bg=COLORS['primary'], fg=COLORS['panel'],
            activebackground=COLORS['primary_hover'], activeforeground=COLORS['panel'],
            disabledforeground=COLORS['panel'], relief='flat', bd=0,
            cursor='hand2', pady=10, font=(self.font_ui, 11, 'bold'),
        )
        self.dlr_copy_button = tk.Button(
            actions, text='复制给 AI', command=self.copy,
            bg=COLORS['panel'], fg=COLORS['text'],
            activebackground=COLORS['hover'], activeforeground=COLORS['text'],
            disabledforeground=COLORS['disabled_fg'], relief='solid', bd=1,
            cursor='hand2', padx=16, pady=10, font=(self.font_ui, 10),
        )
        self.dlr_cast_button.pack(side='left', fill='x', expand=True, padx=(0, 12))
        self.dlr_copy_button.pack(side='right')

        tk.Label(self.dlr_page, text='中气换月将 · 九宗门取三传（《大六壬指南》）· 朱砂标初传与贵人',
                 bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_ui, 9), anchor='w').pack(fill='x')

    def set_dlr_mode(self, mode):
        self.dlr_mode = mode
        if self.current and self.current.get('kind') == 'daliuren':
            self.current = None
            self.reload_history()
        self.render()

    def switch_tab(self, tab):
        if self.active_tab == tab:
            return
        self.active_tab = tab
        if self.current and self.current.get('kind', 'liuyao') != tab:
            self.current = None
            self.reload_history()
        self.render()

    def set_xlr_mode(self, mode):
        self.xlr_mode = int(mode)
        if self.current and self.current.get('kind') == 'xiaoliuren':
            self.current = None
            self.reload_history()
        self.render()

    def set_xlr_method(self, method):
        self.xlr_method = method
        if self.current and self.current.get('kind') == 'xiaoliuren':
            self.current = None
            self.reload_history()
        self.render()

    def _style_seg(self, buttons, active_key):
        for key, btn in buttons.items():
            if key == active_key:
                btn.configure(bg=COLORS['panel'], fg=COLORS['vermilion'], font=(self.font_ui, 10, 'bold'))
            else:
                btn.configure(bg=COLORS['bg'], fg=COLORS['muted'], font=(self.font_ui, 10, 'normal'))

    def reload_history(self):
        for child in self.history_inner.winfo_children():
            child.destroy()
        self.records_cache = self.store.records()
        self.count_label.configure(text=f'{len(self.records_cache)} 条')
        selected_id = self.current['id'] if self.current else None
        for record in self.records_cache:
            is_selected = record['id'] == selected_id
            bg = COLORS['selected'] if is_selected else COLORS['bg']
            row_wrap = tk.Frame(self.history_inner, bg=bg)
            row_wrap.pack(fill='x')
            bar = tk.Frame(row_wrap, bg=COLORS['vermilion'] if is_selected else bg, width=3)
            bar.pack(side='left', fill='y')
            card = tk.Frame(row_wrap, bg=bg, padx=10, pady=8, cursor='hand2')
            card.pack(side='left', fill='both', expand=True)
            tk.Frame(self.history_inner, bg=COLORS['border'], height=1).pack(fill='x')

            title_text = record['question'] or '未填写问题'
            if len(title_text) > 16:
                title_text = title_text[:15] + '…'
            title_lbl = tk.Label(card, text=title_text, bg=bg, fg=COLORS['text'],
                                 font=(self.font_ui, 10), anchor='w')
            title_lbl.pack(fill='x')

            meta = tk.Frame(card, bg=bg)
            meta.pack(fill='x', pady=(4, 0))
            time_lbl = tk.Label(meta, text=record['started'][:16].replace('T', ' '),
                                bg=bg, fg=COLORS['muted'], font=(self.font_mono, 8))
            time_lbl.pack(side='left')
            if record.get('kind') == 'xiaoliuren':
                mode_tag = '九宫' if record['mode'] == 9 else '六宫'
                state_text = f"{mode_tag}·{record['steps'][2]}"
            elif record.get('kind') == 'chenggu':
                state_text = f"称骨·{record['total_text']}"
            elif record.get('kind') == 'daliuren':
                state_text = f"六壬·{record['keti']}"
            else:
                state_text = f"六爻·{len(record['casts'])}/6"
            state_lbl = tk.Label(meta, text=state_text, bg=bg, fg=COLORS['muted'],
                                 font=(self.font_ui, 8))
            state_lbl.pack(side='right')

            for w in (card, title_lbl, meta, time_lbl, state_lbl):
                w.bind('<Button-1>', lambda _e, r=record: self.select_record(r))

    def select_record(self, record):
        self.current = record
        kind = record.get('kind', 'liuyao')
        self.active_tab = kind
        if kind == 'xiaoliuren':
            self.xlr_mode = int(record['mode'])
            self.xlr_method = record['method']
        elif kind == 'chenggu':
            self.cg_calendar = record['calendar']
            self.cg_gender = record.get('gender', '通用')
        self.reload_history()
        self.render()
        if kind == 'xiaoliuren':
            self.status.configure(text='已载入小六壬记录 · 可复制给 AI')
        elif kind == 'chenggu':
            self.status.configure(text='已载入称骨记录 · 可复制给 AI')
        elif kind == 'daliuren':
            self.status.configure(text='已载入大六壬记录 · 可复制给 AI')
        else:
            self.status.configure(text='已载入记录 · ' + ('可复制给 AI' if len(record['casts']) == 6 else '可继续抛币'))

    def new(self):
        self.current = None
        self.reload_history()
        if self.active_tab == 'xiaoliuren':
            self.xlr_question.configure(state='normal')
            self.xlr_question_var.set('')
            for e, v in zip(self.xlr_num_entries, self.xlr_num_vars):
                e.configure(state='normal')
                v.set('')
            self.render()
            self.xlr_question.focus_set()
            self.status.configure(text='新起一课 · 之前的记录已保留在左侧')
        elif self.active_tab == 'chenggu':
            self.cg_question.configure(state='normal')
            self.cg_question_var.set('')
            for e, v in ((self.cg_year, self.cg_year_var), (self.cg_month, self.cg_month_var), (self.cg_day, self.cg_day_var)):
                e.configure(state='normal')
                v.set('')
            self.render()
            self.cg_year.focus_set()
            self.status.configure(text='新的称骨测算 · 之前的记录已保留在左侧')
        elif self.active_tab == 'daliuren':
            self.dlr_question.configure(state='normal')
            self.dlr_question_var.set('')
            self.render()
            self.dlr_question.focus_set()
            self.status.configure(text='新起大六壬课 · 之前的记录已保留在左侧')
        else:
            self.question.configure(state='normal')
            self.question_var.set('')
            self.render()
            self.question.focus_set()
            self.status.configure(text='新起一卦 · 之前的记录已保留在左侧')

    def render(self):
        self._style_seg(self.tab_buttons, self.active_tab)
        self.liuyao_page.pack_forget()
        self.xlr_page.pack_forget()
        self.cg_page.pack_forget()
        self.dlr_page.pack_forget()
        if self.active_tab == 'xiaoliuren':
            self.xlr_page.pack(fill='both', expand=True)
            self.subtitle.configure(text='三步顺推落宫，保留原始记录')
            self.new_button.configure(text='＋ 新起一课')
            self._render_xiaoliuren()
        elif self.active_tab == 'chenggu':
            self.cg_page.pack(fill='both', expand=True)
            self.subtitle.configure(text='四柱称骨计重，保留原始明细')
            self.new_button.configure(text='＋ 新的测算')
            self._render_chenggu()
        elif self.active_tab == 'daliuren':
            self.dlr_page.pack(fill='both', expand=True)
            self.subtitle.configure(text='中气换将，九宗门取三传')
            self.new_button.configure(text='＋ 新起一课')
            self._render_daliuren()
        else:
            self.liuyao_page.pack(fill='both', expand=True)
            self.subtitle.configure(text='三枚硬币，六次成卦，保留原始记录')
            self.new_button.configure(text='＋ 新起一卦')
            self._render_liuyao()

        has_current = self.current is not None
        has_any = len(self.records_cache) > 0
        self.delete_button.configure(
            state='normal' if has_current else 'disabled',
            bg=COLORS['panel'] if has_current else COLORS['disabled_bg'],
        )
        self.clear_button.configure(
            state='normal' if has_any else 'disabled',
            bg=COLORS['panel'] if has_any else COLORS['disabled_bg'],
        )

    def _render_liuyao(self):
        rec = self.current if (self.current and self.current.get('kind', 'liuyao') == 'liuyao') else None
        casts = rec['casts'] if rec else []
        n = len(casts)
        self.question.configure(state='normal')
        if rec:
            self.question_var.set(rec['question'])
        if n > 0:
            self.question.configure(state='readonly')

        self.timestamp.configure(
            text=rec['started'].replace('T', ' ') if rec else '首次抛币时记录本地时间与时区'
        )
        if casts:
            latest = casts[-1]
            total = sum(latest)
            self.coin_tray.set_coins(latest)
            self.coins_summary.configure(text=f'第 {n} 次 · 合计 {total}\n{NAMES[total]}')
        else:
            self.coin_tray.set_coins(None)
            self.coins_summary.configure(text='准备抛币')

        self.progress.configure(text='六爻已成' if n == 6 else '由下往上逐爻记录')
        self.progress_count.configure(text=f'{n} / 6')

        for i, widgets in self.rows.items():
            v = sum(casts[i]) if i < n else None
            moving = v in (6, 9)
            changed = {6: 7, 9: 8}.get(v, v) if v is not None else None
            widgets[1].set_state(v, moving=moving)
            widgets[2].set_state(changed, moving=moving)
            result_lbl = widgets[3]
            if v is not None:
                result_lbl.configure(
                    text=f'{v} · {NAMES[v]}',
                    fg=COLORS['vermilion'] if moving else COLORS['secondary'],
                    font=(self.font_ui, 10, 'bold' if moving else 'normal'),
                )
            else:
                result_lbl.configure(text='等待', fg=COLORS['muted'], font=(self.font_ui, 10))

        if n < 6:
            self.cast_button.configure(state='normal', bg=COLORS['primary'],
                                       text=f'抛三枚硬币 · 第 {n + 1} 次')
        else:
            self.cast_button.configure(state='disabled', bg=COLORS['primary_disabled'],
                                       text='本卦已完成')
        self.copy_button.configure(
            state='normal' if n == 6 else 'disabled',
            bg=COLORS['panel'] if n == 6 else COLORS['disabled_bg'],
        )

    def _render_xiaoliuren(self):
        rec = self.current if (self.current and self.current.get('kind') == 'xiaoliuren') else None
        mode = int(rec['mode']) if rec else self.xlr_mode
        method = rec['method'] if rec else self.xlr_method
        self._style_seg(self.xlr_mode_buttons, mode)
        self._style_seg(self.xlr_method_buttons, method)

        for w in (self.xlr_time_hint, self.xlr_num_frame, self.xlr_rand_hint):
            w.pack_forget()
        if method == 'time':
            self.xlr_time_hint.pack(fill='x')
        elif method == 'numbers':
            self.xlr_num_frame.pack(fill='x')
        else:
            self.xlr_rand_hint.pack(fill='x')

        if rec:
            self.xlr_question.configure(state='normal')
            self.xlr_question_var.set(rec['question'])
            self.xlr_question.configure(state='readonly')
            self.xlr_timestamp.configure(text=rec['started'].replace('T', ' '))
            if method == 'time':
                nums = '、'.join(map(str, rec['numbers']))
                self.xlr_time_hint.configure(text=f"{rec.get('meta', '')} → 取数 {nums}")
            elif method == 'numbers':
                for e, v, val in zip(self.xlr_num_entries, self.xlr_num_vars, rec['numbers']):
                    e.configure(state='normal')
                    v.set(str(val))
                    e.configure(state='readonly')
            self.palace_board.set_state(mode, rec['steps'])
            for idx, (title, lbl) in enumerate(zip(('初传', '中传', '末传'), self.xlr_step_labels)):
                lbl.configure(
                    text=f"{title}（{rec['numbers'][idx]}）· {rec['steps'][idx]}",
                    fg=COLORS['vermilion'] if idx == 2 else COLORS['secondary'],
                    font=(self.font_ui, 10, 'bold' if idx == 2 else 'normal'),
                )
            self.xlr_cast_button.configure(state='disabled', bg=COLORS['primary_disabled'], text='本课已完成')
            self.xlr_copy_button.configure(state='normal', bg=COLORS['panel'])
        else:
            self.xlr_question.configure(state='normal')
            self.xlr_timestamp.configure(text='起课时记录本地时间与时区')
            if method == 'time':
                info = lunar_time_info(datetime.now().astimezone())
                nums = '、'.join(map(str, info['numbers']))
                self.xlr_time_hint.configure(text=f"当前：{info['label']} → 取数 {nums}")
            elif method == 'numbers':
                for e in self.xlr_num_entries:
                    e.configure(state='normal')
            self.palace_board.set_state(mode, None)
            for title, lbl in zip(('初传', '中传', '末传'), self.xlr_step_labels):
                lbl.configure(text=f'{title} · 等待', fg=COLORS['muted'], font=(self.font_ui, 10))
            self.xlr_cast_button.configure(state='normal', bg=COLORS['primary'], text='起一课')
            self.xlr_copy_button.configure(state='disabled', bg=COLORS['disabled_bg'])

        palaces = '、'.join(XLR_MODES[mode])
        prefix = '九宫' if mode == 9 else '六宫'
        self.xlr_rule_hint.configure(text=f'{prefix}：{palaces} · 三步顺推，朱砂标末传')

    def _render_chenggu(self):
        rec = self.current if (self.current and self.current.get('kind') == 'chenggu') else None
        cal = rec['calendar'] if rec else self.cg_calendar
        gender = rec.get('gender', '通用') if rec else self.cg_gender
        self._style_seg(self.cg_cal_buttons, cal)
        self._style_seg(self.cg_gen_buttons, gender)
        if rec:
            self.cg_question.configure(state='normal')
            self.cg_question_var.set(rec['question'])
            self.cg_question.configure(state='readonly')
            self.cg_timestamp.configure(text=rec['started'].replace('T', ' '))
            y = rec.get('input_year', rec['lunar_year'])
            m = rec.get('input_month', rec['lunar_month'])
            d = rec.get('input_day', rec['lunar_day'])
            for e, v, val in ((self.cg_year, self.cg_year_var, y),
                              (self.cg_month, self.cg_month_var, m),
                              (self.cg_day, self.cg_day_var, d)):
                e.configure(state='normal')
                v.set(str(val))
                e.configure(state='readonly')
            self.cg_shichen.configure(state='disabled')
            self.cg_shichen_var.set(self.cg_shichen_options[rec['shichen'] - 1])
            self.bone_board.set_record(rec)
            self.cg_source_label.configure(text=f"{rec['source_label']} · {gender}")
            verse = rec.get('verse') or get_verse(rec['total_qian'])
            self.cg_verse_label.configure(text=verse or '暂无对应评语', fg=COLORS['text'])
            self.cg_cast_button.configure(state='disabled', bg=COLORS['primary_disabled'], text='已保存测算')
            self.cg_copy_button.configure(state='normal', bg=COLORS['panel'])
        else:
            self.cg_question.configure(state='normal')
            self.cg_timestamp.configure(text='测算时记录本地时间与时区')
            for e in (self.cg_year, self.cg_month, self.cg_day):
                e.configure(state='normal')
            self.cg_shichen.configure(state='readonly')
            self.bone_board.set_record(None)
            self.cg_source_label.configure(text='输入出生年月日与时辰后点击「称骨测算」')
            self.cg_verse_label.configure(text='测算后显示传统称骨歌评语', fg=COLORS['muted'])
            self.cg_cast_button.configure(state='normal', bg=COLORS['primary'], text='称骨测算')
            self.cg_copy_button.configure(state='disabled', bg=COLORS['disabled_bg'])

    def _render_daliuren(self):
        rec = self.current if (self.current and self.current.get('kind') == 'daliuren') else None
        self._style_seg(self.dlr_mode_buttons, 'now' if rec else self.dlr_mode)
        self.dlr_now_hint.pack_forget()
        self.dlr_custom_frame.pack_forget()
        if rec or self.dlr_mode == 'now':
            self.dlr_now_hint.pack(side='right', fill='x', expand=True)
        else:
            self.dlr_custom_frame.pack(side='right')

        if rec:
            self.dlr_question.configure(state='normal')
            self.dlr_question_var.set(rec['question'])
            self.dlr_question.configure(state='readonly')
            self.dlr_timestamp.configure(text=rec['started'].replace('T', ' '))
            self.dlr_now_hint.configure(
                text=f"{rec['yue_jiang']}将（{rec['yue_jiang_name']}）加{rec['zhan_shi']}时 · {rec['keti']}"
            )
            self.liuren_board.set_record(rec)
            self.dlr_cast_button.configure(state='disabled', bg=COLORS['primary_disabled'], text='本课已完成')
            self.dlr_copy_button.configure(state='normal', bg=COLORS['panel'])
        else:
            self.dlr_question.configure(state='normal')
            self.dlr_timestamp.configure(text='起课时记录本地时间与时区')
            if self.dlr_mode == 'now':
                info = four_pillars_and_general(datetime.now().astimezone())
                yj = DLR_BRANCHES[info['yue_jiang']]
                zs = DLR_BRANCHES[info['hour'][1]]
                ds = DLR_STEMS[info['day'][0]] + DLR_BRANCHES[info['day'][1]]
                self.dlr_now_hint.configure(text=f"当前：{ds}日 · {yj}将（{YUEJIANG_NAMES[info['yue_jiang']]}）加{zs}时")
            self.liuren_board.set_record(None)
            self.dlr_cast_button.configure(state='normal', bg=COLORS['primary'], text='起大六壬课')
            self.dlr_copy_button.configure(state='disabled', bg=COLORS['disabled_bg'])

    def confirm(self, title, detail):
        return messagebox.askokcancel(title, detail, icon='warning',
                                      default=messagebox.CANCEL, parent=self.root)

    def delete_current(self):
        if not self.current:
            return
        title = self.current['question'] or '未填写问题'
        if not self.confirm('删除当前记录？', f'将永久删除「{title}」，此操作不可撤销。'):
            return
        try:
            self.store.delete(self.current['id'])
            self.current = None
            self.reload_history()
            if self.records_cache:
                self.select_record(self.records_cache[0])
                self.status.configure(text='已删除该条记录')
            else:
                self.question.configure(state='normal')
                self.question_var.set('')
                self.xlr_question.configure(state='normal')
                self.xlr_question_var.set('')
                self.render()
                self.status.configure(text='已删除该条记录 · 当前无历史记录')
        except (OSError, sqlite3.Error) as exc:
            self.status.configure(text=f'删除失败：{exc}')

    def clear_all(self):
        count = len(self.records_cache)
        if count == 0:
            return
        if not self.confirm('清空全部记录？', f'将永久删除全部 {count} 条记录，此操作不可撤销。'):
            return
        try:
            deleted = self.store.clear()
            self.current = None
            self.reload_history()
            self.question.configure(state='normal')
            self.question_var.set('')
            self.xlr_question.configure(state='normal')
            self.xlr_question_var.set('')
            self.render()
            self.status.configure(text=f'已清空 {deleted} 条历史记录')
        except (OSError, sqlite3.Error) as exc:
            self.status.configure(text=f'清空失败：{exc}')

    def cast(self):
        try:
            rec = self.current if (self.current and self.current.get('kind', 'liuyao') == 'liuyao') else None
            self.current = self.store.append(rec, self.question_var.get()[:500], toss())
            self.reload_history()
            self.render()
            self.status.configure(
                text='六爻已成 · 可复制给 AI' if len(self.current['casts']) == 6 else '已保存 · 可继续抛币'
            )
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.configure(text=f'保存失败，未确认本次结果：{exc}')

    def cast_xlr(self):
        try:
            numbers = None
            if self.xlr_method == 'numbers':
                raw = [v.get().strip() for v in self.xlr_num_vars]
                if any(not s or not s.isdigit() or int(s) < 1 for s in raw):
                    raise ValueError('请在三个输入框中填入正整数（≥ 1）')
                numbers = [int(s) for s in raw]
            self.current = self.store.add_xiaoliuren(
                self.xlr_question_var.get()[:500], self.xlr_mode, self.xlr_method, numbers=numbers
            )
            self.reload_history()
            self.render()
            self.status.configure(text=f"小六壬已起课（{' → '.join(self.current['steps'])}）· 可复制给 AI")
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.configure(text=f'起课失败：{exc}')

    def cast_cg(self):
        try:
            raw = [v.get().strip() for v in (self.cg_year_var, self.cg_month_var, self.cg_day_var)]
            if any(not s or not s.isdigit() for s in raw):
                raise ValueError('请完整输入出生年、月、日数字')
            year, month, day = (int(s) for s in raw)
            sc = self.cg_shichen_options.index(self.cg_shichen_var.get()) + 1
            self.current = self.store.add_chenggu(
                self.cg_question_var.get()[:500], self.cg_calendar, year, month, day, sc, gender=self.cg_gender
            )
            self.reload_history()
            self.render()
            self.status.configure(text=f"称骨测算已保存（{self.current['total_text']}）· 可复制给 AI")
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.configure(text=f'测算失败：{exc}')

    def cast_dlr(self):
        try:
            target = None
            if self.dlr_mode == 'custom':
                raw = [v.get().strip() for v in (self.dlr_year_var, self.dlr_month_var, self.dlr_day_var, self.dlr_hour_var)]
                if any(not s or not s.isdigit() for s in raw):
                    raise ValueError('请完整输入年、月、日、时（0–23）')
                y, m, d, h = (int(s) for s in raw)
                tz = datetime.now().astimezone().tzinfo
                target = datetime(y, m, d, h, 0, tzinfo=tz)
            self.current = self.store.add_daliuren(self.dlr_question_var.get()[:500], dt=target)
            self.reload_history()
            self.render()
            self.status.configure(text=f"大六壬已起课（{self.current['keti']}）· 可复制给 AI")
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.configure(text=f'起课失败：{exc}')

    def copy(self):
        if not self.current:
            return
        if self.current.get('kind') == 'xiaoliuren':
            self.root.clipboard_clear()
            self.root.clipboard_append(export_text(self.current))
            self.root.update()
            self.status.configure(text='已复制小六壬问题、宫制、三数与三传落宫结果')
        elif self.current.get('kind') == 'chenggu':
            self.root.clipboard_clear()
            self.root.clipboard_append(export_text(self.current))
            self.root.update()
            self.status.configure(text='已复制称骨四项骨重明细与总骨重')
        elif self.current.get('kind') == 'daliuren':
            self.root.clipboard_clear()
            self.root.clipboard_append(export_text(self.current))
            self.root.update()
            self.status.configure(text='已复制大六壬四柱、天地盘、四课与三传')
        elif len(self.current['casts']) == 6:
            self.root.clipboard_clear()
            self.root.clipboard_append(export_text(self.current))
            self.root.update()
            self.status.configure(text='已复制问题、时间、规则、六次结果与本卦/变卦')


def run():
    enable_windows_dpi()
    root = tk.Tk()
    try:
        store = Store(default_db_path())
    except Exception as exc:
        root.withdraw()
        messagebox.showerror('指间 · 推步记启动失败', str(exc))
        root.destroy()
        return 1
    LiuyaoApp(root, store)

    def on_close():
        store.close()
        root.destroy()

    root.protocol('WM_DELETE_WINDOW', on_close)
    root.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(run())
