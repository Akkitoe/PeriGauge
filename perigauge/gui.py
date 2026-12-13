"""Single-window dashboard. Hardware work stays off the Tk thread."""

import sqlite3
import time
import tkinter as tk
from queue import Empty, SimpleQueue
from threading import Thread
from tkinter import messagebox, ttk

from . import __version__, tray
from .adapters import discover
from .core import Snapshot
from .design import BG, FAINT, FONT, INK, LIME, button, check, label, masthead, setup
from .display import enable_dpi, pixels, size_window
from .insights import Alerts, History, Options
from .readout import Readout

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
        faces = setup(root)
        root.title(
            f"PeriGauge    /    {__version__}" + ("    /    仅标准协议" if standard_only else "")
        )
        size_window(root, 710, 850, 700, 620)
        root.protocol("WM_DELETE_WINDOW", self.dismiss)
        if hidden:
            root.withdraw()

        def px(n):
            return pixels(root, n)

        margin = px(21)
        self.header = tk.Canvas(root, bg=BG, highlightthickness=0, height=px(142))
        self.header.pack(fill="x", padx=margin, pady=(px(7), 0))
        self.header.bind("<Configure>", lambda e: masthead(self.header, e.width, e.height))
        root.bind("<Configure>", self.resize)

        self.tabs = {}
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=margin, pady=(px(5), px(12)))
        for i, title in enumerate((*TABS, "协议库", "续航与提醒")):
            if title in TABS:

                def command(t=title):
                    self.select(t)
            else:
                command = self.show_wizard if title == "协议库" else self.show_insights
            b = button(bar, title, command)
            b.configure(font=(FONT, 12, "bold"), bg=BG, padx=px(7), pady=px(3))
            bar.columnconfigure(i, weight=1)
            b.grid(row=0, column=i, sticky="w" if i == 0 else "e" if i == 4 else "")
            if title in TABS:
                self.tabs[title] = b

        footer = tk.Frame(root, bg=BG)
        footer.pack(fill="x", side="bottom", padx=margin, pady=(px(4), px(10)))
        strip = tk.Frame(footer, bg=LIME)
        strip.pack(fill="x")
        self.refresh = button(strip, "⟳   立即刷新    [ F5 ]", self.request, True)
        self.refresh.configure(font=(FONT, 13, "bold"), anchor="w", pady=px(7))
        self.refresh.pack(side="left", fill="both", expand=True)
        self.interval = ttk.Combobox(
            strip,
            values=list(INTERVALS),
            width=9,
            state="readonly",
            font=(FONT, 12, "bold"),
            style="Refresh.TCombobox",
            justify="right",
            cursor="hand2",
        )
        self.interval.set(next(k for k, v in INTERVALS.items() if v == self.options.interval))
        self.interval.pack(side="right", padx=px(8))
        self.interval.bind("<<ComboboxSelected>>", lambda _: self.interval_changed())

        actions = tk.Frame(footer, bg=BG)
        actions.pack(fill="x", pady=(px(8), 0))
        for name, var, cmd in (
            ("常驻托盘", self.resident, self.toggle),
            ("登录时启动", self.login, self.autostart),
        ):
            check(actions, name, var, cmd).pack(side="left", padx=(0, px(14)))
        for title, cmd in (("退出", self.quit), ("创建桌面快捷方式", self.desktop)):
            action = button(actions, title, cmd)
            action.configure(bg=BG, padx=px(6))
            action.pack(side="right", padx=(px(10), 0))
        code = tk.Canvas(actions, width=px(66), height=px(13), highlightthickness=0, bg=BG)
        code.pack(expand=True)
        for x in (1, 4, 6, 8, 12, 16, 19, 21, 25, 27, 30, 34, 39, 41, 44, 48, 51, 54, 56, 60, 64):
            code.create_line(px(x), 0, px(x), px(13), fill=INK, width=px(2 if x % 4 == 0 else 1))
        self.status = label(footer, "正在查找设备…", 9, FAINT)
        self.status.pack(fill="x")
        self.status.configure(anchor="w")
        self.hint = label(footer, "", 9, FAINT)
        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=margin)
        self.canvas = Readout(body, faces, self.detail)
        self.scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrolled)
        self.canvas.pack(side="left", fill="both", expand=True)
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

    def resize(self, event):
        if event.widget is self.root:
            target = min(round(event.width * 0.21), round(event.height * 0.17))
            if self.header.winfo_reqheight() != target:
                self.header.configure(height=target)

    def scrolled(self, first, last):
        self.scrollbar.set(first, last)
        if float(last) - float(first) < 0.99999:
            if not self.scrollbar.winfo_manager():
                self.scrollbar.pack(side="right", fill="y", before=self.canvas)
        elif self.scrollbar.winfo_manager():
            self.scrollbar.pack_forget()

    def detail(self, text):
        if text:
            self.hint.configure(text=text)
            self.hint.pack(fill="x")
            self.status.pack_forget()
        elif self.hint.winfo_manager():
            self.hint.pack_forget()
            self.status.pack(fill="x")

    def scroll(self, e):
        if e.widget != self.interval and self.canvas.yview() != (0.0, 1.0):
            self.canvas.yview_scroll(-int(e.delta / 120), "units")

    def select(self, title):
        self.tab = title
        self.canvas.yview_moveto(0)
        self.render()

    def render(self):
        for key, states in TABS.items():
            count = sum(r.state in states for r in self.snapshot.rows)
            active = key == self.tab
            self.tabs[key].configure(
                text=f"{key}  {count:02d}" if active else key,
                fg=BG if active else INK,
                bg=LIME if active else BG,
            )
        visible = [r for r in self.snapshot.rows if r.state in TABS[self.tab]]
        empty = (
            "正在扫描…"
            if self.busy
            else {
                "设备电量": "没有实时读数。唤醒设备后按 F5，或查看蓝牙记录。",
                "蓝牙记录": "系统当前没有可用的蓝牙电量记录。",
                "未支持": "没有其他 HID 设备。",
            }[self.tab]
        )
        self.canvas.show(visible, self.options.threshold, empty)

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
        self.refresh.configure(state="normal", text="⟳   立即刷新    [ F5 ]")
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
        if self.tray:
            self.tray.threshold = self.options.threshold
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
