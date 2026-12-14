"""Local profile editor. Only declared, vendor-specific input and feature reports are eligible."""

import tkinter as tk
from dataclasses import asdict
from pathlib import Path
from queue import SimpleQueue
from threading import Thread
from tkinter import filedialog, messagebox, ttk

from . import adapters, library, native, protocols
from .core import model_id
from .design import BG, FAINT, LIME, button, label, section, ui_font, window_style
from .display import pixels, size_window
from .i18n import catalog_label, tr


def candidates(ports):
    choices = []
    for d in ports:
        if not d.usb or d.usage_page < 0xFF00 or model_id(d) in protocols.CATALOG:
            continue
        for direction, kind, n in [(2, "feature", d.feature_len), (0, "input", d.input_len)]:
            if 2 <= n <= 512:
                for rid in sorted(d.reports[direction]):
                    choices.append(
                        dict(
                            model=model_id(d),
                            usage=f"{d.usage_page:04X}:{d.usage:04X}",
                            kind=kind,
                            report=rid,
                            length=n,
                        )
                    )
    return choices


class Wizard:
    def __init__(self, app):

        self.app = app
        w = self.win = tk.Toplevel(app.root, bg=BG)
        w.title("PeriGauge · " + tr("社区协议库"))
        window_style(w)
        size_window(w, 730, 710, 700, 667)
        wrap = tk.Frame(w, bg=BG)
        wrap.pack(fill="both", expand=True, padx=22, pady=16)
        section(wrap, "PROFILES", tr("社区协议库"))
        label(
            wrap, tr("内置协议可直接使用。自定义配置仅适用于未收录的 USB 厂商接口。"), 10, FAINT
        ).pack(anchor="w", pady=(2, 8))
        self.entries = []
        self.catalog = ttk.Combobox(wrap, state="readonly", font=(ui_font(), 10))
        self.catalog.pack(fill="x", ipady=3)
        self.catalog.bind("<<ComboboxSelected>>", lambda _: self.select())
        manage = tk.Frame(wrap, bg=BG)
        manage.pack(fill="x", pady=8)
        for text, fn in [
            (tr("导入 JSON"), self.load),
            (tr("导出诊断"), self.diagnose),
            (tr("导出配置"), self.export),
            (tr("移除用户配置"), self.remove),
        ]:
            button(manage, text, fn).pack(side="left", padx=(0, 6))
        label(wrap, tr("01   /   选择报告"), 11, LIME, True).pack(anchor="w", pady=(5, 4))
        self.choice = ttk.Combobox(wrap, state="readonly", font=(ui_font(), 10))
        self.choice.pack(fill="x", ipady=3)
        self.choice.bind("<<ComboboxSelected>>", lambda _: self.choose_report())
        label(wrap, tr("02   /   填写取值规则"), 11, LIME, True).pack(anchor="w", pady=(16, 6))
        grid = tk.Frame(wrap, bg=BG)
        grid.pack(fill="x")
        self.inputs = {}
        for i, (key, title, default) in enumerate(
            [
                ("name", tr("显示名称"), ""),
                ("offset", tr("电量偏移（十进制）"), "1"),
                ("maximum", tr("原始最大值"), "100"),
                ("prefix", tr("可选前缀（十六进制）"), ""),
            ]
        ):
            var = tk.StringVar(value=default)
            self.inputs[key] = var
            label(grid, title, 9, FAINT).grid(row=2 * (i // 2), column=i % 2, sticky="w")
            ttk.Entry(grid, textvariable=var, font=(ui_font(), 10)).grid(
                row=2 * (i // 2) + 1, column=i % 2, sticky="ew", padx=(0, 10), pady=(2, 6)
            )
        grid.columnconfigure((0, 1), weight=1)
        label(
            wrap,
            tr("第 0 字节是报告编号。偏移 1 表示紧随其后的第一个字节。前缀从偏移 1 开始。"),
            9,
            FAINT,
        ).pack(anchor="w", pady=4)
        label(wrap, tr("03   /   对照厂商电量验证，再保存"), 11, LIME, True).pack(
            anchor="w", pady=(10, 4)
        )
        self.note = label(wrap, tr("正在枚举接口…"), 10, wraplength=pixels(w, 675), justify="left")
        self.note.pack(fill="x")
        foot = tk.Frame(wrap, bg=BG)
        foot.pack(fill="x", side="bottom")
        button(foot, tr("重新扫描"), self.rescan).pack(side="left")
        button(foot, tr("保存并启用"), self.install, True).pack(side="right")
        button(foot, tr("测试读取"), self.test).pack(side="right", padx=8)
        self.running = False
        self.verified = None
        self.options = []
        self.refresh()
        self.rescan()

    def refresh(self):
        self.entries = [(path, None) for path in library.installed()] + [
            (None, key) for key in sorted(protocols.CATALOG)
        ]
        self.catalog["values"] = [
            tr("用户") + " · " + path.stem
            if path
            else tr("内置") + f" · {key} · " + catalog_label(protocols.CATALOG[key]["label"])
            for path, key in self.entries
        ]
        self.catalog.set(tr("内置 {0} 组 USB 标识 · 选择一项查看", len(protocols.CATALOG)))

    def background(self, fn, callback):
        if self.running:
            return
        self.running = True
        mailbox = SimpleQueue()

        def work():
            try:
                mailbox.put(fn())
            except Exception:
                mailbox.put(None)

        def poll():
            if mailbox.empty():
                self.win.after(80, poll)
                return
            self.running = False
            result = mailbox.get()
            if result is not None:
                callback(result)
            else:
                self.note["text"] = tr("读取失败。请检查接口、重复设备或报告字段。")

        Thread(target=work, daemon=True).start()
        self.win.after(80, poll)

    def rescan(self):
        def done(options):
            self.options = options
            self.update_choices()
            if options:
                self.choice.current(0)
                self.choose_report()
            else:
                self.choice.set(tr("未发现未收录的 USB 厂商报告"))
                self.note["text"] = tr("可先从上方浏览内置目录，或导入社区 JSON 检查字段。")

        self.background(lambda: candidates(native.ports()), done)

    def update_choices(self):
        self.choice["values"] = [
            f"{p['model']}   ·   {p['usage']}   ·   {p['kind']}   ·   ID {p['report']:02X}   ·   {p['length']} "
            + tr("字节")
            for p in self.options
        ]

    def choose_report(self):
        self.verified = None
        self.note["text"] = tr("请使用已知的电量字段。仅一次读数相同不能证明协议正确。")

    def show_profile(self, profile):
        data = asdict(profile)
        data.pop("version")
        for key, var in self.inputs.items():
            var.set(data.pop(key))
        if data not in self.options:
            self.options.append(data)
            self.update_choices()
        self.choice.current(self.options.index(data))
        self.choose_report()

    def load(self, path=None):
        path = path or filedialog.askopenfilename(parent=self.win, filetypes=[("JSON", "*.json")])
        if path:
            try:
                self.show_profile(library.read_profile(Path(path)))
            except (ValueError, OSError) as e:
                self.note["text"] = tr("无法导入，请检查格式。") + " " + tr(str(e))

    def select(self):
        n = self.catalog.current()
        if n < 0:
            return
        path, key = self.entries[n]
        if path:
            self.load(path)
        else:
            item = protocols.CATALOG[key]
            self.note["text"] = (
                catalog_label(item["label"])
                + " · "
                + item["family"]
                + " · "
                + tr("内置只读协议。下方表单仅用于自定义报告。")
            )

    def value(self):
        n = self.choice.current()
        if n < 0:
            self.note["text"] = tr("请先选择一个未收录的报告，或导入 JSON。")
            return
        try:
            profile = library.Profile(
                **self.options[n],
                name=self.inputs["name"].get().strip(),
                maximum=int(self.inputs["maximum"].get()),
                offset=int(self.inputs["offset"].get()),
                prefix=self.inputs["prefix"].get().replace(" ", "").upper(),
            )
            if profile.model in protocols.CATALOG:
                raise ValueError(tr("内置配置不可覆盖"))
            return profile
        except ValueError as exc:
            self.note["text"] = tr(str(exc))

    def test(self):
        if self.app.standard_only:
            self.note["text"] = tr("标准模式禁用了自定义读取。")
            return
        profile = self.value()
        if not profile or self.running:
            return
        self.verified = None
        self.note["text"] = tr("正在只读验证…")

        def checked(rows):
            if rows:
                self.verified = profile
                self.note["text"] = tr(
                    "本次读取 {0}。请先与厂商软件核对，并在电量变化后再次验证。", rows[0].display
                )
            else:
                self.note["text"] = tr("未收到符合规则的报告。请检查编号、前缀和偏移。")

        self.background(lambda: adapters.probe(profile, list(native.ports())), checked)

    def install(self):
        profile = self.value()
        if not profile or self.verified != profile or self.app.standard_only:
            self.note["text"] = tr("请先成功测试当前配置。仅测试通过的规则可以启用。")
            return
        if not messagebox.askyesno(
            tr("保存配置"),
            tr("启用 {0} 的读取规则并替换本地同型号配置？", profile.name),
            parent=self.win,
        ):
            return
        try:
            library.save(profile)
            self.refresh()
            self.app.request()
            self.note["text"] = tr("已启用。标准 HID 字段仍优先。")
        except OSError:
            self.note["text"] = tr("保存失败，请检查用户目录权限。")

    def diagnose(self):
        from .core import diagnostic

        if self.running:
            return
        where = filedialog.asksaveasfilename(
            parent=self.win,
            defaultextension=".json",
            initialfile="hid-diagnostic.json",
            filetypes=[("JSON", "*.json")],
        )
        if not where:
            return

        def save(doc):
            try:
                library.write_json(Path(where), doc)
                self.note["text"] = tr("已导出接口规格。分享前请只保留目标型号。")
            except OSError:
                self.note["text"] = tr("导出失败。")

        self.background(lambda: diagnostic(native.ports()), save)

    def export(self):
        profile = self.value()
        if not profile:
            return
        path = filedialog.asksaveasfilename(
            parent=self.win, defaultextension=".json", filetypes=[("JSON", "*.json")]
        )
        if path:
            try:
                library.write_json(Path(path), asdict(profile))
                self.note["text"] = tr("导出完成。公开前请确认名称中没有个人信息。")
            except OSError:
                self.note["text"] = tr("无法写入文件。")

    def remove(self):
        n = self.catalog.current()
        if n < 0 or not self.entries[n][0]:
            self.note["text"] = tr("请在顶部选择一个用户配置。")
            return
        path = self.entries[n][0]
        if messagebox.askyesno(
            tr("移除配置"), tr("删除本地配置 {0}？", path.name), parent=self.win
        ):
            try:
                path.unlink()
                self.refresh()
                self.app.request()
                self.note["text"] = tr("用户配置已移除。")
            except OSError:
                self.note["text"] = tr("删除失败。")
