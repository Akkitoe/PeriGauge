"""Tk integration with simulated ports, dedicated settings folder and no OS shortcuts."""

import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

if sys.platform != "win32":
    raise unittest.SkipTest("GUI requires Windows")

import tkinter as tk
from tkinter import font

from perigauge import gui, library
from perigauge.core import Reading, Snapshot
from perigauge.insights import Options


class PanelTests(unittest.TestCase):
    def tearDown(self):
        # Finalize Tk variables here, before the next test starts a worker thread.
        import gc

        gc.collect()

    def test_header_has_partial_coverage_on_both_diagonals(self):
        from perigauge.design import masthead

        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        canvas = tk.Canvas(root)
        for width, height in ((846, 130), (670, 142)):
            masthead(canvas, width, height)
            items = [i for i in canvas.find_all() if canvas.type(i) == "image"]
            self.assertTrue(items, "No antialiased artwork")
            image = canvas.itemcget(items[0], "image")
            for start, end in ((0.41, 0.56), (0.88, 1)):
                colors = {
                    root.tk.call(image, "get", x, height // 2)
                    for x in range(int(start * width), int(end * width))
                }
                self.assertGreater(len(colors), 2)

    def test_headset_mixed_script_weights_and_fit(self):
        from perigauge.design import DISPLAY, FONT, MONO, setup
        from perigauge.readout import Readout

        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        canvas = Readout(root, setup(root), lambda _: None)
        for text, family, tag in [
            ("EDIFIER W820NB 双金标版 HANDS-FREE AG", DISPLAY, "name"),
            ("Windows 蓝牙  /  系统记录", MONO, "metadata"),
        ]:
            canvas.line_text(4, 30, text, family, 28, limit=470, tag=tag)
            items = canvas.find_withtag(tag)
            self.assertEqual("".join(canvas.itemcget(i, "text") for i in items), text)
            self.assertLessEqual(canvas.bbox(tag)[2], 476)
            item = next(
                i
                for i in items
                if "双" in canvas.itemcget(i, "text") or "蓝" in canvas.itemcget(i, "text")
            )
            face = font.nametofont(canvas.itemcget(item, "font"), root=root)
            self.assertIn(face.cget("family"), (FONT, "Noto Sans SC Black"))
            if tag == "name":
                self.assertEqual(face.cget("weight"), "bold")

    def test_live_count_changes_layout_without_moving_controls(self):
        root = tk.Tk()
        root.attributes("-alpha", 0)
        with (
            patch.object(gui.Options, "load", return_value=Options()),
            patch.object(gui.tray, "Tray"),
            patch.object(gui.Dashboard, "request"),
        ):
            app = gui.Dashboard(root)
            try:
                root.update_idletasks()
                canvas = app.canvas
                footer = app.refresh.winfo_rooty()
                for count in (1, 2, 3, 4, 7, 1, 0):
                    with self.subTest(count=count):
                        rows = [Reading("Sample device", 28) for _ in range(count)]
                        app.snapshot = Snapshot(rows + [Reading("Cache", 92, state="cached")])
                        app.render()
                        root.update_idletasks()
                        self.assertEqual(len(canvas.find_withtag("percentage")), count)
                        self.assertEqual(app.refresh.winfo_rooty(), footer)
                        self.assertEqual(canvas.yview()[1] < 1, count > 4)
                        if count == 1:
                            # Short runner displays cap the hero by height. Check both
                            # the available space and its emphasis over the two-row view.
                            x1, _, x2, _ = canvas.bbox("percentage")
                            hero_width = x2 - x1
                            minimum = min(canvas.winfo_width() * 0.5, canvas.winfo_height() * 0.7)
                            self.assertGreater(hero_width, minimum)
                            self.assertGreaterEqual(x1, 0)
                            self.assertLessEqual(x2, canvas.winfo_width())
                        if count == 2:
                            first, _ = canvas.find_withtag("percentage")
                            x1, _, x2, _ = canvas.bbox(first)
                            self.assertGreater(hero_width, 1.5 * (x2 - x1))
                        if count > 4:
                            canvas.yview_moveto(1)
                            self.assertGreater(canvas.yview()[0], 0)
                        else:
                            self.assertEqual(canvas.yview()[0], 0)
                for pct in (0, 9, 100):
                    app.snapshot = Snapshot([Reading("Long name " * 25, pct)])
                    app.render()
                    root.update_idletasks()
                    for tag in ("percentage", "name"):
                        left, _, right, _ = canvas.bbox(tag)
                        self.assertGreaterEqual(left, 0)
                        self.assertLessEqual(right, canvas.winfo_width())
            finally:
                for token in root.tk.call("after", "info"):
                    root.tk.call("after", "cancel", token)
                app.quit()

    def test_readout_status_respects_settings_and_unknown_levels(self):
        from perigauge.readout import status

        self.assertEqual(status(Reading("x", 28), 30)[0], "低电量")
        self.assertEqual(status(Reading("x", 0), 0)[0], "已连接")
        self.assertEqual(status(Reading("x", 12, True), 20)[0], "充电中")
        self.assertEqual(status(Reading("x", 8, state="cached"), 20)[0], "蓝牙记录")
        self.assertEqual(status(Reading("x", state="unavailable"), 20)[0], "暂无回复")
        self.assertEqual(status(Reading("x", value="3.70 V"), 20)[0], "已连接")

    def test_first_window_is_dpi_aware(self):
        # Windows fixes DPI awareness when the first HWND is created.
        program = """
from unittest.mock import patch
from ctypes import windll
from perigauge import gui

def inspect(root, *_):
    root.withdraw()
    print(windll.user32.IsProcessDPIAware())
    root.after_idle(root.destroy)

with patch.object(gui, 'Dashboard', inspect), patch.object(gui.tray, 'activate_existing', return_value=False):
    gui.run()
"""
        output = subprocess.check_output([sys.executable, "-c", program], timeout=12)
        self.assertEqual(output.strip(), b"1")

    def test_larger_fonts_get_room_and_chart_stays_centered(self):
        root = tk.Tk()
        root.withdraw()
        previous = root.tk.call("tk", "scaling")
        root.tk.call("tk", "scaling", 2.0)  # 144 DPI
        with (
            patch.object(gui.Options, "load", return_value=Options()),
            patch.object(gui.tray, "Tray"),
            patch.object(gui.Dashboard, "request"),
            patch("perigauge.native.ports", return_value=[]),
            patch.object(library, "installed", return_value=[]),
        ):
            app = gui.Dashboard(root)
            try:
                app.show_insights()
                app.show_wizard()
                root.update_idletasks()
                self.assertGreaterEqual(root.minsize()[0], min(1050, root.winfo_screenwidth() - 80))
                for win in (app.wizard.win, app.insights.win):
                    self.assertGreaterEqual(
                        win.winfo_width(), min(1000, root.winfo_screenwidth() - 80)
                    )
                graph = app.insights.graph
                x, y = graph.coords(graph.find_all()[0])
                self.assertAlmostEqual(x, graph.winfo_width() / 2, delta=2)
                self.assertAlmostEqual(y, graph.winfo_height() / 2, delta=2)
            finally:
                # Tk 8.6 shares queued callbacks with the next root on this thread.
                for token in root.tk.call("after", "info"):
                    root.tk.call("after", "cancel", token)
                root.tk.call("tk", "scaling", previous)
                app.quit()

    def pump(self, condition):
        limit = time.monotonic() + 5
        while condition() and time.monotonic() < limit:
            self.root.update()
            time.sleep(0.01)
        self.root.update()
        self.assertFalse(condition())
        self.assertEqual([], self.errors)

    def test_wizard_alerts_and_chart(self):
        self.errors = []
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.report_callback_exception = lambda kind, error, trace: self.errors.append(
            str(error)
        )
        sample = Reading("Sample", 55, key="simulated")
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("perigauge.library.home", return_value=Path(folder)),
            patch("perigauge.insights.home", return_value=Path(folder)),
            patch("perigauge.gui.tray.startup_path", return_value=Path(folder) / "skip.lnk"),
            patch("perigauge.gui.tray.Tray"),
            patch("perigauge.gui.discover", return_value=Snapshot(rows=[sample])),
            patch("perigauge.native.ports", return_value=[]),
            patch("perigauge.adapters.probe", return_value=[sample]),
            patch("tkinter.messagebox.askyesno", return_value=True),
        ):
            app = gui.Dashboard(self.root)
            try:
                self.pump(lambda: app.busy)
                app.show_wizard()
                w = app.wizard
                self.pump(lambda: w.running)
                w.load(Path("community/example.json"))
                w.install()
                self.assertFalse(library.installed())
                w.test()
                self.pump(lambda: w.running)
                self.assertTrue(w.verified)
                w.install()
                self.pump(lambda: app.busy)
                self.assertEqual(len(library.installed()), 1)
                w.catalog.current(0)
                w.remove()
                self.pump(lambda: app.busy)
                self.assertFalse(library.installed())
                app.show_insights()
                chart = app.insights
                chart.limit.set("60")
                chart.save_history.set(True)
                with patch("perigauge.panels.popup") as popup:
                    chart.apply()
                    self.pump(lambda: app.busy)
                    app.request()
                    self.pump(lambda: app.busy)
                    popup.assert_called_once()
                self.assertTrue(Options.load().history)
                self.assertTrue(app.history.series(sample.key))
                self.assertTrue(chart.graph.find_all())
                chart.clear()
                self.assertFalse(app.history.series(sample.key))
                chart.api()
                self.assertTrue(app.api)
                chart.api()
                self.assertIsNone(app.api)
            finally:
                app.quit()
