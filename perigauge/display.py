"""Keep Tk point fonts and pixel geometry on the same Windows DPI grid."""

import ctypes


def enable_dpi():
    # Must run before creating any Tk window. Respect an existing host policy.
    user = ctypes.windll.user32
    if not user.IsProcessDPIAware():
        try:
            user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # Per-monitor v2
        except AttributeError:
            pass
        if not user.IsProcessDPIAware():
            user.SetProcessDPIAware()


def pixels(widget, units):
    # Tk scales positive font sizes itself. Only convert 96-DPI pixel distances.
    return round(units * round(widget.winfo_fpixels("1i")) / 96)


def size_window(window, width, height, min_width, min_height):
    max_w = max(1, window.winfo_screenwidth() - pixels(window, 32))
    max_h = max(1, window.winfo_screenheight() - pixels(window, 92))
    window.minsize(min(max_w, pixels(window, min_width)), min(max_h, pixels(window, min_height)))
    w = min(max_w, pixels(window, width))
    h = min(max_h, pixels(window, height))
    window.geometry(f"{w}x{h}")
