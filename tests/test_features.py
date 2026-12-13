import http.client
import json
import tempfile
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from perigauge import library
from perigauge.core import Reading
from perigauge.insights import Alerts, History, Options, estimate
from perigauge.local_api import Loopback


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.profile = library.read_profile(Path("community/example.json"))

    def test_decode(self):
        good = bytes.fromhex("07 A5 01 38 00 00 00 00")
        self.assertEqual(self.profile.decode(good), 56)
        self.assertEqual(replace(self.profile, maximum=200).decode(good), 28)
        for bad in (good[:-1], bytes(8), good[:3] + bytes([250]) + bytes(4), b"\7\1" + good[2:]):
            self.assertIsNone(self.profile.decode(bad))

    def test_reject_invalid(self):
        for change in (
            dict(kind="write"),
            dict(kind="command"),
            dict(usage="0001:0002"),
            dict(report=True),
            dict(offset=-1),
            dict(maximum=0),
            dict(offset=8),
            dict(version=2),
            dict(length=900),
            dict(prefix="A5FF01"),
            dict(model="../foo"),
        ):
            with self.assertRaises(ValueError):
                replace(self.profile, **change)

    def test_install_in_sandbox(self):
        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(library, "home", return_value=Path(td)),
        ):
            f = library.save(self.profile)
            self.assertEqual(library.installed(), [f])
            self.assertEqual(library.read_profile(f), self.profile)
            library.write_json(f, {"command": "test", "shell": True})
            with self.assertRaises(ValueError):
                library.read_profile(f)
            f.write_bytes(bytes(4097))
            with self.assertRaises(ValueError):
                library.read_profile(f)

    def test_all_submitted_profiles(self):
        seen = set()
        for path in Path("community").glob("*.json"):
            p = library.read_profile(path)
            self.assertNotIn(p.model, seen)
            seen.add(p.model)
            self.assertNotIn(
                p.model, json.loads(Path("perigauge/profiles/usb.json").read_text(encoding="utf8"))
            )


class StorageTests(unittest.TestCase):
    def test_retention_and_live_filtering(self):
        with tempfile.TemporaryDirectory() as folder:
            h = History(Path(folder))
            try:
                r = Reading("example", 75, key="x")
                now = int(time.time())
                h.record([r], now - 32 * 86400)
                h.record(
                    [r, replace(r, key="b", state="cached"), replace(r, key="c", level=None)], now
                )
                self.assertEqual(h.series("x", 900, now), [(now, 75, None)])
                self.assertFalse(h.series("b"))
                self.assertFalse(h.series("c"))
                h.erase()
                self.assertFalse(h.series("x"))
            finally:
                h.close()

    def test_estimation(self):
        run = [(0, 80, False), (600, 79, False), (1200, 78, False), (1800, 77, False)]
        self.assertEqual(estimate(run), 12.8)
        self.assertIsNone(estimate(run[:3]))
        for point in ((2000, 78, True), (6000, 76, False), (2000, 10, None), (1860, 81, None)):
            self.assertIsNone(estimate(run + [point]))
        self.assertIsNone(estimate([(n * 1000, 80, None) for n in range(5)]))

    def test_notifications(self):
        alerts = Alerts()
        low = Reading("x", 20, key="d")
        self.assertEqual(alerts.check([low], 20), [low])
        for row in [
            low,
            replace(low, level=19),
            replace(low, level=22),
            replace(low, state="cached", key="c"),
        ]:
            self.assertFalse(alerts.check([row], 20))
        self.assertFalse(alerts.check([replace(low, charging=True)], 20))
        self.assertEqual(alerts.check([low], 20), [low])
        self.assertFalse(alerts.check([low], 0))
        self.assertEqual(alerts.check([low], 21), [low])

    def test_high_threshold_rearms_at_full_without_charging_flag(self):
        for threshold in (97, 98, 99):
            with self.subTest(threshold=threshold):
                alerts = Alerts()
                low = Reading("example", threshold, key="device")
                events = [
                    bool(alerts.check([replace(low, level=n)], threshold))
                    for n in (95, 99, 95, 100, 95)
                ]
                self.assertEqual(events, [True, False, False, False, True])

    def test_legacy_ten_minute_interval_survives_reload(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("perigauge.insights.home", return_value=Path(folder)),
        ):
            opts = Options(20, False, 600)
            opts.persist()
            self.assertEqual(Options.load(), opts)

    def test_options(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("perigauge.insights.home", return_value=Path(folder)),
        ):
            self.assertFalse(Options.load().history)
            user = Options(10, True, 120)
            user.persist()
            self.assertEqual(Options.load(), user)
            Options(-1, True, 80).persist()
            self.assertEqual(Options.load(), Options())


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.api = Loopback()
        self.addCleanup(self.api.close)
        self.auth = {"Authorization": "Bearer " + self.api.token}

    def send(self, headers, path="/v1/batteries", method="GET"):
        client = http.client.HTTPConnection(self.api.host, timeout=3)
        try:
            client.request(method, path, headers=headers)
            response = client.getresponse()
            return response.status, response.read()
        finally:
            client.close()

    def test_restrict(self):
        self.assertEqual(self.api.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.send({})[0], 401)
        self.assertEqual(self.send({"Authorization": "Bearer invalid"})[0], 401)
        self.assertEqual(self.send(dict(self.auth, Origin="null"))[0], 403)
        self.assertEqual(self.send(dict(self.auth, Host="example.invalid"))[0], 403)
        self.assertEqual(self.send(self.auth, "/")[0], 404)
        self.assertNotEqual(self.send(self.auth, method="POST")[0], 200)

    def test_redaction(self):
        self.api.update(
            [
                Reading("private-label", 0, note="secret", key="id"),
                Reading("cached", 84, state="cached"),
            ],
            500,
        )
        code, body = self.send(self.auth)
        self.assertEqual(code, 200)
        self.assertNotIn(b"secret", body)
        self.assertNotIn(b"private", body)
        doc = json.loads(body)
        self.assertEqual(doc["updated"], 500)
        self.assertEqual([d["level"] for d in doc["devices"]], [0])
