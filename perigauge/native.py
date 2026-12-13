"""Windows x64 transport. CfgMgr32 inventory, HID descriptor fields and bounded I/O."""

from __future__ import annotations

import ctypes as c
import hashlib
import re
import struct
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from types import SimpleNamespace

P, U, W = c.c_void_p, c.c_uint32, c.c_wchar_p
cfg, hid, kernel = [c.WinDLL(x, use_last_error=True) for x in ("cfgmgr32", "hid", "kernel32")]


def bind(lib, name, result, *arguments):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, arguments
    return fn


locate = bind(cfg, "CM_Locate_DevNodeW", U, P, W, U)
prop = bind(cfg, "CM_Get_DevNode_PropertyW", U, U, P, P, P, P, U)
ids_size = bind(cfg, "CM_Get_Device_ID_List_SizeW", U, P, W, U)
ids_fill = bind(cfg, "CM_Get_Device_ID_ListW", U, W, P, U, U)
paths_size = bind(cfg, "CM_Get_Device_Interface_List_SizeW", U, P, P, W, U)
paths_fill = bind(cfg, "CM_Get_Device_Interface_ListW", U, P, W, P, U, U)
open_file = bind(kernel, "CreateFileW", P, W, U, U, P, U, U, P)
close = bind(kernel, "CloseHandle", c.c_int, P)
mutex = bind(kernel, "CreateMutexW", P, P, U, W)
release = bind(kernel, "ReleaseMutex", U, P)
event = bind(kernel, "CreateEventW", P, P, U, U, W)
wait = bind(kernel, "WaitForSingleObject", U, P, U)
cancel = bind(kernel, "CancelIoEx", U, P, P)
finish = bind(kernel, "GetOverlappedResult", U, P, P, P, U)
receive = bind(kernel, "ReadFile", U, P, P, U, P, P)
send = bind(kernel, "WriteFile", U, P, P, U, P, P)
get_meta = bind(hid, "HidD_GetPreparsedData", c.c_ubyte, P, P)
free_meta = bind(hid, "HidD_FreePreparsedData", c.c_ubyte, P)
get_caps = bind(hid, "HidP_GetCaps", U, P, P)
cap_arrays = [bind(hid, "HidP_Get" + kind + "Caps", U, U, P, P, P) for kind in ("Button", "Value")]
value_of = bind(hid, "HidP_GetUsageValue", U, U, c.c_ushort, c.c_ushort, c.c_ushort, P, P, P, U)
attributes = bind(hid, "HidD_GetAttributes", c.c_ubyte, P, P)
product = bind(hid, "HidD_GetProductString", c.c_ubyte, P, P, U)
feature = bind(hid, "HidD_GetFeature", c.c_ubyte, P, P, U)
input_report = bind(hid, "HidD_GetInputReport", c.c_ubyte, P, P, U)
set_feature = bind(hid, "HidD_SetFeature", c.c_ubyte, P, P, U)

HID_CLASS = uuid.UUID("4d1e55b2-f16f-11cf-88cb-001111000030").bytes_le
CONTAINER = "8c7ed206-3f8a-4827-b3ab-ae9e1faefc6c"
BATTERY = "104ea319-6ee2-4701-bd47-8ddbf425bbe5"
LABEL = "a45c254e-df1c-4efd-8020-67d146a850e0"
OK = 0x110000
BATTERY_FIELDS = ((6, 32), (13, 59), (133, 100), (133, 101))


def inventory(bluetooth=False):
    # Restart when a new node arrives between sizing and filling MULTI_SZ.
    for _ in range(3):
        size = U()
        err = (
            ids_size(c.byref(size), None, 0x100)
            if bluetooth
            else paths_size(c.byref(size), HID_CLASS, None, 0)
        )
        if err:
            raise OSError(f"CM inventory size: {err}")
        buf = c.create_unicode_buffer(size.value + 1)
        err = (
            ids_fill(None, buf, len(buf), 0x100)
            if bluetooth
            else paths_fill(HID_CLASS, None, buf, len(buf), 0)
        )
        if err == 26:
            continue
        if err:
            raise OSError(f"CM inventory: {err}")
        return [x for x in buf[:].split("\0") if x]
    raise OSError("Device list changed")


class Node:
    def __init__(self, identifier):
        node = U()
        self.node = node.value if locate(c.byref(node), identifier, 0) == 0 else None
        token = self.get(CONTAINER, 2, 13)
        self.group = token.hex() if len(token) == 16 and any(token) else identifier.casefold()

    def get(self, guid, pid, expected):
        if self.node is None:
            return b""
        key = uuid.UUID(guid).bytes_le + struct.pack("<I", pid)
        storage = c.create_string_buffer(2048)
        count, kind = U(len(storage)), U()
        rc = prop(self.node, key, c.byref(kind), storage, c.byref(count), 0)
        return storage.raw[: count.value] if not rc and kind.value == expected else b""


def bluetooth_records():
    for name in inventory(True):
        if name.partition("\\")[0].upper() not in {"BTHENUM", "BTHLE", "BTHLEDEVICE"}:
            continue
        node = Node(name)
        percent = node.get(BATTERY, 2, 3)
        if len(percent) != 1 or percent[0] > 100:
            continue
        stamp = int.from_bytes(node.get(BATTERY, 7, 16), "little") / 1e7 - 11644473600
        title = (
            (node.get(LABEL, 14, 18) or node.get(LABEL, 2, 18))
            .decode("utf-16-le", "replace")
            .rstrip("\0")
        )
        yield SimpleNamespace(
            group=node.group,
            name=title or "Bluetooth",
            battery=percent[0],
            timestamp=stamp if 0 < stamp < 32503680000 else None,
            has_property=True,
        )


@dataclass(frozen=True)
class Field:
    page: int
    usage: int
    link: int
    report: int
    bits: int
    lower: int
    upper: int

    def scale(self, n):
        if self.lower < 0 and 0 < self.bits <= 32:
            sign = 1 << (self.bits - 1)
            n = ((n & (2 * sign - 1)) ^ sign) - sign
        if self.lower <= n <= self.upper and self.lower < self.upper:
            return round(100 * (n - self.lower) / (self.upper - self.lower))
        return None


@dataclass
class Port:
    path: str
    group: str
    vid: int
    pid: int
    product: str
    usage_page: int
    usage: int
    input_len: int
    output_len: int
    feature_len: int
    reports: tuple
    fields: tuple

    @property
    def usb(self):
        part = self.path.lower().partition("#")[2].partition("#")[0]
        # A collection can belong directly to a device or to a composite interface.
        identity = f"vid_{self.vid:04x}&pid_{self.pid:04x}"
        return (
            re.fullmatch(identity + r"(?:&mi_[0-9a-f]{2})?(?:&col[0-9a-f]{2})?", part) is not None
        )


def handle(path, access=0):
    h = open_file(path, access, 3, None, 3, 0x40000000 if access else 0, None)
    if h in (None, P(-1).value):
        raise c.WinError(c.get_last_error())
    return h


@contextmanager
def descriptor(path):
    h = handle(path)
    data = P()
    try:
        if not get_meta(h, c.byref(data)) or not data:
            raise OSError("HID metadata unavailable")
        yield h, data
    finally:
        if data:
            free_meta(data)
        close(h)


def decode_fields(data, caps):
    # HIDP_CAPS is 32 USHORTs. Capabilities use 72-byte records for both
    # buttons and values. Offsets below follow hidpi.h, including the range union.
    ids = (set(), set(), set())
    fields = []
    for direction in range(3):
        for is_value, fn in enumerate(cap_arrays):
            count = c.c_ushort(caps[23 + 3 * direction + is_value])
            if not 0 < count.value <= 4096:
                continue
            block = c.create_string_buffer(72 * count.value)
            if fn(direction, block, c.byref(count), data) != OK:
                continue
            raw = block.raw
            for start in range(0, 72 * count.value, 72):
                page, rid = struct.unpack_from("<HB", raw, start)
                ids[direction].add(rid)
                if not is_value or direction == 1:
                    continue
                first, last = struct.unpack_from("<HH", raw, start + 56)
                if not raw[start + 12]:
                    last = first
                for battery_page, usage in BATTERY_FIELDS:
                    if page == battery_page and first <= usage <= last:
                        link = struct.unpack_from("<H", raw, start + 6)[0]
                        width = struct.unpack_from("<H", raw, start + 18)[0]
                        low, high = struct.unpack_from("<ii", raw, start + 40)
                        fields.append((direction, Field(page, usage, link, rid, width, low, high)))
    return tuple(frozenset(x) for x in ids), tuple(fields)


def ports():
    for path in inventory():
        try:
            with descriptor(path) as (h, meta):
                info = c.create_string_buffer(12)
                struct.pack_into("<I", info, 0, 12)
                caps = (c.c_ushort * 32)()
                if not attributes(h, info) or get_caps(meta, caps) != OK:
                    continue
                vid, pid = struct.unpack_from("<HH", info, 4)
                title = c.create_unicode_buffer(256)
                product(h, title, c.sizeof(title))
                instance = path[4:].rsplit("#", 1)[0].replace("#", "\\")
                group = Node(instance).group
                port = Port(
                    path,
                    group,
                    vid,
                    pid,
                    title.value,
                    caps[1],
                    caps[0],
                    *caps[2:5],
                    *decode_fields(meta, caps),
                )
        except OSError:
            continue
        yield port


@contextmanager
def exclusive(port):
    digest = hashlib.sha256(port.group.encode()).hexdigest()[:32]
    m = mutex(None, 0, "Local\\PeriGauge." + digest)
    if not m:
        raise OSError("mutex unavailable")
    try:
        if wait(m, 2500) not in (0, 128):
            raise TimeoutError("device busy")
        try:
            yield
        finally:
            release(m)
    finally:
        close(m)


def fetch(h, kind, rid, n):
    buf = c.create_string_buffer(n)
    buf[0] = rid
    if not (feature if kind == 2 else input_report)(h, buf, n):
        raise OSError("report unavailable")
    return buf.raw


def standard(group):
    for port in group:
        if not port.fields:
            continue
        try:
            with descriptor(port.path) as (h, data):
                for kind, f in port.fields:
                    try:
                        raw = fetch(
                            h, kind, f.report, port.feature_len if kind == 2 else port.input_len
                        )
                    except OSError:
                        if kind != 0:
                            continue
                        with Stream(port) as reader:
                            raw = reader.read(160)
                    if not raw or raw[0] != f.report:
                        continue
                    out = U()
                    if (
                        value_of(kind, f.page, f.link, f.usage, c.byref(out), data, raw, len(raw))
                        == OK
                    ):
                        pct = f.scale(out.value)
                        if pct is not None:
                            return pct
        except OSError:
            continue
    return None


def transact(h, body):
    if not set_feature(h, body, len(body)):
        raise OSError("feature request failed")


def transfer(h, buf, reading, millis):
    # OVERLAPPED: Internal, InternalHigh, Offset/OffsetHigh, hEvent on x64.
    done = U()
    ev = event(None, 1, 0, None)
    if not ev:
        raise OSError("event unavailable")
    ov = (c.c_size_t * 4)(0, 0, 0, ev)
    pending = False
    try:
        if not (receive if reading else send)(h, buf, len(buf), c.byref(done), ov):
            if c.get_last_error() != 997:
                raise c.WinError(c.get_last_error())
            pending = True
            if wait(ev, millis) != 0:
                raise TimeoutError("HID timeout")
            ok = finish(h, ov, c.byref(done), 0)
            pending = False
            if not ok:
                raise OSError("HID completion failed")
        return done.value
    finally:
        if pending:
            cancel(h, ov)
            finish(h, ov, c.byref(done), 1)
        close(ev)


class Stream:
    """Keep a separate input queue open before issuing output requests."""

    def __init__(self, port):
        self.port = port

    def __enter__(self):
        self.reader = handle(self.port.path, 0x80000000)
        return self

    def __exit__(self, *_):
        close(self.reader)

    def read(self, ms):
        buf = c.create_string_buffer(self.port.input_len)
        try:
            n = transfer(self.reader, buf, True, ms)
        except TimeoutError:
            return b""
        return buf.raw[:n]

    def write(self, packet):
        if len(packet) != self.port.output_len or packet[0] not in self.port.reports[1]:
            raise ValueError("undeclared report")
        writer = handle(self.port.path, 0x40000000)
        try:
            if transfer(writer, packet, False, 800) != len(packet):
                raise OSError("short HID write")
        finally:
            close(writer)
