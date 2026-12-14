"""Locale coverage and language switching without real HID or user settings."""

import ast
import json
import sys
import tempfile
import unittest
from pathlib import Path
from string import Formatter
from unittest.mock import patch

from perigauge import i18n
from perigauge.core import Reading, Snapshot
from perigauge.insights import Options


class LanguageTests(unittest.TestCase):
    def tearDown(self):
        import gc

        gc.collect()
        i18n.use("zh")

    def test_all_labels_and_placeholders(self):
        def fields(text):
            return sorted(
                (key, spec) for _, key, spec, _ in Formatter().parse(text) if key is not None
            )

        keys = set()
        for path in [*Path("perigauge").glob("*.py"), Path("launcher.py")]:
            for node in ast.walk(ast.parse(path.read_text("utf8"))):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "tr"
                    and isinstance(node.args[0], ast.Constant)
                ):
                    keys.add(node.args[0].value)
        self.assertFalse(keys - i18n.MESSAGES.keys())
        for source, translations in i18n.MESSAGES.items():
            self.assertEqual(len(translations), 3, source)
            for target in translations:
                self.assertTrue(target.strip(), source)
                self.assertEqual(fields(source), fields(target), source)

    def test_old_settings_and_language_choice(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("perigauge.insights.home", return_value=Path(folder)),
        ):
            path = Path(folder) / "settings.json"
            path.write_text(json.dumps(dict(threshold=18, history=True, interval=600)))
            options = Options.load()
            self.assertEqual(options.interval, 600)
            options.language = "ko"
            options.persist()
            self.assertEqual(Options.load().language, "ko")
            self.assertTrue(Options.load().history)
            self.assertEqual(Options.load().threshold, 18)

    def test_composite_error_and_user_label(self):
        i18n.use("en")
        failed = Reading("Test", source="标准 HID / USB 协议", state="unavailable")
        self.assertEqual(i18n.present(failed).source, "Standard HID / USB protocol")
        own = Reading("Logitech · 插槽 1", source="社区配置")
        self.assertEqual(i18n.present(own).name, own.name)

    @unittest.skipUnless(sys.platform == "win32", "Windows language IDs")
    def test_system_language_fallback(self):
        for lang_id, expected in [
            (0x411, "ja"),
            (0x412, "ko"),
            (0x804, "zh"),
            (0x409, "en"),
            (0x407, "en"),
        ]:
            with patch("ctypes.windll.kernel32.GetUserDefaultUILanguage", return_value=lang_id):
                self.assertEqual(i18n.resolve(), expected)
                self.assertEqual(i18n.resolve("ko"), "ko")

    @unittest.skipUnless(sys.platform == "win32", "Windows CLI")
    def test_cli_language_flag_keeps_machine_output_and_saved_settings(self):
        import io
        from contextlib import redirect_stdout
        from dataclasses import asdict

        from perigauge.__main__ import main

        snapshot = Snapshot([Reading("Test", 77, True, source="标准 HID")])
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("perigauge.insights.home", return_value=Path(folder)),
            patch("perigauge.adapters.discover", return_value=snapshot),
        ):
            Options(language="ko").persist()
            for code, status in (
                ("en", "Charging"),
                ("ja", "充電中"),
                ("ko", "충전 중"),
                ("zh", "充电中"),
            ):
                with redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(["--lang", code, "--once"]), 0)
                    self.assertIn(status, output.getvalue())
                with redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(["--json", "--lang", code]), 0)
                    self.assertEqual(json.loads(output.getvalue()), asdict(snapshot))
            self.assertEqual(Options.load().language, "ko")

    def test_display_preserves_protocol_data(self):
        row = Reading("用户设备", 28, source="USB 协议", note="设备估算 · 71 / 255")
        for code in ("ja", "en", "ko"):
            i18n.use(code)
            local = i18n.present(row)
            self.assertEqual(local.name, row.name)
            self.assertIn("71 / 255", local.note)
            self.assertNotIn("设备估算", local.note)
            self.assertEqual(row.source, "USB 协议")

    @unittest.skipUnless(sys.platform == "win32", "Windows desktop")
    def test_switch_does_not_reset_the_dashboard(self):
        import tkinter as tk

        from perigauge import gui

        root = tk.Tk()
        root.withdraw()
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("perigauge.insights.home", return_value=Path(folder)),
            patch.object(gui.tray, "Tray"),
            patch.object(gui.Dashboard, "request"),
        ):
            Options(interval=600, language="zh").persist()
            app = gui.Dashboard(root)
            try:
                app.snapshot = Snapshot([Reading("Test", 55)])
                for code, label in (
                    ("en", "Devices"),
                    ("ja", "デバイス"),
                    ("ko", "기기"),
                    ("zh", "设备电量"),
                ):
                    app.change_language(code)
                    root.update_idletasks()
                    self.assertIn(label, app.tabs[app.tab]["text"])
                    self.assertEqual(Options.load().language, code)
                    self.assertEqual(app.options.interval, 600)
                    self.assertEqual(app.snapshot.rows[0].level, 55)
            finally:
                for token in root.tk.call("after", "info"):
                    root.tk.call("after", "cancel", token)
                app.quit()
