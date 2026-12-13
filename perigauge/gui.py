"""Single-window dashboard. Hardware work stays off the Tk thread."""

import sqlite3
import time
import tkinter as tk
from queue import Empty, SimpleQueue
from threading import Thread
from tkinter import messagebox, ttk

from . import tray
from .adapters import discover
from .core import Snapshot
from .display import enable_dpi, pixels, size_window
from .insights import Alerts, History, Options

BG = "#101721"
CARD = "#1b2635"
INK = "#f2f6fa"
FAINT = "#acbbce"
MINT = "#61e4c1"
BLUE = "#86baff"
FONT = "Microsoft YaHei UI"
INTERVALS = {
    "手动刷新": 0,
    "30 秒": 30,
    "1 分钟": 60,
    "2 分钟": 120,
    "5 分钟": 300,
    "10 分钟": 600,
    "15 分钟": 900,
    "30 分钟": 1800,
}
TABS = {"设备电量": ("live", "unavailable"), "蓝牙记录": ("cached",), "未支持": ("unsupported",)}


def label(parent, text, size=10, color=INK, bold=False, **opts):
    return tk.Label(
        parent,
        text=text,
        font=(FONT, size, "bold" if bold else "normal"),
        fg=color,
        bg=parent["bg"],
        anchor="w",
        **opts,
    )


def button(parent, text, command, active=False):
    return tk.Button(
        parent,
        text=text,
        command=command,
        bd=0,
        padx=pixels(parent, 14),
        pady=pixels(parent, 6),
        cursor="hand2",
        font=(FONT, 10, "bold"),
        fg=BG if active else INK,
        bg=MINT if active else "#29394e",
        activebackground=BLUE,
        activeforeground=BG,
        relief="flat",
    )


class Dashboard:
    def __init__(self, root, hidden=False, standard_only=False):
        self.root = root
        self.standard_only = standard_only
        self.results = SimpleQueue()
        self.events = SimpleQueue()
        self.snapshot = Snapshot()
        self.options = Options.load()
        self.alerts = Alerts()
        self.stamp = 0
        self.api = self.history = self.insights = self.wizard = None
        if self.options.history:
            try:
                self.history = History()
            except (OSError, sqlite3.Error):
                self.options.history = False
                messagebox.showwarning("PeriGauge", "无法打开历史数据库，本次已关闭记录。")
        self.timer = None
        self.busy = False
        self.closing = False
        self.tab = "设备电量"
        self.tray = None
        self.resident = tk.BooleanVar(value=hidden)
        self.login = tk.BooleanVar(value=tray.startup_path().exists())
        root.title("PeriGauge · 外设电量")
        root.configure(bg=BG)
        size_window(root, 794, 602, 760, 510)
        root.protocol("WM_DELETE_WINDOW", self.dismiss)
        if hidden:
            root.withdraw()
        header = tk.Frame(root, bg=BG)
        margin = pixels(root, 24)
        header.pack(fill="x", padx=margin, pady=(pixels(root, 20), pixels(root, 14)))
        label(header, "PeriGauge", 20, MINT, True).pack(side="left")
        label(header, "仅标准协议" if standard_only else "外设电量", 11, FAINT).pack(
            side="left", padx=12
        )
        self.refresh = button(header, "立即刷新", self.request, True)
        self.refresh.pack(side="right")
        self.interval = ttk.Combobox(
            header, values=list(INTERVALS), width=9, state="readonly", font=(FONT, 10)
        )
        self.interval.set(next(k for k, v in INTERVALS.items() if v == self.options.interval))
        self.interval.pack(side="right", padx=12)
        self.interval.bind("<<ComboboxSelected>>", lambda _: self.interval_changed())
        self.tabs = {}
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=margin)
        for title in TABS:
            b = button(bar, title, lambda t=title: self.select(t))
            b.pack(side="left", padx=(0, 6))
            self.tabs[title] = b
        button(bar, "续航与提醒", self.show_insights).pack(side="right")
        button(bar, "协议库与向导", self.show_wizard).pack(side="right", padx=7)
        self.hint = label(root, "", 9, FAINT)
        self.hint.pack(fill="x", padx=margin, pady=pixels(root, 10))

        footer = tk.Frame(root, bg=BG)
        footer.pack(fill="x", side="bottom", padx=margin, pady=(10, pixels(root, 18)))
        self.status = label(footer, "正在查找设备…", 9, FAINT)
        self.status.pack(fill="x", pady=(0, 10))
        for name, var, cmd in (
            ("常驻托盘", self.resident, self.toggle),
            ("登录时启动", self.login, self.autostart),
        ):
            tk.Checkbutton(
                footer,
                text=name,
                variable=var,
                command=cmd,
                bg=BG,
                fg=INK,
                selectcolor=CARD,
                activebackground=BG,
                activeforeground=INK,
                font=(FONT, 10),
                cursor="hand2",
            ).pack(side="left", padx=(0, 14))
        button(footer, "退出", self.quit).pack(side="right")
        button(footer, "创建桌面快捷方式", self.desktop).pack(side="right", padx=8)

        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=(margin, margin // 2))
        self.canvas = tk.Canvas(body, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.list = tk.Frame(self.canvas, bg=BG)
        window = self.canvas.create_window(0, 0, window=self.list, anchor="nw")
        self.list.bind(
            "<Configure>", lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(window, width=e.width))
        root.bind("<MouseWheel>", self.scroll)
        root.bind("<F5>", lambda _: self.request())
        try:
            # Never re-enter Tcl from a native WNDPROC (including after_idle).
            self.tray = tray.Tray(
                lambda: self.events.put("show"), lambda: self.events.put("refresh")
            )
            self.root.after(150, self.process_events)
        except OSError:
            self.resident.set(False)
            self.show()
        self.render()
        self.toggle()
        self.request()

    def interval_changed(self):
        self.options.interval = INTERVALS[self.interval.get()]
        self.schedule()
        try:
            self.options.persist()
        except OSError:
            self.status["text"] = "刷新间隔仅本次有效"

    def show_wizard(self):
        from .wizard import Wizard

        if not self.wizard or not self.wizard.win.winfo_exists():
            self.wizard = Wizard(self)
        self.wizard.win.deiconify()
        self.wizard.win.lift()

    def show_insights(self):
        from .panels import Insights

        if not self.insights or not self.insights.win.winfo_exists():
            self.insights = Insights(self)
        self.insights.win.deiconify()
        self.insights.win.lift()

    def collect(self):
        self.stamp = int(time.time())
        if self.api:
            self.api.update(self.snapshot.rows, self.stamp)
        if self.options.history and self.history is not None:
            try:
                self.history.record(self.snapshot.rows, self.stamp)
            except sqlite3.Error:
                self.snapshot.warnings.append("无法写入历史")
        if self.insights and self.insights.win.winfo_exists():
            self.insights.chart()
        notices = self.alerts.check(self.snapshot.rows, self.options.threshold)
        if notices:
            from .panels import popup

            popup(self, notices)

    def process_events(self):
        while not self.events.empty():
            event = self.events.get_nowait()
            if event == "show":
                self.show()
            else:
                self.request()
        if not self.closing:
            self.root.after(150, self.process_events)

    def scroll(self, e):
        if self.list.winfo_height() > self.canvas.winfo_height() and e.widget != self.interval:
            self.canvas.yview_scroll(-int(e.delta / 120), "units")

    def select(self, title):
        self.tab = title
        self.canvas.yview_moveto(0)
        self.render()

    def render(self):
        for widget in self.list.winfo_children():
            widget.destroy()
        for key, states in TABS.items():
            count = sum(r.state in states for r in self.snapshot.rows)
            self.tabs[key].configure(
                text=f"{key}   {count}",
                fg=MINT if key == self.tab else FAINT,
                bg="#203b40" if key == self.tab else CARD,
            )
        self.hint.configure(
            text={
                "设备电量": "按设备自动识别。插拔或唤醒后，按 F5 重新读取。",
                "蓝牙记录": "Windows 保存的历史电量。记录可能来自已断开的设备，不计入实时读数。",
                "未支持": "包含内置和有线 HID 设备。可用 --diagnose 生成不含名称的接口清单。",
            }[self.tab]
        )
        visible = [r for r in self.snapshot.rows if r.state in TABS[self.tab]]
        if not visible:
            label(
                self.list,
                "正在扫描…"
                if self.busy
                else {
                    "设备电量": "没有可读取的设备。请检查接收器，或查看蓝牙记录。",
                    "蓝牙记录": "系统当前没有可用的蓝牙电量记录。",
                    "未支持": "没有其他 HID 设备。",
                }[self.tab],
                11,
                FAINT,
            ).pack(pady=42)
        for row in visible:
            card = tk.Frame(
                self.list, bg=CARD, padx=pixels(self.root, 18), pady=pixels(self.root, 13)
            )
            card.pack(fill="x", pady=(0, pixels(self.root, 9)), padx=(0, 6))
            color = (
                BLUE
                if row.state == "cached"
                else FAINT
                if row.level is None
                else "#ffa573"
                if row.level <= 20
                else MINT
            )
            label(card, row.display, 23, color, True).pack(side="right", padx=(18, 0))
            name = row.name.replace("\n", " ").replace("\r", " ")
            label(
                card,
                name if len(name) <= 48 else name[:47] + "…",
                12,
                INK,
                True,
                wraplength=pixels(card, 485),
                justify="left",
            ).pack(fill="x")
            details = "   ·   ".join(x for x in (row.source, row.model, row.status, row.note) if x)
            label(card, details, 9, FAINT, wraplength=pixels(card, 495), justify="left").pack(
                fill="x", pady=(3, 0)
            )
            if row.level is not None:
                track = tk.Frame(card, bg="#304058", height=pixels(card, 5))
                track.pack(fill="x", pady=(pixels(card, 10), 2))
                if row.level:
                    tk.Frame(track, bg=color).place(relheight=1, relwidth=row.level / 100)

    def schedule(self):
        if self.timer:
            self.root.after_cancel(self.timer)
            self.timer = None
        seconds = INTERVALS[self.interval.get()]
        if seconds and not self.busy:
            self.timer = self.root.after(seconds * 1000, self.request)

    def request(self):
        if self.busy or self.closing:
            return
        self.busy = True
        self.schedule()
        self.refresh.configure(state="disabled", text="读取中…")
        self.status.configure(text="正在查询外设…")

        def worker():
            try:
                self.results.put(discover(self.standard_only))
            except Exception:
                self.results.put(Snapshot(warnings=["扫描失败，请重新刷新"]))

        Thread(target=worker, daemon=True).start()
        self.root.after(80, self.finish)

    def finish(self):
        try:
            self.snapshot = self.results.get_nowait()
        except Empty:
            self.root.after(80, self.finish)
            return
        self.busy = False
        self.refresh.configure(state="normal", text="立即刷新")
        self.collect()
        n = sum(r.state == "live" for r in self.snapshot.rows)
        self.status.configure(
            text="   ·   ".join(
                [time.strftime("%H:%M:%S"), f"{n} 台设备有实时读数", *self.snapshot.warnings]
            )
        )
        self.render()
        self.toggle()
        self.schedule()

    def toggle(self):
        if self.resident.get():
            if not self.tray or not self.tray.update(self.snapshot.rows):
                self.resident.set(False)
                self.show()
                self.status.configure(text="无法添加托盘图标，面板已保留")
            else:
                self.status.configure(
                    text=self.status["text"].split("   |")[0] + "   |   托盘左键刷新，右键打开"
                )
        elif self.tray:
            self.tray.clear()
            self.status.configure(text=self.status["text"].split("   |")[0])

    def autostart(self):
        try:
            ok = tray.shortcut(True, self.login.get(), self.standard_only)
        except OSError:
            ok = False
        self.login.set(tray.startup_path().exists())
        if not ok:
            messagebox.showwarning("PeriGauge", "无法更新启动快捷方式，请检查是否有同名文件。")

    def desktop(self):
        try:
            ok = tray.shortcut(False, standard_only=self.standard_only)
        except OSError:
            ok = False
        self.status.configure(
            text="桌面快捷方式已创建" if ok else "创建失败，请检查是否有同名快捷方式"
        )

    def show(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def dismiss(self):
        if self.resident.get() and self.tray and self.tray.icons:
            for panel in (self.insights, self.wizard):
                if panel and panel.win.winfo_exists():
                    panel.win.withdraw()
            self.root.withdraw()
        else:
            self.quit()

    def quit(self):
        self.closing = True
        if self.api:
            self.api.close()
        if self.history:
            self.history.close()
        if self.tray:
            self.tray.close()
        self.root.destroy()


def run(hidden=False, standard_only=False):
    enable_dpi()
    if tray.activate_existing():
        return 0
    root = tk.Tk()
    Dashboard(root, hidden, standard_only)
    root.mainloop()
    return 0
