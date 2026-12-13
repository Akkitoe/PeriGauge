"""Synthetic HID packets only. Do not open local devices in CI."""

import sys
import unittest
from dataclasses import replace
from unittest.mock import patch

if sys.platform != "win32":
    raise unittest.SkipTest("Windows bindings")

from perigauge import adapters, library, tray
from perigauge import native as io
from perigauge import protocols as p
from perigauge.wizard import candidates


def endpoint():
    return io.Port(
        "hid#vid_ffff&pid_eeee&mi_03#sample",
        "A",
        65535,
        0xEEEE,
        "Sample",
        0xFF21,
        1,
        0,
        0,
        8,
        (set(), set(), {7}),
        (),
    )


class WindowsTests(unittest.TestCase):
    def test_shortcut_icon_loads_at_small_and_large_sizes(self):
        import ctypes as c
        from pathlib import Path

        path = Path(tray.__file__).with_name("perigauge.ico")
        loader = c.windll.user32.LoadImageW
        loader.restype = c.c_void_p
        for size in (16, 20, 32, 48, 256):
            handle = loader(None, str(path), 1, size, size, 0x10)
            self.assertTrue(handle)
            tray.destroy_icon(handle)

    def test_tray_icon_fits_system_small_icon_slot(self):
        # Inspect the actual Windows HICON, including a 125% taskbar slot.
        import ctypes as c

        class Info(c.Structure):
            _fields_ = [
                ("icon", c.c_int),
                ("x", c.c_uint),
                ("y", c.c_uint),
                ("mask", c.c_void_p),
                ("color", c.c_void_p),
            ]

        ui = c.windll.user32
        gdi = c.windll.gdi32
        with patch.object(tray.ui, "GetSystemMetrics", return_value=20):
            handle = tray.icon(100, False)
        info = Info()
        try:
            self.assertTrue(ui.GetIconInfo(c.c_void_p(handle), c.byref(info)))
            bitmap = (c.c_int * 8)()
            self.assertTrue(gdi.GetObjectW(c.c_void_p(info.color), c.sizeof(bitmap), bitmap))
            self.assertEqual(bitmap[1:3], [20, 20])
        finally:
            for obj in (info.mask, info.color):
                if obj:
                    gdi.DeleteObject(c.c_void_p(obj))
            tray.destroy_icon(handle)

    def test_usb_collection_without_interface_is_selectable(self):
        for suffix in ("", "&Col02", "&MI_00", "&mi_03&col0A"):
            with self.subTest(suffix=suffix):
                path = rf"\\?\HID#VID_FFFF&PID_EEEE{suffix}#sample"
                self.assertEqual(len(candidates([replace(endpoint(), path=path)])), 1)

    def test_usb_rejects_invalid_interface_or_wrong_product(self):
        for part in ("pid_eeee&mi_bad", "pid_eeee&col02&other", "pid_eeef&col02", "pid_eeee0"):
            with self.subTest(part=part):
                self.assertFalse(replace(endpoint(), path=f"hid#vid_ffff&{part}#id").usb)

    def test_input_skips_unrelated_and_invalid_reports_until_valid_zero(self):
        d = replace(endpoint(), input_len=3, reports=({1, 7}, set(), set()))
        profile = library.Profile("Example", "FFFF:EEEE", "FF21:0001", "input", 3, 7, 2, 100, "A5")
        packets = [b"\x01\xa5\x50", b"\x07\x00\x50", b"\x07\xa5\xff", b"\x07\xa5\x00"]
        with patch.object(io, "Stream") as stream:
            stream.return_value.__enter__.return_value.read.side_effect = packets
            self.assertEqual([r.level for r in adapters.probe(profile, [d])], [0])

    def test_input_uses_one_deadline_even_on_busy_stream(self):
        d = replace(endpoint(), input_len=3, reports=({1, 7}, set(), set()))
        profile = library.Profile("Example", "FFFF:EEEE", "FF21:0001", "input", 3, 7, 2)
        now = 0.0

        def read(ms):
            nonlocal now
            now += min(ms, 400) / 1000
            return b"\x01\x00\x01" if now < 1 else b"\x07\x00\x42"

        with patch.object(io, "Stream") as stream, patch("time.monotonic", lambda: now):
            stream.return_value.__enter__.return_value.read.side_effect = read
            self.assertEqual(adapters.probe(profile, [d]), [])
            self.assertAlmostEqual(now, 0.9, delta=0.002)

    def test_empty_input_ends_scan(self):
        d = replace(endpoint(), input_len=3, reports=({7}, set(), set()))
        profile = library.Profile("Example", "FFFF:EEEE", "FF21:0001", "input", 3, 7, 2)
        with patch.object(io, "Stream") as stream:
            stream.return_value.__enter__.return_value.read.side_effect = [b"", b"\x07\x01\x42"]
            self.assertEqual(adapters.probe(profile, [d]), [])

    def test_standard(self):
        f = io.Field(6, 32, 0, 2, 8, -100, 100)
        self.assertEqual(f.scale(206), 25)
        self.assertIsNone(f.scale(101))
        self.assertIsNone(replace(f, lower=100).scale(100))
        d = replace(endpoint(), fields=((2, f),))
        with (
            patch.object(io, "descriptor") as desc,
            patch.object(io, "fetch", return_value=bytes([2, 206])),
            patch.object(io, "value_of") as value,
        ):
            desc.return_value.__enter__.return_value = (None, None)

            def sample(*args):
                args[4]._obj.value = 206
                return io.OK

            value.side_effect = sample
            self.assertEqual(io.standard([d]), 25)

    def test_profile_only_declared_fields(self):
        d = endpoint()
        self.assertEqual(len(candidates([d])), 1)
        self.assertEqual(candidates([replace(d, usage_page=1)]), [])
        profile = library.Profile(
            "Example", "FFFF:EEEE", "FF21:0001", "feature", 8, 7, 3, 100, "A501"
        )
        self.assertFalse(profile.matches(replace(d, path="hid#bluetooth#id")))
        with (
            patch.object(io, "exclusive"),
            patch.object(io, "descriptor") as desc,
            patch.object(io, "fetch", return_value=bytes.fromhex("07 A5 01 38 00 00 00 00")),
            patch.object(io, "send") as send,
        ):
            desc.return_value.__enter__.return_value = (None, None)
            self.assertEqual(adapters.probe(profile, [d])[0].level, 56)
            with self.assertRaises(ValueError):
                adapters.probe(profile, [d, d])
            send.assert_not_called()

    def test_standard_only(self):
        with (
            patch.object(io, "ports", return_value=[endpoint()]),
            patch.object(io, "bluetooth_records", return_value=[]),
            patch.object(library, "installed") as installed,
        ):
            self.assertEqual(adapters.discover(True).rows[0].state, "unsupported")
            installed.assert_not_called()

    def test_feature_checksum(self):
        frame = bytearray(p.razer_frame(31, 128))
        frame[1] = 2
        frame[10] = 100
        frame[89] ^= 100
        self.assertEqual(p.razer_result(frame, 31, 128), 100)
        for ix in (0, 1, 2, 3, 6, 7, 8, 9, 10, 89, 90):
            bad = frame.copy()
            bad[ix] ^= 1
            self.assertIsNone(p.razer_result(bad, 31, 128))
        with self.assertRaises(ValueError):
            p.razer_frame(31, 99)

    def test_headset(self):
        spec = p.CATALOG["35BB:A00B"]
        d = replace(
            endpoint(),
            path="hid#vid_35bb&pid_a00b&mi_03&col03#sample",
            vid=0x35BB,
            pid=0xA00B,
            usage_page=0xFF02,
            usage=2,
            input_len=64,
            output_len=64,
            reports=({208}, {208}, set()),
        )
        req = p.build(d, spec)
        self.assertEqual(req[:5], bytes.fromhex("d0 35 bb 01 00"))
        self.assertIsNone(p.build(replace(d, reports=({208}, {237}, set())), spec))
        raw = bytearray.fromhex("D0 35 BB 0A 00 01 40 01 01 00 03").ljust(64, b"\0")
        hit = p.unpack(spec, raw, req)
        self.assertEqual((hit.level, hit.charging), (64, True))
        for i, x in [(3, 66), (4, 1), (5, 0), (6, 250), (7, 3)]:
            bad = raw.copy()
            bad[i] = x
            self.assertIsNone(p.unpack(spec, bad, req))
        self.assertIsNone(p.unpack(spec, req, req))
        self.assertIsNone(p.unpack(spec, raw[:-1], req))

    def test_tlv(self):
        packet = bytearray(p.dark_packet(b"\1\1\x31"))
        self.assertEqual(p.dark_level(packet), 49)
        packet[12] ^= 2
        self.assertIsNone(p.dark_level(packet))
        self.assertIsNone(p.dark_level(p.dark_packet(b"\1\2\x31")))

    def test_hidpp(self):
        self.assertEqual(p.hidpp_result(1, 4097, b"\x0e\x74\0").value, "3.70 V")
        self.assertIsNone(p.hidpp_result(2, 4100, b"\0\4\0\0").level)
        self.assertEqual(p.hidpp_result(1, 4096, b"\x41\0\1").level, 65)
        self.assertIsNone(p.hidpp_result(1, 4096, b"\xff\0\1"))

    def test_receiver_shapes(self):
        for code, request, response, level in [
            ("373B:1216", "08 7d", "08 72 02 00 00 07 01 32", 50),
            ("3554:FB3E", "08 04", "08 04 00 00 00 00 40 01", 64),
            ("320F:5055", "04 00", "04 00 00 1a 00 00 00 00 20 00", 32),
            ("0B05:1A18", "00 12", "00 12 07 00 00 31 00 00 00 00 00", 49),
        ]:
            size = {"08 7d": 64, "08 04": 17, "04 00": 10, "00 12": 65}[request]
            self.assertEqual(
                p.unpack(
                    p.CATALOG[code],
                    bytes.fromhex(response).ljust(size, b"\0"),
                    bytes.fromhex(request),
                ).level,
                level,
            )

    def test_conflicting_receivers(self):
        self.assertFalse(replace(endpoint(), path="hid#bthle#id").usb)
        self.assertFalse(replace(endpoint(), vid=123).usb)
        with self.assertRaises(ValueError):
            p.unique([1, 2])

    def test_catalogue(self):
        self.assertEqual(len(p.CATALOG), 136)
        self.assertEqual(
            {x["family"] for x in p.CATALOG.values()},
            {"mouseenc", "hecate", "nano", "hidpp", "darkrim", "razer", "weisheng", "rog"},
        )
