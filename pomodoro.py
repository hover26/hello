#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🍅 桌面番茄钟 - Desktop Pomodoro Timer
A beautiful, feature-rich Pomodoro timer for Windows.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import math
import winsound
import ctypes
from datetime import datetime

# ─── Constants ───────────────────────────────────────────────────────────────

APP_NAME = "🍅 番茄钟"
VERSION = "1.0.0"

COLORS = {
    'bg': '#f5f5f0',
    'card': '#ffffff',
    'fg': '#2c3e50',
    'fg_secondary': '#7f8c8d',
    'work': '#e74c3c',
    'work_light': '#fadbd8',
    'work_dark': '#c0392b',
    'break': '#27ae60',
    'break_light': '#d5f5e3',
    'break_dark': '#1e8449',
    'long_break': '#2980b9',
    'long_break_light': '#d4e6f1',
    'long_break_dark': '#1a5276',
    'accent': '#f39c12',
    'border': '#e0e0e0',
    'shadow': '#00000015',
    'success': '#27ae60',
}

FONTS = {
    'title': ('Microsoft YaHei', 18, 'bold'),
    'mode': ('Microsoft YaHei', 13),
    'timer': ('Microsoft YaHei', 48, 'bold'),
    'status': ('Microsoft YaHei', 11),
    'button': ('Microsoft YaHei', 11, 'bold'),
    'counter': ('Microsoft YaHei', 12),
    'settings_label': ('Microsoft YaHei', 10),
    'settings_value': ('Microsoft YaHei', 12, 'bold'),
    'tomato': ('Segoe UI Emoji', 14),
}

FONT_FALLBACK = ['Microsoft YaHei', 'SimHei', 'PingFang SC', 'Noto Sans CJK SC', 'Arial', 'TkDefaultFont']

# Timer defaults (minutes)
DEFAULTS = {
    'work_time': 25,
    'short_break': 5,
    'long_break': 15,
    'long_break_interval': 4,
    'sound_enabled': True,
    'auto_start_breaks': False,
    'auto_start_work': False,
    'minimize_to_tray': False,
    'always_on_top': False,
}

# ─── PomodoroTimer App ───────────────────────────────────────────────────────

class PomodoroTimer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.geometry("420x620")
        self.root.minsize(400, 580)
        self.root.configure(bg=COLORS['bg'])
        self.root.resizable(False, False)

        # Try to set taskbar icon
        try:
            self.root.iconbitmap(default='')
        except:
            pass

        # Center on screen
        self.center_window()

        # ─── State ────────────────────────────────────────────────────────
        self.mode = 'work'           # work | short_break | long_break
        self.state = 'idle'          # idle | running | paused
        self.time_remaining = DEFAULTS['work_time'] * 60
        self.completed_pomodoros = 0
        self.since_long_break = 0    # pomodoros since last long break
        self.settings = DEFAULTS.copy()

        # ─── Load Settings ────────────────────────────────────────────────
        self.load_settings()

        # ─── Sounds ───────────────────────────────────────────────────────
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except:
            pass

        # ─── Build UI ─────────────────────────────────────────────────────
        self.setup_styles()
        self.setup_ui()
        self.update_display()
        self.update_ui_state()

        # ─── Keyboard shortcuts ───────────────────────────────────────────
        self.root.bind('<space>', lambda e: self.toggle_start_pause())
        self.root.bind('<Escape>', lambda e: self.reset_timer())
        self.root.bind('<Control-s>', lambda e: self.toggle_settings())

        # ─── Cleanup ──────────────────────────────────────────────────────
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    # ─── Window Management ─────────────────────────────────────────────────

    def center_window(self):
        self.root.update_idletasks()
        w, h = 420, 620
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def flash_taskbar(self):
        """Flash the taskbar button to get user's attention."""
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            ctypes.windll.user32.FlashWindow(hwnd, True)
        except:
            pass

    # ─── UI Setup ──────────────────────────────────────────────────────────

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('vista' if 'vista' in style.theme_names() else 'default')

        # Custom button styles
        style.configure('Work.TButton', background=COLORS['work'], foreground='white',
                       font=FONTS['button'], borderwidth=0, focuscolor='none')
        style.configure('Work_sel.TButton', background=COLORS['work_dark'], foreground='white')

    def setup_ui(self):
        # ── Main container with padding ──
        main = tk.Frame(self.root, bg=COLORS['bg'])
        main.pack(fill='both', expand=True, padx=30, pady=25)

        # ── Title ──
        title_frame = tk.Frame(main, bg=COLORS['bg'])
        title_frame.pack(fill='x', pady=(0, 5))

        tk.Label(title_frame, text="🍅", font=('Segoe UI Emoji', 24),
                bg=COLORS['bg']).pack(side='left', padx=(0, 8))
        tk.Label(title_frame, text="番茄钟", font=FONTS['title'],
                bg=COLORS['bg'], fg=COLORS['fg']).pack(side='left')

        # Settings button
        self.settings_btn = tk.Label(title_frame, text="⚙", font=('Segoe UI Emoji', 18),
                                    bg=COLORS['bg'], fg=COLORS['fg_secondary'],
                                    cursor='hand2')
        self.settings_btn.pack(side='right')
        self.settings_btn.bind('<Button-1>', lambda e: self.toggle_settings())

        # Always-on-top toggle
        self.pin_btn = tk.Label(title_frame, text="📌", font=('Segoe UI Emoji', 14),
                               bg=COLORS['bg'], fg=COLORS['fg_secondary'],
                               cursor='hand2')
        self.pin_btn.pack(side='right', padx=(0, 8))
        self.pin_btn.bind('<Button-1>', lambda e: self.toggle_pin())

        # ── Mode Selector ──
        mode_frame = tk.Frame(main, bg=COLORS['bg'])
        mode_frame.pack(fill='x', pady=(15, 5))

        self.mode_btns = {}
        modes = [
            ('work', '🎯 工作时间', COLORS['work']),
            ('short_break', '☕ 短休息', COLORS['break']),
            ('long_break', '🌿 长休息', COLORS['long_break']),
        ]

        for key, text, color in modes:
            btn = tk.Label(mode_frame, text=text, font=FONTS['mode'],
                          bg=COLORS['card'], fg=COLORS['fg_secondary'],
                          padx=12, pady=6, cursor='hand2')
            btn.pack(side='left', padx=3, fill='x', expand=True)
            btn.bind('<Button-1>', lambda e, k=key: self.switch_mode(k))
            btn.bind('<Enter>', lambda e, b=btn, c=color: b.configure(
                bg=COLORS['work_light'] if 'work' in str(b.cget('bg')) else COLORS['bg']
            ) if False else None)
            self.mode_btns[key] = btn

        # ── Circular Timer Canvas ──
        canvas_container = tk.Frame(main, bg=COLORS['bg'])
        canvas_container.pack(pady=(15, 5))

        self.c_size = 260
        self.canvas = tk.Canvas(canvas_container, width=self.c_size, height=self.c_size,
                               bg=COLORS['bg'], highlightthickness=0)
        self.canvas.pack()

        cx = cy = self.c_size // 2
        r = 100

        # Track circle
        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                               outline=COLORS['border'], width=10, tags='track')

        # Progress arc (starts from 12 o'clock = 90 degrees)
        self.progress_arc = self.canvas.create_arc(
            cx - r, cy - r, cx + r, cy + r,
            start=90, extent=0,
            outline=COLORS['work'], width=10, style='arc', tags='progress'
        )

        # Timer text
        self.canvas.create_text(cx, cy - 8, text="25:00", font=FONTS['timer'],
                               fill=COLORS['fg'], tags='timer_text')

        # Status text
        self.status_id = self.canvas.create_text(cx, cy + 38, text="准备就绪",
                                                font=FONTS['status'],
                                                fill=COLORS['fg_secondary'],
                                                tags='status_text')

        # Mode indicator dot
        self.dot_id = self.canvas.create_oval(cx - 4, cy + 52, cx + 4, cy + 60,
                                             fill=COLORS['work'], outline='', tags='dot')

        # ── Session Counter ──
        counter_frame = tk.Frame(main, bg=COLORS['bg'])
        counter_frame.pack(pady=(5, 10))

        self.counter_label = tk.Label(counter_frame, text="今日已完成 0 个番茄",
                                     font=FONTS['counter'], bg=COLORS['bg'],
                                     fg=COLORS['fg_secondary'])
        self.counter_label.pack()

        self.tomato_row = tk.Frame(counter_frame, bg=COLORS['bg'])
        self.tomato_row.pack(pady=(3, 0))

        # ── Control Buttons ──
        btn_frame = tk.Frame(main, bg=COLORS['bg'])
        btn_frame.pack(pady=(10, 5))

        # Start/Pause button (main)
        self.main_btn = tk.Button(btn_frame, text="▶  开始", font=FONTS['button'],
                                 width=14, height=1, bd=0,
                                 bg=COLORS['work'], fg='white',
                                 activebackground=COLORS['work_dark'],
                                 activeforeground='white',
                                 cursor='hand2',
                                 command=self.toggle_start_pause)
        self.main_btn.pack(side='left', padx=4)

        # Reset button
        self.reset_btn = tk.Button(btn_frame, text="↺  重置", font=FONTS['button'],
                                  width=8, height=1, bd=0,
                                  bg=COLORS['card'], fg=COLORS['fg_secondary'],
                                  activebackground=COLORS['border'],
                                  activeforeground=COLORS['fg'],
                                  cursor='hand2',
                                  command=self.reset_timer)
        self.reset_btn.pack(side='left', padx=4)

        # Skip button
        self.skip_btn = tk.Button(btn_frame, text="⏭  跳过", font=FONTS['button'],
                                 width=8, height=1, bd=0,
                                 bg=COLORS['card'], fg=COLORS['fg_secondary'],
                                 activebackground=COLORS['border'],
                                 activeforeground=COLORS['fg'],
                                 cursor='hand2',
                                 command=self.skip_phase)
        self.skip_btn.pack(side='left', padx=4)

        # ── Hover effects ──
        for btn in [self.main_btn, self.reset_btn, self.skip_btn]:
            btn.bind('<Enter>', self._on_btn_enter)
            btn.bind('<Leave>', self._on_btn_leave)

        # ── Settings Panel (hidden by default) ──
        self.settings_frame = tk.Frame(main, bg=COLORS['card'],
                                       highlightbackground=COLORS['border'],
                                       highlightthickness=1)
        # Will be populated when toggled

        # ── Keyboard hint ──
        hint_frame = tk.Frame(main, bg=COLORS['bg'])
        hint_frame.pack(side='bottom', pady=(0, 5))
        tk.Label(hint_frame, text="空格: 开始/暂停  ·  Esc: 重置",
                font=('Microsoft YaHei', 8), bg=COLORS['bg'],
                fg=COLORS['fg_secondary']).pack()

    def _on_btn_enter(self, e):
        if e.widget['bg'] not in (COLORS['card'], COLORS['bg'], COLORS['border']):
            # Darken colored buttons
            pass

    def _on_btn_leave(self, e):
        pass

    # ─── Timer Logic ────────────────────────────────────────────────────────

    def toggle_start_pause(self):
        if self.state == 'idle':
            self.start_timer()
        elif self.state == 'running':
            self.pause_timer()
        elif self.state == 'paused':
            self.resume_timer()

    def start_timer(self):
        self.state = 'running'
        self.update_ui_state()
        self.root.after(1000, self.tick)

    def pause_timer(self):
        self.state = 'paused'
        self.update_ui_state()

    def resume_timer(self):
        self.state = 'running'
        self.update_ui_state()
        self.root.after(1000, self.tick)

    def reset_timer(self):
        self.state = 'idle'
        self.time_remaining = self.get_mode_duration()
        self.update_display()
        self.update_ui_state()

    def skip_phase(self):
        """Skip the current phase immediately."""
        self.state = 'idle'
        self.time_remaining = 0
        self.complete_timer()

    def tick(self):
        if self.state == 'running':
            if self.time_remaining > 0:
                self.time_remaining -= 1
                self.update_display()
                self.root.after(1000, self.tick)
            else:
                self.complete_timer()

    def complete_timer(self):
        old_state = self.state
        self.state = 'idle'

        if self.mode == 'work':
            self.completed_pomodoros += 1
            self.since_long_break += 1
            self.update_session_display()
            self.play_notification()

            # Show completion dialog
            self.show_completion_dialog("🎉 工作时间结束！", "该休息一下了 ☕")
            self.flash_taskbar()

            # Auto-switch to break
            if self.since_long_break >= self.settings['long_break_interval']:
                self.since_long_break = 0
                self.switch_mode('long_break')
            else:
                self.switch_mode('short_break')

            if self.settings['auto_start_breaks']:
                self.start_timer()

        else:  # break finished
            self.play_notification()
            self.show_completion_dialog("⏰ 休息结束！", "该继续工作了 💪")
            self.flash_taskbar()
            self.switch_mode('work')

            if self.settings['auto_start_work']:
                self.start_timer()

        self.update_display()
        self.update_ui_state()

    def switch_mode(self, mode):
        if mode == self.mode:
            return

        # Reset current mode button style
        for key, btn in self.mode_btns.items():
            if key == mode:
                btn.configure(bg=self._get_mode_color(mode), fg='white')
            else:
                btn.configure(bg=COLORS['card'], fg=COLORS['fg_secondary'])

        self.mode = mode
        self.state = 'idle'
        self.time_remaining = self.get_mode_duration()
        self.update_display()
        self.update_ui_state()

    def get_mode_color(self, mode=None):
        m = mode or self.mode
        colors = {
            'work': COLORS['work'],
            'short_break': COLORS['break'],
            'long_break': COLORS['long_break'],
        }
        return colors.get(m, COLORS['work'])

    def get_mode_duration(self):
        key = {
            'work': 'work_time',
            'short_break': 'short_break',
            'long_break': 'long_break',
        }[self.mode]
        return self.settings[key] * 60

    def get_mode_label(self):
        labels = {
            'work': '🎯 工作中',
            'short_break': '☕ 短休息',
            'long_break': '🌿 长休息',
        }
        return labels.get(self.mode, '')

    def get_mode_verb(self):
        verbs = {
            'work': '专注',
            'short_break': '休息',
            'long_break': '长休息',
        }
        return verbs.get(self.mode, '')

    # ─── Display Updates ───────────────────────────────────────────────────

    def update_display(self):
        color = self.get_mode_color()
        mins = self.time_remaining // 60
        secs = self.time_remaining % 60
        total = self.get_mode_duration()
        progress = (total - self.time_remaining) / total if total > 0 else 0

        # Timer text
        self.canvas.itemconfig('timer_text', text=f"{mins:02d}:{secs:02d}")

        # Progress arc (clockwise from top)
        extent = -progress * 360
        self.canvas.itemconfig(self.progress_arc, extent=extent, outline=color)

        # Dot color
        self.canvas.itemconfig(self.dot_id, fill=color)

        # Status text
        if self.state == 'running':
            self.canvas.itemconfig('status_text',
                                  text=f"{self.get_mode_verb()}中…")
        elif self.state == 'paused':
            self.canvas.itemconfig('status_text', text="已暂停")
        else:
            self.canvas.itemconfig('status_text', text="准备就绪")

        # Window title
        if self.state == 'running':
            self.root.title(f"{mins:02d}:{secs:02d} - {self.get_mode_label()} - {APP_NAME}")
        else:
            self.root.title(APP_NAME)

        # Mode selector highlight
        for key, btn in self.mode_btns.items():
            if key == self.mode:
                btn.configure(bg=self._get_mode_color(key), fg='white')
            else:
                btn.configure(bg=COLORS['card'], fg=COLORS['fg_secondary'])

    def _get_mode_color(self, mode):
        return {
            'work': COLORS['work'],
            'short_break': COLORS['break'],
            'long_break': COLORS['long_break'],
        }[mode]

    def update_ui_state(self):
        if self.state == 'idle':
            self.main_btn.configure(text="▶  开始",
                                   bg=self.get_mode_color(),
                                   activebackground=self.get_mode_color())
            self.reset_btn.configure(state='disabled',
                                    fg=COLORS['border'], bg=COLORS['card'])
            self.skip_btn.configure(state='disabled',
                                   fg=COLORS['border'], bg=COLORS['card'])
        elif self.state == 'running':
            self.main_btn.configure(text="⏸  暂停",
                                   bg=COLORS['accent'],
                                   activebackground='#e67e22')
            self.reset_btn.configure(state='normal',
                                    fg=COLORS['fg_secondary'], bg=COLORS['card'])
            self.skip_btn.configure(state='normal',
                                   fg=COLORS['fg_secondary'], bg=COLORS['card'])
        elif self.state == 'paused':
            self.main_btn.configure(text="▶  继续",
                                   bg=self.get_mode_color(),
                                   activebackground=self.get_mode_color())
            self.reset_btn.configure(state='normal',
                                    fg=COLORS['fg_secondary'], bg=COLORS['card'])
            self.skip_btn.configure(state='normal',
                                   fg=COLORS['fg_secondary'], bg=COLORS['card'])

    def update_session_display(self):
        self.counter_label.configure(
            text=f"今日已完成 {self.completed_pomodoros} 个番茄"
        )

        # Update tomato row
        for w in self.tomato_row.winfo_children():
            w.destroy()

        # Show up to 16 tomatoes, then a "+N" indicator
        max_show = 16
        to_show = min(self.completed_pomodoros, max_show)
        for _ in range(to_show):
            tk.Label(self.tomato_row, text="🍅", font=FONTS['tomato'],
                    bg=COLORS['bg']).pack(side='left', padx=1)

        if self.completed_pomodoros > max_show:
            tk.Label(self.tomato_row,
                    text=f"+{self.completed_pomodoros - max_show}",
                    font=('Microsoft YaHei', 10), bg=COLORS['bg'],
                    fg=COLORS['fg_secondary']).pack(side='left', padx=2)

    # ─── Notifications ──────────────────────────────────────────────────────

    def play_notification(self):
        if not self.settings['sound_enabled']:
            return

        def _play():
            try:
                # Play a pleasant notification melody
                import threading as _t
                freq_dur = [(880, 150), (660, 100), (880, 150), (1100, 200)]
                if self.mode == 'work':
                    freq_dur = [(880, 150), (660, 100), (880, 150), (1100, 300)]
                else:
                    freq_dur = [(660, 150), (880, 150), (1100, 200)]

                for freq, dur in freq_dur:
                    winsound.Beep(freq, dur)
            except:
                winsound.MessageBeep()

        import threading
        threading.Thread(target=_play, daemon=True).start()

    def show_completion_dialog(self, title, message):
        """Non-blocking completion notification."""
        self.root.after(200, lambda: self._show_dialog(title, message))

    def _show_dialog(self, title, message):
        try:
            top = tk.Toplevel(self.root)
            top.title(title)
            top.geometry("300x150")
            top.configure(bg=COLORS['card'])
            top.resizable(False, False)

            # Center on parent
            x = self.root.winfo_x() + (self.root.winfo_width() - 300) // 2
            y = self.root.winfo_y() + (self.root.winfo_height() - 150) // 2
            top.geometry(f"+{x}+{y}")

            top.transient(self.root)
            top.grab_set()

            tk.Label(top, text=title, font=('Microsoft YaHei', 14, 'bold'),
                    bg=COLORS['card'], fg=COLORS['fg']).pack(pady=(20, 5))
            tk.Label(top, text=message, font=('Microsoft YaHei', 11),
                    bg=COLORS['card'], fg=COLORS['fg_secondary']).pack(pady=(0, 15))

            btn = tk.Button(top, text="知道了 ✅", font=FONTS['button'],
                           bg=self.get_mode_color(), fg='white', bd=0,
                           cursor='hand2', command=top.destroy)
            btn.pack(pady=(5, 10))

        except Exception:
            pass

    # ─── Settings ───────────────────────────────────────────────────────────

    def toggle_settings(self):
        if self.settings_frame.winfo_children():
            self.settings_frame.pack_forget()
            for w in self.settings_frame.winfo_children():
                w.destroy()
            return

        self.settings_frame.pack(fill='x', pady=(10, 0), padx=5)
        self.build_settings_ui()

    def build_settings_ui(self):
        for w in self.settings_frame.winfo_children():
            w.destroy()

        sf = self.settings_frame
        sf.configure(bg=COLORS['card'])

        # Header
        header = tk.Frame(sf, bg=COLORS['card'])
        header.pack(fill='x', padx=15, pady=(10, 5))
        tk.Label(header, text="⚙ 设置", font=('Microsoft YaHei', 12, 'bold'),
                bg=COLORS['card'], fg=COLORS['fg']).pack(side='left')

        close_btn = tk.Label(header, text="✕", font=('Microsoft YaHei', 12),
                            bg=COLORS['card'], fg=COLORS['fg_secondary'],
                            cursor='hand2')
        close_btn.pack(side='right')
        close_btn.bind('<Button-1>', lambda e: self.toggle_settings())

        # Separator
        ttk.Separator(sf, orient='horizontal').pack(fill='x', padx=10, pady=(0, 10))

        # Time settings
        content = tk.Frame(sf, bg=COLORS['card'])
        content.pack(fill='x', padx=15, pady=(0, 10))

        time_configs = [
            ('work_time', '🎯 工作时间', 1, 60),
            ('short_break', '☕ 短休息', 1, 30),
            ('long_break', '🌿 长休息', 1, 60),
        ]

        self.settings_vars = {}
        for key, label, min_v, max_v in time_configs:
            row = tk.Frame(content, bg=COLORS['card'])
            row.pack(fill='x', pady=3)

            tk.Label(row, text=label, font=FONTS['settings_label'],
                    bg=COLORS['card'], fg=COLORS['fg']).pack(side='left')

            var = tk.IntVar(value=self.settings[key])
            self.settings_vars[key] = var

            def make_cmd(k=key):
                return lambda v=None: self._on_setting_change(k)

            spin = tk.Spinbox(row, from_=min_v, to=max_v, textvariable=var,
                             width=4, font=FONTS['settings_value'],
                             bd=1, relief='solid',
                             command=make_cmd())
            spin.pack(side='right', padx=(5, 0))
            tk.Label(row, text="分钟", font=FONTS['settings_label'],
                    bg=COLORS['card'], fg=COLORS['fg_secondary']).pack(side='right')

            var.trace_add('write', lambda *a, k=key: self._on_setting_change(k))

        # Long break interval
        row = tk.Frame(content, bg=COLORS['card'])
        row.pack(fill='x', pady=3)
        tk.Label(row, text="🔄 长休息间隔", font=FONTS['settings_label'],
                bg=COLORS['card'], fg=COLORS['fg']).pack(side='left')

        lb_var = tk.IntVar(value=self.settings['long_break_interval'])
        self.settings_vars['long_break_interval'] = lb_var
        lb_spin = tk.Spinbox(row, from_=1, to=10, textvariable=lb_var,
                            width=4, font=FONTS['settings_value'],
                            bd=1, relief='solid')
        lb_spin.pack(side='right', padx=(5, 0))
        tk.Label(row, text="个番茄", font=FONTS['settings_label'],
                bg=COLORS['card'], fg=COLORS['fg_secondary']).pack(side='right')
        lb_var.trace_add('write', lambda *a: self._on_setting_change('long_break_interval'))

        # Separator
        ttk.Separator(sf, orient='horizontal').pack(fill='x', padx=10, pady=(5, 5))

        # Toggle options
        options_frame = tk.Frame(sf, bg=COLORS['card'])
        options_frame.pack(fill='x', padx=15, pady=(0, 10))

        toggle_configs = [
            ('sound_enabled', '🔔 启用声音'),
            ('auto_start_breaks', '⏩ 自动开始休息'),
            ('auto_start_work', '⏩ 自动开始工作'),
        ]

        for key, label in toggle_configs:
            row = tk.Frame(options_frame, bg=COLORS['card'])
            row.pack(fill='x', pady=2)

            var = tk.BooleanVar(value=self.settings[key])
            self.settings_vars[key] = var

            cb = tk.Checkbutton(row, text=label, variable=var,
                               bg=COLORS['card'], fg=COLORS['fg'],
                               font=FONTS['settings_label'],
                               selectcolor='white',
                               command=lambda k=key: self._on_setting_change(k))
            cb.pack(side='left')

    def _on_setting_change(self, key):
        var = self.settings_vars.get(key)
        if var is None:
            return

        if isinstance(var, tk.BooleanVar):
            self.settings[key] = var.get()
        elif isinstance(var, tk.IntVar):
            self.settings[key] = var.get()
        else:
            try:
                self.settings[key] = int(var.get())
            except:
                return

        # If we're idle, update the timer display to reflect new durations
        if self.state == 'idle':
            self.time_remaining = self.get_mode_duration()
            self.update_display()

        self.save_settings()

    # ─── Persistence ────────────────────────────────────────────────────────

    def get_settings_path(self):
        appdata = os.environ.get('APPDATA', os.path.expanduser('~'))
        return os.path.join(appdata, 'PomodoroTimer', 'settings.json')

    def get_log_path(self):
        appdata = os.environ.get('APPDATA', os.path.expanduser('~'))
        return os.path.join(appdata, 'PomodoroTimer', 'pomodoro_log.json')

    def load_settings(self):
        path = self.get_settings_path()
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    self.settings.update(saved)
            except Exception:
                pass

        # Load today's session count
        self.load_today_count()

    def load_today_count(self):
        path = self.get_log_path()
        today = datetime.now().strftime('%Y-%m-%d')
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    log = json.load(f)
                    if isinstance(log, dict) and log.get('date') == today:
                        self.completed_pomodoros = log.get('count', 0)
                        self.since_long_break = log.get('since_long_break', 0)
            except Exception:
                pass

    def save_settings(self):
        path = self.get_settings_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def save_today_count(self):
        path = self.get_log_path()
        today = datetime.now().strftime('%Y-%m-%d')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump({
                    'date': today,
                    'count': self.completed_pomodoros,
                    'since_long_break': self.since_long_break,
                }, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # ─── Misc ───────────────────────────────────────────────────────────────

    def toggle_pin(self):
        current = self.root.attributes('-topmost')
        self.root.attributes('-topmost', not current)
        self.pin_btn.configure(
            fg=COLORS['accent'] if not current else COLORS['fg_secondary']
        )

    def on_closing(self):
        self.save_settings()
        self.save_today_count()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


# ─── Entry Point ────────────────────────────────────────────────────────────

if __name__ == '__main__':
    import sys
    import traceback

    # Enable DPI awareness for sharp rendering on Windows
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except:
            pass

    try:
        app = PomodoroTimer()
        app.run()
    except Exception:
        # Log error to file (critical when running with pythonw, no console)
        error_log = os.path.join(
            os.environ.get('APPDATA', os.path.expanduser('~')),
            'PomodoroTimer', 'error.log'
        )
        os.makedirs(os.path.dirname(error_log), exist_ok=True)
        with open(error_log, 'w', encoding='utf-8') as f:
            f.write(f"Pomodoro Timer Crash Report\n")
            f.write(f"Time: {datetime.now()}\n")
            f.write(f"Python: {sys.version}\n")
            f.write(f"Platform: {sys.platform}\n")
            f.write("-" * 60 + "\n")
            traceback.print_exc(file=f)
        raise
