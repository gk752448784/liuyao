#!/usr/bin/env python3
"""六爻 · 抛币记：cross-platform Tkinter UI for Windows .exe packaging."""
import ctypes
import os
from pathlib import Path
import sqlite3
import sys
import tkinter as tk
from tkinter import messagebox
from core import Store, toss, export_text, NAMES, POSITIONS


COLORS = {
    'bg': '#f6f3ec',
    'panel': '#fdfbf7',
    'tray': '#f6f2ea',
    'well': '#efeae0',
    'selected': '#fdfbf7',
    'hover': '#e8e2d6',
    'border': '#e3ddd2',
    'border_strong': '#cfc7b9',
    'text': '#1f1b16',
    'secondary': '#5c5347',
    'muted': '#7a7064',
    'primary': '#22382f',
    'primary_hover': '#2d4a3e',
    'primary_disabled': '#b8b1a5',
    'danger': '#9e3a2e',
    'danger_bg': '#f9ecea',
    'danger_border': '#debcb7',
    'vermilion': '#a63d2f',
    'disabled_bg': '#f2eee6',
    'disabled_fg': '#a69e92',
}


def ui_font():
    return 'Microsoft YaHei UI' if sys.platform == 'win32' else 'Noto Sans CJK SC'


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

            # Subtle shadow
            self.create_oval(cx - radius, cy - radius + 2, cx + radius, cy + radius + 2,
                             fill='#dfd8cc', outline='')
            if coin == 2:
                fill = '#c49d5d'
                inner = '#d4b277'
                rim = '#7a592b'
                caption = '字 · 2'
            else:
                fill = '#a39074'
                inner = '#b5a389'
                rim = '#60503c'
                caption = '背 · 3'

            self.create_oval(cx - radius, cy - radius, cx + radius, cy + radius,
                             fill=fill, outline=rim, width=1.5)
            self.create_oval(cx - radius + 3, cy - radius + 3, cx + radius - 3, cy + radius - 3,
                             fill=inner, outline='#e7d9bf', width=1)
            if coin == 2:
                self.create_text(cx, cy - 13, text='通', fill='#553a19',
                                 font=(self.font_family, 7))
                self.create_text(cx, cy + 13, text='宝', fill='#553a19',
                                 font=(self.font_family, 7))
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
        y0 = cy - bar_h / 2
        y1 = cy + bar_h / 2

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


class LiuyaoApp:
    def __init__(self, root, store):
        self.root = root
        self.store = store
        self.current = None
        self.records_cache = []
        self.font_ui = ui_font()
        self.font_mono = mono_font()

        self.root.title('六爻 · 抛币记')
        self.root.geometry('960x720')
        self.root.minsize(864, 664)
        self.root.configure(bg=COLORS['bg'])

        outer = tk.Frame(self.root, bg=COLORS['bg'], padx=24, pady=24)
        outer.pack(fill='both', expand=True)

        # Header
        header = tk.Frame(outer, bg=COLORS['bg'])
        header.pack(fill='x', pady=(0, 16))
        tk.Label(header, text='六爻 · 抛币记', bg=COLORS['bg'], fg=COLORS['text'],
                 font=(self.font_ui, 18, 'bold')).pack(side='left')
        tk.Label(header, text='三枚硬币，六次成卦，保留原始记录', bg=COLORS['bg'],
                 fg=COLORS['secondary'], font=(self.font_ui, 10)).pack(side='left', padx=(16, 0), pady=(6, 0))

        # Body: left sidebar + right workspace
        body = tk.Frame(outer, bg=COLORS['bg'])
        body.pack(fill='both', expand=True)

        sidebar = tk.Frame(body, bg=COLORS['bg'], width=256)
        sidebar.pack(side='left', fill='y', padx=(0, 24))
        sidebar.pack_propagate(False)

        side_head = tk.Frame(sidebar, bg=COLORS['bg'])
        side_head.pack(fill='x', pady=(0, 12))
        tk.Label(side_head, text='起卦记录', bg=COLORS['bg'], fg=COLORS['text'],
                 font=(self.font_ui, 11, 'bold')).pack(side='left')
        self.count_label = tk.Label(side_head, text='0 条', bg=COLORS['bg'],
                                    fg=COLORS['muted'], font=(self.font_mono, 9))
        self.count_label.pack(side='right')

        self.new_button = tk.Button(
            sidebar, text='＋ 新起一卦', command=self.new,
            bg=COLORS['panel'], fg=COLORS['text'], activebackground=COLORS['hover'],
            activeforeground=COLORS['text'], relief='solid', bd=1,
            highlightthickness=0, cursor='hand2', pady=6,
            font=(self.font_ui, 10),
        )
        self.new_button.configure(highlightbackground=COLORS['border_strong'])
        self.new_button.pack(fill='x', pady=(0, 12))

        # Scrollable history well
        well = tk.Frame(sidebar, bg=COLORS['well'], highlightbackground=COLORS['border'],
                        highlightthickness=1, padx=4, pady=4)
        well.pack(fill='both', expand=True, pady=(0, 12))

        self.history_canvas = tk.Canvas(well, bg=COLORS['well'], highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(well, orient='vertical', command=self.history_canvas.yview)
        self.history_inner = tk.Frame(self.history_canvas, bg=COLORS['well'])
        self.history_window = self.history_canvas.create_window((0, 0), window=self.history_inner, anchor='nw')
        self.history_canvas.configure(yscrollcommand=scrollbar.set)
        self.history_canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        self.history_inner.bind('<Configure>', lambda _e: self.history_canvas.configure(
            scrollregion=self.history_canvas.bbox('all')))
        self.history_canvas.bind('<Configure>', lambda e: self.history_canvas.itemconfigure(
            self.history_window, width=e.width))

        # Sidebar bottom danger actions
        side_actions = tk.Frame(sidebar, bg=COLORS['bg'])
        side_actions.pack(fill='x')
        self.delete_button = tk.Button(
            side_actions, text='删除当前', command=self.delete_current,
            bg=COLORS['panel'], fg=COLORS['danger'], activebackground=COLORS['danger_bg'],
            activeforeground=COLORS['danger'], disabledforeground=COLORS['disabled_fg'],
            relief='solid', bd=1, highlightthickness=0, cursor='hand2', pady=5,
            font=(self.font_ui, 9),
        )
        self.clear_button = tk.Button(
            side_actions, text='清空全部', command=self.clear_all,
            bg=COLORS['panel'], fg=COLORS['danger'], activebackground=COLORS['danger_bg'],
            activeforeground=COLORS['danger'], disabledforeground=COLORS['disabled_fg'],
            relief='solid', bd=1, highlightthickness=0, cursor='hand2', pady=5,
            font=(self.font_ui, 9),
        )
        self.delete_button.pack(side='left', fill='x', expand=True, padx=(0, 4))
        self.clear_button.pack(side='left', fill='x', expand=True, padx=(4, 0))

        # Main workspace card
        panel = tk.Frame(body, bg=COLORS['panel'], highlightbackground=COLORS['border'],
                         highlightthickness=1, padx=24, pady=24)
        panel.pack(side='left', fill='both', expand=True)

        # Question header & entry
        q_head = tk.Frame(panel, bg=COLORS['panel'])
        q_head.pack(fill='x', pady=(0, 8))
        tk.Label(q_head, text='所问事项', bg=COLORS['panel'], fg=COLORS['text'],
                 font=(self.font_ui, 11, 'bold')).pack(side='left')
        self.timestamp = tk.Label(q_head, text='首次抛币时记录本地时间与时区',
                                  bg=COLORS['panel'], fg=COLORS['muted'],
                                  font=(self.font_mono, 9))
        self.timestamp.pack(side='right')

        self.question_var = tk.StringVar()
        self.question = tk.Entry(
            panel, textvariable=self.question_var,
            bg=COLORS['panel'], fg=COLORS['text'], insertbackground=COLORS['text'],
            readonlybackground=COLORS['tray'], relief='solid', bd=1,
            highlightthickness=1, highlightbackground=COLORS['border_strong'],
            highlightcolor=COLORS['primary'], font=(self.font_ui, 10),
        )
        self.question.pack(fill='x', ipady=6, pady=(0, 16))

        # Moment 1: Bronze coin tray
        tray = tk.Frame(panel, bg=COLORS['tray'], highlightbackground=COLORS['border'],
                        highlightthickness=1, padx=16, pady=10)
        tray.pack(fill='x', pady=(0, 16))
        self.coin_tray = CoinTray(tray)
        self.coin_tray.pack(side='left')
        self.coins_summary = tk.Label(tray, text='准备抛币', bg=COLORS['tray'],
                                      fg=COLORS['secondary'], justify='right',
                                      font=(self.font_ui, 10))
        self.coins_summary.pack(side='right', padx=(12, 4))

        # Moment 2: Hexagram ledger
        ledger_head = tk.Frame(panel, bg=COLORS['panel'])
        ledger_head.pack(fill='x', pady=(0, 8))
        self.progress = tk.Label(ledger_head, text='由下往上逐爻记录',
                                 bg=COLORS['panel'], fg=COLORS['text'],
                                 font=(self.font_ui, 11, 'bold'))
        self.progress.pack(side='left')
        self.progress_count = tk.Label(ledger_head, text='0 / 6', bg=COLORS['panel'],
                                       fg=COLORS['muted'], font=(self.font_mono, 9))
        self.progress_count.pack(side='right')

        grid = tk.Frame(panel, bg=COLORS['panel'])
        grid.pack(fill='both', expand=True, pady=(0, 12))
        headers = [('爻位', 0), ('本卦', 1), ('变卦', 2), ('结果', 3)]
        for text, col in headers:
            tk.Label(grid, text=text, bg=COLORS['panel'], fg=COLORS['muted'],
                     font=(self.font_ui, 9), anchor='w').grid(
                row=0, column=col, sticky='w', padx=(0, 20), pady=(0, 6))

        self.rows = {}
        for row_idx, i in enumerate(reversed(range(6)), 1):
            pos = tk.Label(grid, text=POSITIONS[i], bg=COLORS['panel'],
                           fg=COLORS['secondary'], font=(self.font_ui, 10), anchor='w')
            base_bar = YaoBar(grid, is_changed=False)
            changed_bar = YaoBar(grid, is_changed=True)
            result = tk.Label(grid, text='等待', bg=COLORS['panel'],
                              fg=COLORS['muted'], font=(self.font_ui, 10), anchor='w')
            pos.grid(row=row_idx, column=0, sticky='w', padx=(0, 20), pady=4)
            base_bar.grid(row=row_idx, column=1, sticky='w', padx=(0, 20), pady=4)
            changed_bar.grid(row=row_idx, column=2, sticky='w', padx=(0, 20), pady=4)
            result.grid(row=row_idx, column=3, sticky='w', pady=4)
            self.rows[i] = (pos, base_bar, changed_bar, result)

        # Divider
        tk.Frame(panel, bg=COLORS['border'], height=1).pack(fill='x', pady=(4, 16))

        # Actions
        actions = tk.Frame(panel, bg=COLORS['panel'])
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

        tk.Label(panel, text='字面 = 2，背面 = 3 · 6 老阴、9 老阳为动爻 · 初爻在下，上爻在上',
                 bg=COLORS['panel'], fg=COLORS['muted'], font=(self.font_ui, 9),
                 anchor='w').pack(fill='x')

        # Status line
        self.status = tk.Label(outer, text='每次抛币自动保存，关闭后可继续',
                               bg=COLORS['bg'], fg=COLORS['muted'],
                               font=(self.font_ui, 9), anchor='w')
        self.status.pack(fill='x', pady=(12, 0))

        self.reload_history()
        if self.records_cache:
            self.current = self.records_cache[0]
            self.reload_history()
        self.render()

    def reload_history(self):
        for child in self.history_inner.winfo_children():
            child.destroy()
        self.records_cache = self.store.records()
        self.count_label.configure(text=f'{len(self.records_cache)} 条')
        selected_id = self.current['id'] if self.current else None
        for record in self.records_cache:
            is_selected = record['id'] == selected_id
            bg = COLORS['selected'] if is_selected else COLORS['well']
            border = COLORS['border_strong'] if is_selected else COLORS['well']
            card = tk.Frame(self.history_inner, bg=bg, highlightbackground=border,
                            highlightthickness=1, padx=10, pady=8, cursor='hand2')
            card.pack(fill='x', pady=2)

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
            count = len(record['casts'])
            state_lbl = tk.Label(meta, text=f'{count}/6', bg=bg, fg=COLORS['muted'],
                                 font=(self.font_mono, 8))
            state_lbl.pack(side='right')

            def bind_select(widget, rec=record):
                widget.bind('<Button-1>', lambda _e, r=rec: self.select_record(r))

            for w in (card, title_lbl, meta, time_lbl, state_lbl):
                bind_select(w)

    def select_record(self, record):
        self.current = record
        self.reload_history()
        self.render()
        self.status.configure(text='已载入记录 · ' + ('可复制给 AI' if len(record['casts']) == 6 else '可继续抛币'))

    def new(self):
        self.current = None
        self.question.configure(state='normal')
        self.question_var.set('')
        self.reload_history()
        self.render()
        self.question.focus_set()
        self.status.configure(text='新起一卦 · 之前的记录已保留在左侧')

    def render(self):
        casts = self.current['casts'] if self.current else []
        n = len(casts)
        self.question.configure(state='normal')
        if self.current:
            self.question_var.set(self.current['question'])
        if n > 0:
            self.question.configure(state='readonly')

        self.timestamp.configure(
            text=self.current['started'].replace('T', ' ') if self.current else '首次抛币时记录本地时间与时区'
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

    def confirm(self, title, detail):
        return messagebox.askokcancel(title, detail, icon='warning',
                                      default=messagebox.CANCEL, parent=self.root)

    def delete_current(self):
        if not self.current:
            return
        title = self.current['question'] or '未填写问题'
        if not self.confirm('删除当前起卦记录？', f'将永久删除「{title}」，此操作不可撤销。'):
            return
        try:
            self.store.delete(self.current['id'])
            self.current = None
            self.reload_history()
            if self.records_cache:
                self.current = self.records_cache[0]
                self.reload_history()
                self.render()
                self.status.configure(text='已删除该条记录')
            else:
                self.question.configure(state='normal')
                self.question_var.set('')
                self.render()
                self.status.configure(text='已删除该条记录 · 当前无历史记录')
        except (OSError, sqlite3.Error) as exc:
            self.status.configure(text=f'删除失败：{exc}')

    def clear_all(self):
        count = len(self.records_cache)
        if count == 0:
            return
        if not self.confirm('清空全部起卦记录？', f'将永久删除全部 {count} 条记录，此操作不可撤销。'):
            return
        try:
            deleted = self.store.clear()
            self.current = None
            self.reload_history()
            self.question.configure(state='normal')
            self.question_var.set('')
            self.render()
            self.status.configure(text=f'已清空 {deleted} 条历史记录')
        except (OSError, sqlite3.Error) as exc:
            self.status.configure(text=f'清空失败：{exc}')

    def cast(self):
        try:
            question_text = self.question_var.get()[:500]
            self.current = self.store.append(self.current, question_text, toss())
            self.reload_history()
            self.render()
            self.status.configure(
                text='六爻已成 · 可复制给 AI' if len(self.current['casts']) == 6 else '已保存 · 可继续抛币'
            )
        except (OSError, ValueError, sqlite3.Error) as exc:
            self.status.configure(text=f'保存失败，未确认本次结果：{exc}')

    def copy(self):
        if self.current and len(self.current['casts']) == 6:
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
        messagebox.showerror('六爻 · 抛币记启动失败', str(exc))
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
