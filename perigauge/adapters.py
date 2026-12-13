"""Active protocol selection and read-only profile matching."""

import time

from . import library, native, protocols
from .core import Adapter, Reading, device_name, model_id, scan


def read_standard(group):
    with native.exclusive(group[0]):
        level = native.standard(group)
    return [] if level is None else [Reading(device_name(group), level)]


def probe(profile, group):
    port = protocols.unique(d for d in group if profile.matches(d))
    with native.exclusive(port):
        if profile.kind == "feature":
            with native.descriptor(port.path) as (h, _):
                level = profile.decode(native.fetch(h, 2, profile.report, profile.length))
        else:
            with native.Stream(port) as reader:
                # Interleaved reports share one timeout, even on a busy device.
                deadline = time.monotonic() + 0.9
                while True:
                    remaining = round((deadline - time.monotonic()) * 1000)
                    if remaining <= 0:
                        return []
                    data = reader.read(remaining)
                    if not data:
                        return []
                    level = profile.decode(data)
                    if level is not None:
                        break
    if level is None:
        return []
    return [Reading(profile.name, level, note="自定义配置 · 请对照厂商读数")]


def discover(standard_only=False):
    registry = [Adapter("标准 HID", lambda g: any(p.fields for p in g), read_standard)]
    notes = []
    if not standard_only:
        registry.append(
            Adapter(
                "USB 协议",
                lambda g: model_id(g[0]) in protocols.CATALOG and any(d.usb for d in g),
                protocols.query,
            )
        )
        profiles = {}
        try:
            for path in library.installed():
                try:
                    profile = library.read_profile(path)
                    if profile.model in profiles or profile.model in protocols.CATALOG:
                        raise ValueError
                    profiles[profile.model] = profile
                except (ValueError, OSError):
                    notes.append("已跳过无效或冲突的配置")
        except OSError:
            notes.append("无法读取用户配置")
        registry.append(
            Adapter(
                "社区配置",
                lambda g: model_id(g[0]) in profiles and any(d.usb for d in g),
                lambda g: probe(profiles[model_id(g[0])], g),
            )
        )
    result = scan(native.ports, native.bluetooth_records, registry)
    result.warnings.extend(dict.fromkeys(notes))
    return result
