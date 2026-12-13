import json
import unittest
from types import SimpleNamespace as NS

from perigauge.core import Adapter, Reading, diagnostic, group_devices, read_group, scan


def device(group="private-token", pid=2):
    return NS(
        group=group,
        path="secret-device-path",
        product="Private device",
        vid=1,
        pid=pid,
        usage_page=0xFF00,
        usage=1,
        input_len=8,
        output_len=4,
        feature_len=0,
    )


class DiscoveryTests(unittest.TestCase):
    def test_identical_receivers_are_distinct(self):
        groups = group_devices([device(), device(), device("other"), device(pid=3)])
        self.assertEqual([len(g) for g in groups], [2, 1, 1])

    def test_unknown_does_not_call_reader(self):
        calls = []
        row = read_group([device()], [Adapter("never", lambda g: False, calls.append)])[0]
        self.assertEqual(row.state, "unsupported")
        self.assertEqual(calls, [])

    def test_first_success_and_real_zero(self):
        used = []
        adapters = [
            Adapter("generic", lambda g: True, lambda g: [Reading("mouse", 0)]),
            Adapter("custom", lambda g: True, used.append),
        ]
        row = read_group([device()], adapters)[0]
        self.assertEqual((row.display, row.source, used), ("0%", "generic", []))

    def test_fallback_and_multislot(self):
        def broken(_):
            raise OSError("private-token")

        rows = read_group(
            [device()],
            [
                Adapter("first", lambda g: True, broken),
                Adapter(
                    "second",
                    lambda g: True,
                    lambda g: [Reading("A", 20), Reading("B", value="3.70 V")],
                ),
            ],
        )
        self.assertEqual([r.display for r in rows], ["20%", "3.70 V"])
        self.assertIsNone(rows[1].level)

    def test_failure_isolation_no_stale_readings(self):
        def read(group):
            if group[0].pid == 3:
                raise RuntimeError("private-token")
            return [Reading("keyboard", 80)]

        snapshot = scan(
            lambda: [device(pid=3), device()], list, [Adapter("x", lambda g: True, read)]
        )
        self.assertEqual([x.state for x in snapshot.rows], ["unavailable", "live"])
        self.assertNotIn("private-token", str(snapshot))
        self.assertIsNone(snapshot.rows[0].level)

    def test_no_devices(self):
        self.assertEqual(scan(list, list, []).rows, [])

    def test_invalid_values(self):
        for value in (-1, 101, True, 1.5):
            with self.assertRaises(ValueError):
                Reading("x", value)

    def test_bluetooth_cache_dedup(self):
        def node(group, level, stamp):
            return NS(name="x", group=group, battery=level, timestamp=stamp, has_property=True)

        def nodes():
            return [
                node("one", 1, 2),
                node("one", 87, 12),
                node("two", 0, None),
                node("three", 56, None),
            ]

        s = scan(
            lambda: [device("three")],
            nodes,
            [Adapter("hid", lambda g: True, lambda g: [Reading("x", 20)])],
        )
        self.assertEqual(
            [(r.level, r.state) for r in s.rows], [(20, "live"), (87, "cached"), (None, "cached")]
        )

    def test_discovery_errors(self):
        def fail():
            raise RuntimeError("private-token")

        s = scan(fail, fail, [])
        self.assertEqual(len(s.warnings), 2)
        self.assertNotIn("private-token", str(s))

    def test_diagnostics_allowlist(self):
        doc = diagnostic([device()])
        self.assertEqual(
            doc,
            {
                "schema": 1,
                "devices": [
                    {
                        "vid_pid": "0001:0002",
                        "interfaces": [
                            {"usage": "FF00:0001", "input": 8, "output": 4, "feature": 0}
                        ],
                    }
                ],
            },
        )
        self.assertNotIn("private", json.dumps(doc).lower())
