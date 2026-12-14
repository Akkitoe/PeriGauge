"""Subpixel coverage for the wordmark and symbol using Windows GDI+."""

import atexit
import ctypes as c
import tkinter as tk
from functools import lru_cache


class Startup(c.Structure):
    _fields_ = [
        ("version", c.c_uint32),
        ("callback", c.c_void_p),
        ("no_thread", c.c_int),
        ("no_codecs", c.c_int),
    ]


def check(result):
    if result:
        raise OSError(f"GDI+ status {result}")


@lru_cache(maxsize=1)
def graphics_api():
    api = c.WinDLL("gdiplus")
    token = c.c_size_t()
    check(api.GdiplusStartup(c.byref(token), c.byref(Startup(1)), None))
    atexit.register(api.GdiplusShutdown, token)
    return api


def argb(color):
    return c.c_uint32(0xFF000000 | int(color[1:], 16))


def raster(width, height, background, shapes):
    api = graphics_api()
    pixels = bytearray(width * height * 4)
    buffer = (c.c_ubyte * len(pixels)).from_buffer(pixels)
    image, graphics = c.c_void_p(), c.c_void_p()
    brushes = {}
    try:
        # PixelFormat32bppARGB, positive stride, top row first.
        check(
            api.GdipCreateBitmapFromScan0(
                width, height, width * 4, 0x26200A, buffer, c.byref(image)
            )
        )
        check(api.GdipGetImageGraphicsContext(image, c.byref(graphics)))
        check(api.GdipGraphicsClear(graphics, argb(background)))
        if api.GdipSetSmoothingMode(graphics, 5):  # AntiAlias8x8
            check(api.GdipSetSmoothingMode(graphics, 4))  # AntiAlias8x4
        check(api.GdipSetPixelOffsetMode(graphics, 4))  # Half-pixel centers
        for points, color in shapes:
            if color not in brushes:
                brush = c.c_void_p()
                check(api.GdipCreateSolidFill(argb(color), c.byref(brush)))
                brushes[color] = brush
            vertices = (c.c_float * (2 * len(points)))(*(v for pair in points for v in pair))
            check(api.GdipFillPolygon(graphics, brushes[color], vertices, len(points), 0))
    finally:
        for brush in brushes.values():
            api.GdipDeleteBrush(brush)
        if graphics:
            api.GdipDeleteGraphics(graphics)
        if image:
            api.GdipDisposeImage(image)

    # Tk accepts raw RGB PPM, so no image codecs or temporary files are needed.
    rgb = bytearray(width * height * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = pixels[2::4], pixels[1::4], pixels[0::4]
    return f"P6\n{width} {height}\n255\n".encode("ascii") + rgb


def paint(canvas, width, height, shapes):
    if width < 1 or height < 1:
        return
    canvas.delete("all")
    try:
        background = "#%02x%02x%02x" % tuple(n >> 8 for n in canvas.winfo_rgb(canvas["background"]))
        data = raster(width, height, background, shapes)
    except OSError:
        # Keep the application usable if the system graphics library is unavailable.
        for points, color in shapes:
            canvas.create_polygon(*points, fill=color)
        return
    canvas.artwork = tk.PhotoImage(master=canvas, data=data, format="PPM")
    canvas.create_image(0, 0, anchor="nw", image=canvas.artwork)
