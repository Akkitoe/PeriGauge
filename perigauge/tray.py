"""Native notification icons on a hidden STATIC control, pumped by Tk."""

import ctypes as c
import os
import subprocess
import sys
from pathlib import Path

from .i18n import present, tr
from .native import P, U, W, bind

shell = c.WinDLL("shell32")
ui = c.WinDLL("user32")
L = c.c_ssize_t
title = "PeriGauge.v2.notification-host"
dispatch = c.WINFUNCTYPE(L, P, U, c.c_size_t, L)
make_window = bind(ui, "CreateWindowExW", P, U, W, W, U, L, L, L, L, P, P, P, P)
destroy_window = bind(ui, "DestroyWindow", U, P)
find = bind(ui, "FindWindowW", P, W, W)
post = bind(ui, "PostMessageW", U, P, U, c.c_size_t, L)
swap = bind(ui, "SetWindowLongPtrW", P, P, c.c_int, P)
forward = bind(ui, "CallWindowProcW", L, P, P, U, c.c_size_t, L)
new_icon = bind(ui, "CreateIcon", P, P, U, U, c.c_ubyte, c.c_ubyte, P, P)
destroy_icon = bind(ui, "DestroyIcon", U, P)
notify = bind(shell, "Shell_NotifyIconW", U, U, P)
restart = bind(ui, "RegisterWindowMessageW", U, W)("TaskbarCreated")
get_dir = bind(shell, "SHGetFolderPathW", L, P, U, P, U, P)
TRAY_EVENT = 0x8311
RESTORE = 0x8312


def special(index):
    path = c.create_unicode_buffer(260)
    if get_dir(None, index, None, 0, path) != 0:
        raise OSError("Windows folder unavailable")
    return Path(path.value)


def startup_path():
    return special(7) / "PeriGauge.lnk"


def shortcut(startup, enabled=True, standard_only=False):
    link = startup_path() if startup else special(16) / "PeriGauge.lnk"
    app = Path(sys.executable)
    frozen = getattr(sys, "frozen", False)
    exe = app if frozen else app.with_name("pythonw.exe")
    directory = app.parent if frozen else Path(__file__).resolve().parents[1]
    args = [] if frozen else ["-m", "perigauge"]
    if startup:
        args.append("--tray")
    if standard_only:
        args.append("--standard-only")
    # Paths are passed as environment values and never parsed as commands.
    script = """
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject WScript.Shell
$l = $w.CreateShortcut($env:PG_LINK)
if ((Test-Path -LiteralPath $env:PG_LINK) -and
    (($l.TargetPath -ne $env:PG_EXE) -or ($l.WorkingDirectory -ne $env:PG_DIR))) { exit 3 }
if ($env:PG_MODE -eq 'remove') {
    if (Test-Path -LiteralPath $env:PG_LINK) { Remove-Item -LiteralPath $env:PG_LINK }
} else {
    $l.TargetPath = $env:PG_EXE
    $l.WorkingDirectory = $env:PG_DIR
    $l.IconLocation = $env:PG_ICON + ',0'
    $l.Description = 'PeriGauge'
    $l.Arguments = [string]$env:PG_ARGS
    $l.Save()
}
"""
    env = dict(
        os.environ,
        PG_EXE=str(exe),
        PG_LINK=str(link),
        PG_DIR=str(directory),
        PG_ICON=str(app if frozen else Path(__file__).with_name("perigauge.ico").resolve()),
        PG_ARGS=" ".join(args),
        PG_MODE="create" if enabled else "remove",
    )
    ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        result = subprocess.run(
            [str(ps), "-NoProfile", "-NonInteractive", "-Command", script],
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=8,
            capture_output=True,
        )
    except subprocess.TimeoutExpired:
        return False
    return result.returncode == 0 and link.exists() == enabled


def activate_existing():
    window = find("Static", title)
    return bool(window and post(window, RESTORE, 0, 0))


def icon(level, badge, threshold=20):
    # Seven-segment numerals on an opaque 32-bit tile. Alpha avoids dependence
    # on light/dark taskbar theme. Each icon can be destroyed after Shell copies it.
    size = ui.GetSystemMetrics(49) or 16  # SM_CXSMICON
    pixels = (U * (size * size))()
    accent = (
        0xFFBABBB7
        if level is None
        else (0xFFFF4427 if threshold and level <= threshold else 0xFFCFFF00)
    )
    ink, bg = (0xFF050505, accent) if badge else (accent, 0xFF050505)

    def rect(x, y, w, h, color):
        # Snap both edges directly to the taskbar grid instead of resampling an icon.
        for j in range(round(y * size / 32), round((y + h) * size / 32)):
            for i in range(round(x * size / 32), round((x + w) * size / 32)):
                pixels[j * size + i] = color

    rect(1, 2, 30, 28, bg)
    rect(3, 0, 26, 32, bg)
    digits = str(level) if level is not None else "--"
    width = 8 if len(digits) == 3 else 12
    left = (32 - (width + 2) * len(digits) + 2) // 2
    for digit in digits:
        pattern = 64 if digit == "-" else (63, 6, 91, 79, 102, 109, 125, 7, 127, 111)[int(digit)]
        for bit, box in enumerate(
            (
                (1, 5, width - 2, 3),
                (width - 3, 6, 3, 9),
                (width - 3, 16, 3, 10),
                (1, 24, width - 2, 3),
                (0, 16, 3, 10),
                (0, 6, 3, 9),
                (1, 14, width - 2, 3),
            )
        ):
            if pattern & (1 << bit):
                x, y, w, h = box
                rect(left + x, y, w, h, ink)
        left += width + 2
    mask = bytes(((size + 31) // 32) * 4 * size)
    return new_icon(None, size, size, 1, 32, mask, pixels)


def shell_icon(window, slot, action, handle=None, tip=""):
    # NOTIFYICONDATAW x64, only prefix through szTip is used.
    data = c.create_string_buffer(976)
    for offset, value in ((0, 976), (16, slot), (20, 7), (24, TRAY_EVENT)):
        U.from_buffer(data, offset).value = value
    P.from_buffer(data, 8).value = window
    P.from_buffer(data, 32).value = handle
    text = tip.encode("utf-16-le", "replace")[:250]
    data[40 : 40 + len(text)] = text
    return bool(notify(action, data))


class Tray:
    def __init__(self, show, refresh):
        self.icons = set()
        self.threshold = 20
        self.rows = []
        self.window = make_window(0, "Static", title, 0, 0, 0, 0, 0, None, None, None, None)
        if not self.window:
            raise OSError("notification window")

        @dispatch
        def route(window, msg, wp, lp):
            if msg == RESTORE or (msg == TRAY_EVENT and lp == 0x205):
                show()
            elif msg == TRAY_EVENT and lp == 0x202:
                refresh()
            elif msg == restart and self.icons:
                self.icons.clear()
                if not self.update(self.rows):
                    show()
            else:
                return forward(self.previous, window, msg, wp, lp)
            return 0

        self.route = route
        self.previous = swap(self.window, -4, route)
        if not self.previous:
            destroy_window(self.window)
            raise OSError("notification callback")

    def update(self, rows):
        self.rows = rows
        current = set()
        live = [present(r) for r in rows if r.state in ("live", "unavailable")]
        for slot, item in enumerate(live or [None], 1):
            handle = icon(
                item.level if item else None,
                slot % 2 == 0,
                0 if item and item.charging else self.threshold,
            )
            if not handle:
                continue
            try:
                tip = (
                    f"{item.name} · {item.display} {tr(item.status)}"
                    if item
                    else "PeriGauge · " + tr("右键打开")
                )
                if (
                    slot in self.icons and shell_icon(self.window, slot, 1, handle, tip)
                ) or shell_icon(self.window, slot, 0, handle, tip):
                    current.add(slot)
            finally:
                destroy_icon(handle)
        for slot in self.icons - current:
            shell_icon(self.window, slot, 2)
        self.icons = current
        return bool(current)

    def clear(self):
        for slot in self.icons:
            shell_icon(self.window, slot, 2)
        self.icons.clear()

    def close(self):
        self.clear()
        swap(self.window, -4, self.previous)
        destroy_window(self.window)
