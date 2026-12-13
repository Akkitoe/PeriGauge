"""Hardware-independent data model, dispatch and redacted reports."""

import hashlib
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Protocol


class Interface(Protocol):
    path: str
    group: str
    vid: int
    pid: int
    usage_page: int
    usage: int
    input_len: int
    output_len: int
    feature_len: int
    product: str


Group = list[Interface]


@dataclass(frozen=True)
class Reading:
    name: str
    level: int | None = None
    charging: bool | None = None
    value: str = ""
    note: str = ""
    source: str = ""
    state: str = "live"
    model: str = ""
    key: str = ""

    def __post_init__(self):
        if self.level is not None and (type(self.level) is not int or not 0 <= self.level <= 100):
            raise ValueError("invalid battery percentage")

    @property
    def display(self):
        return f"{self.level}%" if self.level is not None else self.value or "—"

    @property
    def status(self):
        return {True: "充电中", False: "未充电", None: ""}[self.charging]


@dataclass(frozen=True)
class Adapter:
    name: str
    matches: Callable[[Group], bool]
    read: Callable[[Group], list[Reading]]


@dataclass
class Snapshot:
    rows: list[Reading] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def group_devices(interfaces):
    groups = defaultdict(list)
    for d in interfaces:
        # A container can include multiple embedded HID products.
        groups[(d.group or d.path, d.vid, d.pid)].append(d)
    return list(groups.values())


def model_id(d):
    return f"{d.vid:04X}:{d.pid:04X}"


def device_name(group):
    names = [d.product.strip() for d in group if d.product.strip()]
    return max(names, key=len, default="HID 设备")


def read_group(group, adapters):
    model = model_id(group[0])
    failures = []
    for adapter in adapters:
        try:
            if not adapter.matches(group):
                continue
            rows = adapter.read(group)
            if rows and all(r.level is not None or r.value for r in rows):
                return [replace(r, source=adapter.name, model=model) for r in rows]
            failures.append(adapter.name)
        except Exception:
            # A broken driver must not hide readings from unrelated devices.
            # Exception text can contain a device instance path.
            failures.append(adapter.name)
    if failures:
        tip = "未收到有效电量，请唤醒设备后刷新"
        if model in ("35BB:A00B", "35BB:A211"):
            tip = "请检查连接，必要时打开一次 HECATE 后刷新"
        return [
            Reading(
                device_name(group),
                state="unavailable",
                source=" / ".join(failures),
                model=model,
                note=tip,
            )
        ]
    return [
        Reading(
            device_name(group),
            state="unsupported",
            model=model,
            source="HID",
            note="未发现适用协议或标准电量字段",
        )
    ]


def bluetooth_rows(nodes, seen):
    newest = {}
    for node in nodes:
        if not node.has_property or node.group in seen:
            continue
        old = newest.get(node.group)
        if old is None or (node.timestamp or 0) > (old.timestamp or 0):
            newest[node.group] = node
    for node in newest.values():
        when = (
            datetime.fromtimestamp(node.timestamp).strftime("%Y-%m-%d %H:%M")
            if node.timestamp
            else "时间未知"
        )
        level = node.battery if node.battery and 0 < node.battery <= 100 else None
        yield Reading(
            node.name,
            level,
            source="Windows 蓝牙",
            state="cached",
            note=f"系统记录 · {when}" + (" · 零值或无效" if level is None else ""),
        )


def scan(enumerate_hid, bluetooth, adapters):
    result = Snapshot()
    seen = set()
    try:
        groups = group_devices(enumerate_hid())
    except Exception:
        groups = []
        result.warnings.append("HID 枚举失败，请重新扫描")
    try:
        nodes = list(bluetooth())
    except Exception:
        nodes = []
        result.warnings.append("蓝牙系统记录不可用")
    cached = {node.group for node in nodes if node.has_property}
    for group in groups:
        rows = read_group(group, adapters)
        for n, row in enumerate(rows):
            identity = (group[0].group or group[0].path, row.model, row.key or str(n))
            digest = hashlib.sha256(repr(identity).encode()).hexdigest()[:20]
            rows[n] = replace(row, key=digest)
        if rows[0].state == "live":
            seen.add(group[0].group)
        if rows[0].state != "unsupported" or group[0].group not in cached:
            result.rows.extend(rows)
    result.rows.extend(bluetooth_rows(nodes, seen))
    return result


def diagnostic(interfaces):
    """Positive allow-list. No names, raw reports, serials, paths or stable instance IDs."""
    return {
        "schema": 1,
        "devices": [
            {
                "vid_pid": model_id(group[0]),
                "interfaces": [
                    {
                        "usage": f"{d.usage_page:04X}:{d.usage:04X}",
                        "input": d.input_len,
                        "output": d.output_len,
                        "feature": d.feature_len,
                    }
                    for d in group
                ],
            }
            for group in group_devices(interfaces)
        ],
    }
