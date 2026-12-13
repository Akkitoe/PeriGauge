"""Tk integration with simulated ports, dedicated settings folder and no OS shortcuts."""

import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

if sys.platform != "win32":
    raise unittest.SkipTest("GUI requires Windows")

import tkinter as tk

from perigauge import gui, library
from perigauge.core import Reading, Snapshot
from perigauge.insights import Options


class PanelTests(unittest.TestCase):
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
