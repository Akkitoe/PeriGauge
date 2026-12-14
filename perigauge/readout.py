"""Responsive, type-led battery readout. The canvas owns only the scrolling region."""

import re
import tkinter as tk
from tkinter import font

from .design import BG, CJK_DISPLAY, DISPLAY, FAINT, FONT, INK, LIME, MONO, NUMBER, RED, RULE
from .display import pixels
from .i18n import present, tr

# Keep full-width punctuation with its CJK neighbours.
CJK = re.compile(
    r"([\u1100-\u11ff\uac00-\ud7af\u2e80-\u9fff\uf900-\ufaff\uff01-\uff60\U00020000-\U000323af]+)"
)


def status(row, threshold):
    if row.state != "live":
        return {"unavailable": "暂无回复", "cached": "蓝牙记录", "unsupported": "未支持"}.get(
            row.state, "未知"
        ), FAINT
    if row.charging:
        return "充电中", LIME
    if threshold and row.level is not None and row.level <= threshold:
        return "低电量", RED
    return "已连接", LIME


def description(row):
    # Keep the full original model available through the details line.
    name = row.name.replace("\n", " ").replace("\r", " ").strip()
    parts = [row.source, row.model]
    if row.model in ("1532:009C", "35BB:A00B") and row.source == tr("USB 协议"):
        name = name.removesuffix(" · 2.4G").removesuffix(" HyperSpeed")
        parts[0] = "2.4 GHz"
    if row.note:
        parts.append(row.note)
    return name.upper(), "  /  ".join(part for part in parts if part)


class Readout(tk.Canvas):
    def __init__(self, parent, faces, on_detail):
        super().__init__(parent, bg=BG, highlightthickness=0, width=1, height=1)
        self.faces = faces
        self.on_detail = on_detail
        self.rows = []
        self.empty = ""
        self.threshold = 20
        self.fonts = {}
        self.bind("<Configure>", lambda _: self.redraw())
        self.bind("<Leave>", lambda _: on_detail(""))
        self.bind("<Motion>", self.point)
        self.row_height = 1

    def point(self, event):
        i = int(self.canvasy(event.y) // self.row_height)
        if 0 <= i < len(self.rows):
            row = self.rows[i]
            self.on_detail(
                "   ·   ".join(
                    p for p in (row.name, row.source, row.model, tr(row.status), row.note) if p
                )
            )

    def show(self, rows, threshold, empty):
        if len(rows) != len(self.rows):
            self.yview_moveto(0)
        self.rows, self.threshold, self.empty = [present(row) for row in rows], threshold, empty
        self.on_detail("")
        self.redraw()

    def face(self, family, size, bold=False):
        key = (family, max(1, round(size)), bold)
        if key not in self.fonts:
            self.fonts[key] = font.Font(
                root=self,
                family=self.faces[family],
                size=-key[1],
                weight="bold" if bold else "normal",
            )
        return self.fonts[key]

    def line_text(
        self, x, y, text, family, size, color=INK, anchor="w", limit=None, bold=False, tag="detail"
    ):
        if family in (DISPLAY, MONO) and CJK.search(text):
            self.mixed_text(x, y, text, family, size, color, anchor, limit, tag)
            return
        f = self.face(family, size, bold)
        if limit and f.measure(text) > limit:
            size = max(size * 0.71, size * limit / f.measure(text) * 0.95)
            f = self.face(family, size, bold)
            if f.measure(text) > limit:
                text = text[: max(1, int(len(text) * limit / f.measure(text)))]
                while text and f.measure(text + "…") > limit:
                    text = text[:-1]
                text += "…"
        self.create_text(x, y, anchor=anchor, text=text, fill=color, font=f, tags=tag)

    def mixed_text(self, x, y, text, family, size, color, anchor, limit, tag):
        # Match the ideograph height to Impact's capitals, not its full line box.
        title = family == DISPLAY

        def layout(value, px):
            latin = self.face(family, px)
            cjk = self.face(CJK_DISPLAY if title else FONT, px * (0.89 if title else 0.94), title)
            runs = []
            for index, part in enumerate(CJK.split(value)):
                if part:
                    face = cjk if index % 2 else latin
                    runs.append((part, face, face.measure(part)))
            return runs, sum(run[2] for run in runs)

        runs, width = layout(text, size)
        if limit and width > limit:
            size = max(size * 0.71, size * limit / width * 0.95)
            runs, width = layout(text, size)
            if width > limit:
                lo, hi = 0, len(text)
                while lo + 1 < hi:
                    mid = (lo + hi) // 2
                    if layout(text[:mid] + "…", size)[1] <= limit:
                        lo = mid
                    else:
                        hi = mid
                runs, width = layout(text[:lo] + "…", size)
        if anchor == "e":
            x -= width
        elif anchor == "center":
            x -= width / 2
        for part, face, advance in runs:
            self.create_text(x, y, anchor="w", text=part, font=face, fill=color, tags=tag)
            x += advance

    def meter(self, x, y, width, level, color, scale, compact):
        stroke = max(2, round((6 if compact else 9) * scale))
        end = x + width
        pos = round(x + width * level / 100)
        self.create_line(x, y, end, y, fill=FAINT, width=max(1, round(1.5 * scale)))
        if level > 0:
            self.create_line(x, y, pos, y, fill=color, width=stroke, tags="fill")
        self.create_line(
            pos, y - stroke * 0.85, pos, y + stroke * 0.85, fill=color, width=max(1, round(scale))
        )
        stop = 3 * scale
        self.create_rectangle(end - stop, y - stop, end + stop, y + stop, fill=RED, outline="")
        for i in range(9):
            xx = x + i * width / 8
            if i % 2:
                self.create_line(xx, y + 8 * scale, xx, y + 13 * scale, fill=FAINT)
            else:
                anchor = "w" if not i else "e" if i == 8 else "center"
                self.line_text(
                    xx,
                    y + 14 * scale,
                    str(i * 100 // 8),
                    MONO,
                    (11 if compact else 13) * scale,
                    INK,
                    anchor,
                )

    def number(self, row, x, y, width, height, accent, scale, center=False):
        if row.level is None:
            self.line_text(
                x + width,
                y,
                row.display,
                DISPLAY,
                min(height, 52 * scale),
                FAINT if not row.value else INK,
                "e",
                width,
                tag="value",
            )
            return
        digits = str(row.level)
        # Measure the actual Windows glyphs. Reserve a separate raised percent sign.
        unit = self.face(NUMBER, 100)
        size = min(height / 0.75, width * 100 / (unit.measure(digits) + unit.measure("%") * 0.27))
        value_font = self.face(NUMBER, size)
        percent = self.face(NUMBER, size * 0.26)
        split = x + width - percent.measure("%")
        if center:
            split -= (width - value_font.measure(digits) - percent.measure("%")) / 2
        self.create_text(
            split,
            y,
            text=digits,
            anchor="e",
            font=value_font,
            fill=RED if accent == RED else INK if row.state == "live" else FAINT,
            tags="percentage",
        )
        self.create_text(split, y - size * 0.255, text="%", anchor="w", font=percent, fill=accent)

    def draw_row(self, row, i, width, h, scale, hero):
        top = round(i * h)
        self.create_line(0, top, width, top, fill=RULE)
        compact = h < 168 * scale
        state, color = status(row, self.threshold)
        name, details = description(row)
        edge = 5 * scale
        text_width = width - edge * 2 if hero else width * (0.62 if compact else 0.59)
        left = edge
        size = min(16 * scale, h * 0.125)
        status_y = top + (h * 0.078 if hero else min(h * 0.16, 32 * scale))
        self.line_text(left, status_y, f"{i + 1:02d} /", MONO, size * 1.14, color, bold=True)
        x = left + size * 3.7
        if row.charging and row.state == "live":
            self.create_polygon(
                *[
                    (x + dx * size, status_y + dy * size)
                    for dx, dy in (
                        (0.34, -0.5),
                        (0.77, -0.5),
                        (0.46, -0.08),
                        (0.76, -0.08),
                        (0.12, 0.58),
                        (0.31, 0.10),
                        (0, 0.10),
                    )
                ],
                fill=color,
            )
        else:
            self.create_rectangle(
                x,
                status_y - size * 0.36,
                x + size * 0.72,
                status_y + size * 0.36,
                fill=color,
                outline="",
            )
        self.line_text(x + size * 1.25, status_y, tr(state), FONT, size * 0.87, INK, bold=True)
        if hero:
            name_y, note_y = top + h * 0.18, top + h * 0.272
            name_size = min(h * 0.109, scale * 52)
            meter_y = top + h * 0.906
            self.number(
                row, edge, top + h * 0.575, text_width, h * 0.515, color, scale, center=True
            )
        else:
            name_y, note_y = top + h * 0.38, top + h * 0.592
            name_size = min(h * 0.258, scale * 43)
            meter_y = top + h * 0.765
            number_start = text_width + 18 * scale
            self.number(
                row,
                number_start,
                top + h * 0.49,
                width - number_start - edge,
                h * 0.64,
                color,
                scale,
            )
            if row.level is None:
                name_y, note_y = top + h * 0.45, top + h * 0.74
        self.line_text(left, name_y, name, DISPLAY, name_size, INK, limit=text_width, tag="name")
        if details:
            self.line_text(
                left,
                note_y,
                details,
                MONO,
                min(16 * scale, h * 0.115),
                FAINT,
                limit=text_width,
                tag="metadata",
            )
        if row.level is not None:
            self.meter(left + 1, meter_y, text_width - 3, row.level, color, scale, compact)

    def redraw(self):
        width, height = self.winfo_width(), self.winfo_height()
        if min(width, height) < 4:
            return
        self.delete("all")
        self.fonts.clear()
        n = len(self.rows)
        scale = pixels(self, 100) / 100
        if not n:
            self.configure(scrollregion=(0, 0, width, height))
            self.line_text(width / 2, height * 0.40, "—", NUMBER, 65 * scale, LIME, "center")
            self.line_text(
                width / 2, height * 0.60, self.empty, FONT, 16 * scale, INK, "center", width - 20
            )
            return
        live = self.rows[0].state in ("live", "unavailable")
        hero = n == 1 and live and self.rows[0].level is not None
        slots = min(4, n) if live else 4
        self.row_height = max(82 * scale, height / slots)
        self.configure(scrollregion=(0, 0, width, max(height, round(n * self.row_height))))
        for i, row in enumerate(self.rows):
            self.draw_row(row, i, width, self.row_height, scale, hero)
