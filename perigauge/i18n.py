"""Translate only presentation data. Snapshots, protocol IDs and user labels stay intact."""

import re
import sys
from dataclasses import replace

from .messages import MESSAGES

LANGUAGES = {"zh": "简体中文", "en": "English", "ja": "日本語", "ko": "한국어"}
current = "zh"


def resolve(code="auto"):
    if code in LANGUAGES:
        return code
    if sys.platform == "win32":
        import ctypes

        language = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        return {4: "zh", 17: "ja", 18: "ko"}.get(language, "en")
    return "en"


def use(code):
    global current
    current = resolve(code)


def tr(source, *args):
    text = source
    if current != "zh" and source in MESSAGES:
        text = MESSAGES[source][("en", "ja", "ko").index(current)]
    return text.format(*args) if args else text


def catalog_label(name):
    for kind in ("无线鼠标", "无线键盘"):
        if name.endswith(" " + kind):
            return name.removesuffix(kind) + tr(kind)
    slots = re.fullmatch(r"Logitech HID\+\+ · 最多查询 (\d+) 个插槽", name)
    if slots:
        return "Logitech HID++ · " + tr("最多查询 {0} 个插槽", slots[1])
    if name.startswith("Logitech · 插槽 "):
        return name.replace("插槽", tr("插槽"), 1)
    return name


def _translate_parts(text):
    if text in MESSAGES:
        return tr(text)
    for sep in (" · ", " / "):
        if sep in text:
            return sep.join(_translate_parts(part) for part in text.split(sep))
    if text.startswith("固件 "):
        return tr("固件") + text[2:]
    return text


def present(row):
    if current == "zh":
        return row
    name = row.name
    if row.source == "USB 协议":
        name = catalog_label(name)
    if name == "HID 设备" and row.source != "社区配置":
        name = tr(name)
    return replace(
        row,
        name=name,
        source=_translate_parts(row.source),
        note=_translate_parts(row.note),
        value=tr(row.value),
    )
