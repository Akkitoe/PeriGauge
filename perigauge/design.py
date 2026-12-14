"""Shared typography, window chrome and drawing primitives for PeriGauge."""

import ctypes as c
import tkinter as tk
from pathlib import Path
from tkinter import font, ttk

from . import i18n
from .artwork import paint
from .display import pixels

BG = "#050505"
CARD = "#181919"
INK = "#f9f7ef"
FAINT = "#babbb7"
LIME = "#cfff00"
RED = "#ff4427"
RULE = "#62645f"
FONT = "Microsoft YaHei UI"
MONO = "Consolas"
DISPLAY = "Impact"
CJK_DISPLAY = "Noto Sans SC Black"
NUMBER = "Arial Black"
ICON = Path(__file__).with_name("perigauge.ico")


_ui_family = FONT


def ui_font():
    return _ui_family


def window_style(win):
    win.configure(bg=BG)
    win.iconbitmap(str(ICON))

    # Style native caption buttons without replacing Win32 resize / snap behavior.
    def caption(event):
        if event.widget is win:
            handle = c.windll.user32.GetParent
            handle.restype = c.c_void_p
            hwnd = handle(c.c_void_p(win.winfo_id()))
            if hwnd:
                c.windll.dwmapi.DwmSetWindowAttribute(c.c_void_p(hwnd), 20, c.byref(c.c_int(1)), 4)

    win.bind("<Map>", caption, add="+")


def setup(root, *, restyle=False):
    global _ui_family
    if not restyle:
        window_style(root)
    available = set(font.families(root))
    preferred = {
        "zh": (FONT, "Microsoft YaHei", "Noto Sans SC"),
        "en": ("Segoe UI",),
        "ja": ("Yu Gothic UI", "Meiryo UI", "Noto Sans JP"),
        "ko": ("Malgun Gothic", "Noto Sans KR"),
    }[i18n.current]
    _ui_family = next((f for f in preferred if f in available), "Segoe UI")

    style = ttk.Style(root)
    style.theme_use("clam")
    root.option_add("*TCombobox*Listbox.background", CARD)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", LIME)
    root.option_add("*TCombobox*Listbox.selectForeground", BG)
    root.option_add("*TCombobox*Listbox.font", (ui_font(), 10))
    for kind in ("TEntry", "TCombobox", "TSpinbox", "Refresh.TCombobox"):
        primary = kind == "Refresh.TCombobox"
        face, text = (LIME, BG) if primary else (CARD, INK)
        line = face if primary else RULE
        style.configure(
            kind,
            fieldbackground=face,
            background=face,
            foreground=text,
            bordercolor=line,
            lightcolor=line,
            darkcolor=line,
            arrowcolor=text,
            insertcolor=text,
            padding=pixels(root, 4),
            arrowsize=pixels(root, 14),
        )
        style.map(
            kind,
            fieldbackground=[("readonly", face)],
            foreground=[("readonly", text)],
            background=[("active", face)],
            bordercolor=[("focus", LIME), ("hover", LIME)],
            selectbackground=[("readonly", face)],
            selectforeground=[("readonly", text)],
        )
    style.configure(
        "Vertical.TScrollbar",
        background=RULE,
        troughcolor=BG,
        arrowcolor=INK,
        lightcolor=BG,
        darkcolor=BG,
        bordercolor=BG,
        arrowsize=pixels(root, 11),
    )
    style.map("Vertical.TScrollbar", background=[("active", LIME)])
    # Keep names legible on Windows editions with a reduced set of Latin fonts.
    title = {"ja": "Noto Sans JP Black", "ko": "Noto Sans KR Black"}.get(i18n.current, CJK_DISPLAY)
    faces = {face: face if face in available else ui_font() for face in (DISPLAY, MONO, NUMBER)}
    faces[FONT] = ui_font()
    faces[CJK_DISPLAY] = title if title in available else ui_font()
    return faces


def label(parent, text, size=10, color=INK, bold=False, **opts):
    return tk.Label(
        parent,
        text=text,
        font=(ui_font(), size, "bold" if bold else "normal"),
        fg=color,
        bg=parent["bg"],
        anchor="w",
        **opts,
    )


def button(parent, text, command, active=False):
    return tk.Button(
        parent,
        text=text,
        command=command,
        bd=0,
        highlightthickness=0,
        padx=pixels(parent, 12),
        pady=pixels(parent, 5),
        cursor="hand2",
        font=(ui_font(), 10, "bold"),
        fg=BG if active else INK,
        bg=LIME if active else CARD,
        activebackground=INK,
        activeforeground=BG,
        disabledforeground=RULE,
        relief="flat",
    )


def check(parent, text, variable, command=None):
    control = tk.Checkbutton(
        parent,
        text=text,
        variable=variable,
        command=command,
        font=(ui_font(), 10, "bold"),
        indicatoron=False,
        borderwidth=0,
        selectcolor=parent["bg"],
        bg=parent["bg"],
        fg=INK,
        activeforeground=LIME,
        activebackground=BG,
        highlightthickness=0,
        cursor="hand2",
        relief="flat",
        offrelief="flat",
    )

    def update(*_):
        control.configure(
            text=("■  " if variable.get() else "□  ") + text, fg=LIME if variable.get() else INK
        )

    token = variable.trace_add("write", update)
    control.bind("<Destroy>", lambda _: variable.trace_remove("write", token))
    update()
    return control


def mark(x, y, side, color=LIME):
    for i in range(3):
        left = x + side * i * 0.31
        yield (
            [
                (left + side * 0.065, y + side * 0.20),
                (left + side * 0.335, y + side * 0.06),
                (left + side * 0.27, y + side * 0.80),
                (left, y + side * 0.94),
            ],
            color,
        )


def section(parent, title, subtitle, accent=LIME):
    bar = tk.Frame(parent, bg=BG)
    bar.pack(fill="x", pady=(0, pixels(parent, 5)))
    size = pixels(parent, 42)
    canvas = tk.Canvas(bar, bg=BG, highlightthickness=0, width=size, height=size)
    canvas.pack(side="right")
    paint(canvas, size, size, list(mark(0, 0, size, accent)))
    tk.Label(bar, text=title, font=(DISPLAY, 26), bg=BG, fg=accent).pack(side="left")
    label(bar, subtitle, 11, INK, True).pack(side="left", padx=12)
    tk.Frame(parent, height=1, bg=RULE).pack(fill="x", pady=(0, 6))


def masthead(canvas, width, height):
    """Original geometric letterforms on a 36 × 100 unit grid."""
    shapes = []
    top = height * 0.065
    h = height - top * 2
    word = "PERIGAUGE"
    glyph_widths = [36, 32, 36, 14, 36, 42, 36, 36, 32]
    unit = (width - min(h * 1.15, width * 0.22)) / (sum(glyph_widths) + 5 * (len(word) - 1))
    left = 0

    def polygon(*points, fill=LIME):
        shapes.append(([(left + x * unit, top + y * h / 100) for x, y in points], fill))

    def box(x, y, w, v, fill=LIME):
        polygon((x, y), (w, y), (w, v), (x, v), fill=fill)

    for letter, width_units in zip(word, glyph_widths):
        if letter in "PR":
            polygon(
                (0, 0),
                (28, 0),
                (33, 1),
                (36, 4),
                (36, 48),
                (34, 51),
                (29, 53),
                (13, 53),
                (13, 100),
                (0, 100),
            )
            box(13, 9, 23, 44, BG)
            if letter == "R":
                polygon((18, 49), (28, 49), (35, 54), (36, 100), (23, 100), (22, 55), (18, 52))
        elif letter == "E":
            box(0, 0, 13, 100)
            box(0, 0, 32, 9)
            box(0, 45, 29, 54)
            box(0, 91, 32, 100)
        elif letter == "I":
            box(0, 0, 14, 100)
        elif letter == "G":
            polygon(
                (0, 5),
                (2, 2),
                (7, 0),
                (29, 0),
                (34, 2),
                (36, 5),
                (36, 38),
                (23, 38),
                (23, 9),
                (13, 9),
                (13, 91),
                (23, 91),
                (23, 56),
                (18, 56),
                (18, 47),
                (36, 47),
                (36, 95),
                (34, 98),
                (29, 100),
                (7, 100),
                (2, 98),
                (0, 95),
            )
        elif letter == "A":
            polygon((0, 100), (11, 0), (31, 0), (42, 100), (28, 100), (21, 23), (14, 100))
        elif letter == "U":
            polygon(
                (0, 0),
                (13, 0),
                (13, 91),
                (23, 91),
                (23, 0),
                (36, 0),
                (36, 95),
                (34, 98),
                (29, 100),
                (7, 100),
                (2, 98),
                (0, 95),
            )
        left += (width_units + 5) * unit
    side = min(h, width * 0.20)
    shapes.extend(mark(width - side, (height - side) / 2, side))
    paint(canvas, width, height, shapes)
