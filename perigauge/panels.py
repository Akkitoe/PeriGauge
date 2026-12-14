"""History, private integration settings and local notifications."""

from __future__ import annotations

import sqlite3
import time
import tkinter as tk
from tkinter import messagebox, ttk

from .design import (
    BG,
    CARD,
    FAINT,
    INK,
    LIME,
    MONO,
    RED,
    button,
    check,
    label,
    section,
    ui_font,
    window_style,
)
from .display import pixels, size_window
from .i18n import present, tr
from .insights import History, estimate
from .local_api import Loopback


def popup(app, rows):
    w = tk.Toplevel(app.root, bg=BG)
    window_style(w)
    w.title("PeriGauge · " + tr("电量提醒"))
    w.attributes("-topmost", True)
    heading = tk.Frame(w, bg=BG)
    heading.pack(fill="x", padx=16, pady=(10, 4))
    section(heading, "LOW", tr("电量偏低"), RED)
    for row in rows:
        label(
            w, f"{present(row).name}   {row.display}", 12, INK, True, wraplength=pixels(w, 340)
        ).pack(anchor="w", padx=16, pady=(0, 6))
    button(w, tr("知道了"), w.destroy, True).pack(side="right", padx=14, pady=(3, 12))
    w.update_idletasks()
    w.geometry(
        f"+{max(0, w.winfo_screenwidth() - w.winfo_reqwidth() - 34)}+{max(0, w.winfo_screenheight() - w.winfo_reqheight() - 100)}"
    )
    w.after(12000, w.destroy)


class Insights:
    def __init__(self, app):
        self.app = app
        w = self.win = tk.Toplevel(app.root, bg=BG)
        w.title("PeriGauge · " + tr("续航与提醒"))
        window_style(w)
        size_window(w, 730, 680, 700, 620)
        wrap = tk.Frame(w, bg=BG)
        wrap.pack(fill="both", expand=True, padx=22, pady=18)
        section(wrap, "POWER", tr("续航与提醒"))
        bar = tk.Frame(wrap, bg=BG)
        bar.pack(fill="x", pady=10)
        self.device = ttk.Combobox(bar, state="readonly", width=28, font=(ui_font(), 10))
        self.device.pack(side="left", ipady=3, expand=True, fill="x")
        self.period = ttk.Combobox(
            bar,
            state="readonly",
            values=[tr("24 小时"), tr("7 天"), tr("30 天")],
            width=10,
            font=(ui_font(), 10),
        )
        self.period.current(0)
        self.period.pack(side="left", padx=10, ipady=3)
        for field in (self.device, self.period):
            field.bind("<<ComboboxSelected>>", lambda _: self.chart())
        button(bar, tr("清空历史"), self.clear).pack(side="right")
        self.graph = tk.Canvas(
            wrap, height=pixels(w, 184), width=pixels(w, 680), bg=CARD, highlightthickness=0
        )
        self.graph.bind("<Configure>", self.resize_graph)
        self.note = label(wrap, "", 10, FAINT, wraplength=pixels(w, 670), justify="left")
        self.note.pack(fill="x", pady=10)
        self.save_history = tk.BooleanVar(value=app.options.history)
        check(wrap, tr("在此电脑记录实时电量，最多保留 30 天"), self.save_history).pack(anchor="w")
        bar = tk.Frame(wrap, bg=BG)
        bar.pack(fill="x", pady=(6, 12))
        label(bar, tr("低电量提醒")).pack(side="left")
        self.limit = ttk.Spinbox(bar, from_=0, to=99, width=6, font=(MONO, 12, "bold"))
        self.limit.set(str(app.options.threshold))
        self.limit.pack(side="left", padx=8, ipady=3)
        label(bar, tr("%  ·  0 关闭提醒"), 9, FAINT).pack(side="left")
        button(bar, tr("应用设置"), self.apply, True).pack(side="right")
        bar = tk.Frame(wrap, bg=BG)
        bar.pack(fill="x", pady=4)
        label(bar, tr("本机 API"), 12, LIME, True).pack(side="left")
        self.toggle = button(bar, "", self.api)
        self.toggle.pack(side="right")
        self.copy = button(bar, tr("复制 PowerShell 命令"), self.copy_command)
        self.copy.pack(side="right", padx=8)
        self.endpoint = label(wrap, "", 9, FAINT, wraplength=pixels(w, 670), justify="left")
        self.endpoint.pack(fill="x", pady=4)
        self.graph.pack(before=self.note, fill="both", expand=True)
        self.sync()
        self.chart()

    def sync(self):
        service = self.app.api
        self.toggle.configure(text=tr("关闭 API") if service else tr("本次开启"))
        self.copy.configure(state="normal" if service else "disabled")
        self.endpoint["text"] = (
            service.url + "   ·   " + tr("复制的命令含本次访问令牌，请勿分享。")
            if service
            else tr("仅监听 127.0.0.1，提供只读电量快照。程序退出后令牌失效，重启时默认关闭。")
        )

    def api(self):
        if self.app.api:
            self.app.api.close()
            self.app.api = None
        else:
            try:
                self.app.api = Loopback()
                self.app.api.update(self.app.snapshot.rows, self.app.stamp)
            except OSError:
                self.endpoint["text"] = tr("启动失败，请检查本地网络权限。")
                return
        self.sync()

    def copy_command(self):
        service = self.app.api
        if service:
            self.win.clipboard_clear()
            self.win.clipboard_append(
                "Invoke-RestMethod '"
                + service.url
                + "' -Headers @{Authorization='Bearer "
                + service.token
                + "'}"
            )
            self.endpoint["text"] = tr("已复制本机查询命令，内含访问令牌。请勿发送给他人。")

    def apply(self):
        try:
            n = int(self.limit.get())
            if not 0 <= n <= 99:
                raise ValueError
        except ValueError:
            self.note["text"] = tr("提醒阈值应在 0 到 99 之间。")
            return
        opts = self.app.options
        old = opts.history, opts.threshold
        try:
            opts.history = self.save_history.get()
            opts.threshold = n
            if opts.history and not self.app.history:
                self.app.history = History()
            opts.persist()
        except (OSError, sqlite3.Error):
            opts.history, opts.threshold = old
            self.note["text"] = tr("设置保存失败。")
            return
        if n != old[1]:
            self.app.alerts.sent.clear()
        self.app.request()
        self.chart()
        self.note["text"] = tr("设置已保存。") + " " + self.note["text"]

    def clear(self):
        if messagebox.askyesno(tr("清空历史"), tr("删除所有设备的本地电量记录？"), parent=self.win):
            try:
                if not self.app.history:
                    self.app.history = History()
                self.app.history.erase()
                self.chart()
            except (OSError, sqlite3.Error):
                self.note["text"] = tr("无法清空历史。")

    def resize_graph(self, event=None):
        # Scale only the coordinates. Tk already renders text at the display DPI.
        width, height = self.graph.winfo_width(), self.graph.winfo_height()
        if min(width, height) > 1:
            old_w, old_h = self.graph_size
            self.graph.scale("all", 0, 0, width / old_w, height / old_h)
            self.graph_size = width, height

    def chart(self):
        rows = [r for r in self.app.snapshot.rows if r.state == "live" and r.level is not None]
        old = self.device.get()
        self.device["values"] = [f"{present(r).name} · {r.key[:5]}" for r in rows]
        if rows:
            self.device.current(next((n for n, r in enumerate(rows) if old.endswith(r.key[:5])), 0))
        else:
            self.device.set("")
        canvas = self.graph
        canvas.delete("all")
        self.graph_size = 680, 184
        history = self.app.history
        if not self.app.options.history or not rows or history is None:
            canvas.create_text(
                340,
                92,
                text=tr("启用记录后，连接有实时百分比的设备即可查看曲线"),
                font=(ui_font(), 10),
                fill=FAINT,
            )
            self.note["text"] = tr(
                "设备名称和蓝牙记录不会写入历史。关闭记录可暂停采样，清空可删除已有数据。"
            )
            self.resize_graph()
            return
        row = rows[self.device.current()]
        hours = (24, 168, 720)[self.period.current()]
        now = time.time()
        try:
            samples = history.series(row.key, hours, now)
        except sqlite3.Error:
            self.note["text"] = tr("无法读取历史数据。")
            return
        for pct in (0, 25, 50, 75, 100):
            y = 150 - 1.3 * pct
            canvas.create_text(40, y, text=f"{pct}%", font=(MONO, 10), fill=FAINT, anchor="e")
            canvas.create_line(50, y, 658, y, fill="#444642")
        canvas.create_text(
            50,
            169,
            text=tr("{0}前", self.period.get()),
            font=(ui_font(), 9),
            anchor="w",
            fill=FAINT,
        )
        canvas.create_text(658, 169, text=tr("现在"), font=(ui_font(), 9), anchor="e", fill=FAINT)
        last = None
        stroke = pixels(canvas, 2)
        for stamp, pct, power in samples:
            x = 658 - (now - stamp) * 608 / (3600 * hours)
            y = 150 - pct * 1.3
            color = INK if power else LIME
            if last and stamp - last[0] <= 2400:
                canvas.create_line(last[1], last[2], x, y, width=stroke, fill=color)
            else:
                canvas.create_oval(x - 2, y - 2, x + 2, y + 2, fill=color, outline="")
            last = stamp, x, y
        self.resize_graph()
        hours_left = (
            estimate(samples)
            if samples and now - samples[-1][0] <= 2400 and not row.charging
            else None
        )
        info = (
            tr("充电中")
            if row.charging
            else tr("按近期耗电速度估算，剩余约 {0:g} 小时", hours_left)
            if hours_left is not None
            else tr("需连续放电至少 30 分钟、4 个样本且下降至少 3 个百分点")
        )
        self.note["text"] = tr("{0} 个样本  ·  当前 {1}  ·  {2}", len(samples), row.display, info)
