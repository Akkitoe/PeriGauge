"""Generate the model matrix without opening hardware."""

import json
import sys
from pathlib import Path


def table():
    rows = json.loads(Path("perigauge/profiles/usb.json").read_text(encoding="utf8"))
    result = [
        "# USB 协议目录",
        "",
        f"内置 {len(rows)} 组 VID/PID。一个型号可能有多个标识，一个接收器也可能服务多台设备。",
        "“实测”仅指在此版读到过真实设备电量。待验证的条目只表示存在匹配规则，可能因固件、报告编号或接口不同而没有读数。标准 HID 和蓝牙记录不限于本表。",
        "",
        "| USB ID | 名称 | 协议 | 验证 |",
        "|---|---|---|---|",
    ]
    for code, meta in sorted(rows.items()):
        state = "实测" if code in {"1532:009C", "35BB:A00B"} else "待验证"
        result.append(f"| {code} | {meta['label']} | {meta['family']} | {state} |")
    return "\n".join(result) + "\n"


if __name__ == "__main__":
    path = Path("docs/compatibility.md")
    if "--check" in sys.argv:
        if path.read_text(encoding="utf8") != table():
            raise SystemExit("Refresh docs/compatibility.md")
    else:
        path.write_text(table(), encoding="utf8", newline="\n")
