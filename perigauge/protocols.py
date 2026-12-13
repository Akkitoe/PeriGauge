"""Battery-only wire formats. No user-provided output packets."""

from __future__ import annotations

import binascii
import json
import time
from contextlib import ExitStack
from functools import reduce
from operator import xor
from pathlib import Path

from . import native as io
from .core import Reading, model_id

CATALOG = json.loads(Path(__file__).with_name("profiles").joinpath("usb.json").read_text("utf8"))


def unique(options):
    items = list(options)
    if len(items) != 1:
        raise ValueError("Missing or ambiguous endpoint")
    return items[0]


def charging(flag):
    return bool(flag) if flag in (0, 1) else None


def razer_frame(transaction, op):
    if op not in {128, 132}:
        raise ValueError("not a battery request")
    header = bytes((0, 0, transaction, 0, 0, 0, 2, 7, op))
    return header + bytes(80) + bytes((op ^ 5, 0))


def razer_result(data, transaction, op):
    request = razer_frame(transaction, op)
    if len(data) != 91 or data[:2] != b"\0\2" or data[2:10] != request[2:10]:
        return None
    if data[-1] or reduce(xor, data[3:90]):
        return None
    return data[10]


def query_razer(ports, model):
    candidates = [
        p
        for p in ports
        if p.feature_len == 91
        and (
            p.reports[2] == {0}
            or (
                not p.reports[2]
                and p.pid == 0x009C
                and (p.usage_page, p.usage) == (1, 2)
                and "&mi_00#" in p.path.lower()
            )
        )
    ]
    if len(candidates) > 1 and ports[0].pid >= 0x200:
        mi = 3 if ports[0].pid in (0x258, 0x271, 0x290, 0x292, 0x2B9, 0x2BA, 0x2D7) else 2
        candidates = [p for p in candidates if f"&mi_{mi:02x}" in p.path.lower()]
    port = unique(candidates)
    tx = model["transaction"]
    with io.descriptor(port.path) as (h, _):

        def ask(op):
            io.transact(h, razer_frame(tx, op))
            for delay in (0.07, 0.12, 0.18):
                time.sleep(delay)
                result = razer_result(io.fetch(h, 2, 0, 91), tx, op)
                if result is not None:
                    return result
            return None

        raw = ask(128)
        if raw is None:
            return []
        power = None
        if model["charge"]:
            try:
                power = charging(ask(132))
            except OSError:
                pass
    return [Reading(model["label"], round(raw * 100 / 255), power, note=f"设备估算 · {raw} / 255")]


def dark_packet(payload):
    body = bytes.fromhex("FE 00 10 00 02 00 00") + len(payload).to_bytes(2, "little") + payload
    return (b"\0" + body + binascii.crc_hqx(body, 65535).to_bytes(2, "big")).ljust(65, b"\0")


def dark_level(raw):
    if len(raw) != 65 or raw[:5] != b"\0\xfe\0\x10\0" or raw[5] not in (2, 3):
        return None
    end = 10 + int.from_bytes(raw[8:10], "little")
    if end > 63 or binascii.crc_hqx(raw[1:end], 65535) != int.from_bytes(raw[end : end + 2], "big"):
        return None
    pos = 10
    value = None
    while pos + 2 <= end:
        tag, size = raw[pos : pos + 2]
        pos += 2
        if tag == 1 and size and pos < end and raw[pos] <= 100:
            value = raw[pos]
        pos += size
    return value if pos == end else None


def build(port, spec, check=False):
    family = spec["family"]
    match family:
        case "hecate":
            wired = port.pid == 0xA211
            selector = "&mi_03&col02#" if wired else "&mi_03&col03#"
            if selector not in port.path.lower() or (port.usage_page, port.usage) != (0xFF02, 2):
                return
            data = bytes([224 if wired else 208, 53, 187, 1]) + bytes(60)
        case "nano":
            if port.usage_page != 0xFF05:
                return
            data = bytes.fromhex("08 7D 72 02 00 01 07 01") + bytes(56)
        case "darkrim":
            if (port.usage_page, port.usage) != (0xFF02, 2):
                return
            data = dark_packet(b"\1\0")
        case "rog":
            if f"&mi_{spec['mi']:02x}" not in port.path.lower():
                return
            data = b"\0\x12\x07" + bytes(62)
        case "mouseenc":
            if port.usage_page < 0xFF00:
                return
            head = bytes([spec["rid"], 3 if check else 4])
            data = head + bytes(14) + bytes([(85 - sum(head)) % 256])
        case "weisheng":
            if port.usage_page < 0xFF00:
                return
            data = bytes.fromhex("04 00 00 1a 06 00 00 00")
        case _:
            return
    if len(data) != port.output_len or data[0] not in port.reports[1]:
        return
    if family == "weisheng":
        if port.input_len < 10:
            return
    elif port.input_len != len(data):
        return
    if data[0] in port.reports[0]:
        return data


def unpack(spec, raw, request):
    if raw == request or not raw or raw[0] != request[0]:
        return
    name = spec["label"]
    match spec["family"]:
        case "hecate":
            if (
                len(raw) == 64
                and raw[1:3] == b"\x35\xbb"
                and 7 <= raw[3] <= 60
                and raw[4:6] == b"\0\1"
                and raw[6] <= 100
                and raw[7] < 2
            ):
                version = ".".join(str(v) for v in raw[8:11])
                return Reading(name, raw[6], bool(raw[7]), note="固件 " + version)
        case "nano":
            if len(raw) == 64 and raw[1] == 114 and raw[5] == 7 and raw[7] <= 100:
                return Reading(name, raw[7])
        case "darkrim":
            pct = dark_level(raw)
            if pct is not None:
                return Reading(name, pct)
        case "rog":
            if len(raw) != 65 or raw[1:3] != b"\x12\x07":
                return
            n = raw[7 if "Carry" in name else 5]
            if spec["coarse"]:
                if n <= 4:
                    return Reading(
                        name,
                        charging=charging(raw[10]),
                        value=("低", "低", "中", "高", "高")[n] + "档",
                    )
            elif n <= 100:
                return Reading(name, n, charging(raw[10]))
        case "weisheng":
            if len(raw) >= 10 and raw[3] == 26 and raw[8] <= 100:
                return Reading(name, raw[8], charging(raw[9]))
        case "mouseenc":
            if len(raw) != 17 or raw[1] != request[1] or raw[2]:
                return
            if request[1] == 3:
                return bool(raw[6])
            if raw[6] <= 100:
                mv = int.from_bytes(raw[8:10], "big")
                return Reading(
                    name, raw[6], charging(raw[7]), note=f"{mv} mV" if 2500 <= mv <= 5000 else ""
                )


def query_stream(ports, spec):
    port, request = unique((p, data) for p in ports if (data := build(p, spec)))
    with io.Stream(port) as channel:

        def exchange(packet):
            channel.write(packet)
            until = time.monotonic() + 0.85
            while (left := until - time.monotonic()) > 0:
                raw = channel.read(max(1, int(left * 1000)))
                if not raw:
                    break
                result = unpack(spec, raw, packet)
                if result is not None:
                    return result
            return None

        if spec["family"] == "mouseenc" and not exchange(build(port, spec, True)):
            return []
        reading = exchange(request)
        return [reading] if reading else []


def hidpp_result(slot, feature, payload):
    title = f"Logitech · 插槽 {slot}"
    if len(payload) < 3:
        return
    x, y, z = payload[:3]
    pct = flag = None
    text = ""
    if feature in (0x1000, 0x1004):
        if x > 100:
            return
        if feature == 0x1004:
            if y not in (0, 1, 2, 4, 8) or len(payload) < 4:
                return
            if not x and y:
                text = {1: "极低", 2: "低档", 4: "中档", 8: "高档"}[y]
            else:
                pct = x
        elif x:
            pct = x
        flag = (z in (1, 2, 4)) if z <= 4 else None
    elif feature == 0x1001 and 1000 <= x * 256 + y <= 6000:
        text = f"{(x * 256 + y) / 1000:.2f} V"
    elif feature == 13 and x <= 100 and (z >> 4) in (3, 5, 9):
        pct, flag = x, (z >> 4) == 5
    elif feature == 7:
        text = {1: "极低", 3: "低档", 5: "中档", 7: "高档"}.get(x, "")
    if text or pct is not None:
        return Reading(title, pct, flag, text, key=str(slot), note=f"HID++ {feature:04X}")


def query_logitech(ports, spec):
    endpoints = [p for p in ports if p.usage_page == 0xFF00]
    tx = unique(p for p in endpoints if 7 <= p.output_len <= 65 and 16 in p.reports[1])
    with ExitStack() as resources:
        channels = [
            resources.enter_context(io.Stream(p))
            for p in endpoints
            if 7 <= p.input_len <= 65 and p.reports[0].intersection({16, 17})
        ]
        if not channels:
            return []
        out = io.Stream(tx)

        def poll(slot):
            limit = time.monotonic() + 1.85

            def ask(register, fn, feature=0):
                if time.monotonic() >= limit:
                    return b""
                head = bytes([16, slot, register, fn])
                out.write((head + feature.to_bytes(2, "big")).ljust(tx.output_len, b"\0"))
                stop = min(time.monotonic() + 0.28, limit)
                while time.monotonic() < stop:
                    for ch in channels:
                        packet = ch.read(18)
                        if len(packet) < 7 or packet[0] not in (16, 17) or packet[1] != slot:
                            continue
                        if packet[2] in (143, 255) and packet[3:5] == head[2:]:
                            return b""
                        if packet[2:4] == head[2:]:
                            return packet[4:]
                return b""

            for code in (4100, 4096, 4097, 13, 7):
                if code < 256:
                    reply = ask(129, code)
                else:
                    index = ask(0, 11, code)
                    if not index or not 1 <= index[0] < 128:
                        continue
                    reply = ask(index[0], 27 if code == 4100 else 11)
                row = hidpp_result(slot, code, reply)
                if row:
                    return row
            return None

        return [r for n in range(1, spec["slots"] + 1) if (r := poll(n))]


def query(group):
    ports = [p for p in group if p.usb]
    match = CATALOG[model_id(ports[0])]
    with io.exclusive(ports[0]):
        reader = {"razer": query_razer, "hidpp": query_logitech}.get(match["family"], query_stream)
        return reader(ports, match)
