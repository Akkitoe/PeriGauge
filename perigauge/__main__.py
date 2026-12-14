"""CLI and graphical launcher. No hardware access during import."""

import argparse
import json
import sys
from dataclasses import asdict

from . import __version__, i18n
from .i18n import present, tr
from .insights import Options


def select_language(argv):
    pre = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    pre.add_argument("--lang", choices=i18n.LANGUAGES)
    args, _ = pre.parse_known_args(argv)
    i18n.use(args.lang or Options.load().language)


def main(argv=None):
    select_language(argv)
    parser = argparse.ArgumentParser(prog="perigauge", description=tr("Windows 外设电量查看器"))
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--lang", choices=i18n.LANGUAGES, help=tr("本次使用的语言"))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--once", action="store_true", help=tr("读取一次并输出文本"))
    modes.add_argument("--json", action="store_true", help=tr("本地读数 JSON，含设备名称"))
    modes.add_argument(
        "--diagnose", action="store_true", help=tr("仅列出 HID 接口规格，不发送查询")
    )
    modes.add_argument("--tray", action="store_true", help=tr("启动到托盘"))
    parser.add_argument("--standard-only", action="store_true", help=tr("禁用厂商协议查询"))
    args = parser.parse_args(argv)
    if sys.platform != "win32" or sys.maxsize <= 2**32:
        parser.error(tr("需要 Windows 和 64 位 Python"))
    if args.diagnose:
        from .core import diagnostic
        from .native import ports

        try:
            print(json.dumps(diagnostic(ports()), indent=2))
        except OSError:
            print(tr("HID 枚举失败"), file=sys.stderr)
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
                    row = present(row)
                    print(
                        f"[{row.state}] {row.name}  {row.display}  {tr(row.status)}  {row.source}  {row.note}"
                    )
            if not any(row.state == "live" for row in snapshot.rows):
                print(tr("没有实时读数。使用 --diagnose 检查接口。"))
            for warning in snapshot.warnings:
                print(tr(warning), file=sys.stderr)
        return int(bool(snapshot.warnings))
    from .gui import run

    return run(args.tray, args.standard_only, args.lang)


if __name__ == "__main__":
    raise SystemExit(main())
