"""CLI and graphical launcher. No hardware access during import."""

import argparse
import json
import sys
from dataclasses import asdict

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(prog="perigauge", description="Windows 外设电量查看器")
    parser.add_argument("--version", action="version", version=__version__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--once", action="store_true", help="读取一次并输出文本")
    modes.add_argument("--json", action="store_true", help="本地读数 JSON，含设备名称")
    modes.add_argument("--diagnose", action="store_true", help="仅列出 HID 接口规格，不发送查询")
    modes.add_argument("--tray", action="store_true", help="启动到托盘")
    parser.add_argument("--standard-only", action="store_true", help="禁用厂商协议查询")
    args = parser.parse_args(argv)
    if sys.platform != "win32" or sys.maxsize <= 2**32:
        parser.error("需要 Windows 和 64 位 Python")
    if args.diagnose:
        from .core import diagnostic
        from .native import ports

        try:
            print(json.dumps(diagnostic(ports()), indent=2))
        except OSError:
            print("HID 枚举失败", file=sys.stderr)
            return 1
        return 0
    if args.once or args.json:
        from .adapters import discover

        snapshot = discover(args.standard_only)
        if args.json:
            print(json.dumps(asdict(snapshot), ensure_ascii=True, indent=2))
        else:
            for row in snapshot.rows:
                if row.state != "unsupported":
                    print(
                        f"[{row.state}] {row.name}  {row.display}  {row.status}  {row.source}  {row.note}"
                    )
            if not any(row.state == "live" for row in snapshot.rows):
                print("没有实时读数。使用 --diagnose 检查接口。")
            for warning in snapshot.warnings:
                print(warning, file=sys.stderr)
        return int(bool(snapshot.warnings))
    from .gui import run

    return run(args.tray, args.standard_only)


if __name__ == "__main__":
    raise SystemExit(main())
