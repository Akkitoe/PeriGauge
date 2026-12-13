"""Data-only community profiles. Never dynamically load Python or execute packet templates."""

from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path


def home():
    return Path(os.environ["LOCALAPPDATA"]) / "PeriGauge"


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as f:
            json.dump(value, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


@dataclass(frozen=True)
class Profile:
    name: str
    model: str
    usage: str
    kind: str
    length: int
    report: int
    offset: int
    maximum: int = 100
    prefix: str = ""
    version: int = 1

    def __post_init__(self):
        if any(
            type(v) is not str for v in (self.name, self.model, self.usage, self.kind, self.prefix)
        ):
            raise ValueError("文本字段类型错误")
        if not 1 <= len(self.name) <= 48 or not self.name.strip() or not self.name.isprintable():
            raise ValueError("名称长度应为 1–48")
        if not re.fullmatch("[0-9A-F]{4}:[0-9A-F]{4}", self.model) or not re.fullmatch(
            "FF[0-9A-F]{2}:[0-9A-F]{4}", self.usage
        ):
            raise ValueError("只支持指定 VID/PID 和厂商用途页 FFxx")
        if any(
            type(x) is not int
            for x in (self.length, self.report, self.offset, self.maximum, self.version)
        ):
            raise ValueError("数值字段必须为整数")
        if self.version != 1 or self.kind not in ("feature", "input"):
            raise ValueError("仅支持 v1 的 feature 或 input")
        if not (
            0 <= self.report <= 255
            and 1 <= self.offset < self.length <= 512
            and 1 <= self.maximum <= 255
        ):
            raise ValueError("检查报告编号、长度、电量偏移及量程")
        if (
            not re.fullmatch("(?:[0-9A-F]{2}){0,16}", self.prefix)
            or len(self.prefix) // 2 >= self.offset
        ):
            raise ValueError("前缀应为偏移之前的十六进制字节")

    def decode(self, data):
        if (
            len(data) != self.length
            or data[0] != self.report
            or not data[1:].startswith(bytes.fromhex(self.prefix))
        ):
            return None
        raw = data[self.offset]
        return round(100 * raw / self.maximum) if raw <= self.maximum else None

    def matches(self, d):
        direction = 2 if self.kind == "feature" else 0
        return (
            d.usb
            and self.model == f"{d.vid:04X}:{d.pid:04X}"
            and self.usage == f"{d.usage_page:04X}:{d.usage:04X}"
            and self.report in d.reports[direction]
            and self.length == (d.feature_len if direction == 2 else d.input_len)
        )


def read_profile(path):
    if path.stat().st_size > 4096:
        raise ValueError("配置文件过大")
    try:
        return Profile(**json.loads(path.read_text(encoding="utf-8-sig")))
    except (TypeError, RecursionError) as e:
        raise ValueError("配置字段不符合规范") from e


def installed():
    return sorted((home() / "profiles").glob("*.json"))


def save(profile):
    file = home() / "profiles" / (profile.model.replace(":", "-") + ".json")
    write_json(file, asdict(profile))
    return file
