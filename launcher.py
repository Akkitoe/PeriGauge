"""PyInstaller windowed entry point. Optional CLI output uses a new file only."""

import sys
from contextlib import redirect_stdout
from pathlib import Path

from perigauge.__main__ import main
from perigauge.i18n import tr


def launch():
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    if "--licenses" in sys.argv:
        import tkinter as tk
        from tkinter.scrolledtext import ScrolledText

        from perigauge.__main__ import select_language
        from perigauge.design import BG, INK, LIME, MONO, section, setup
        from perigauge.display import enable_dpi

        select_language(sys.argv[1:])
        enable_dpi()

        page = tk.Tk()
        setup(page)
        section(page, "LICENSES", tr("开源许可"))
        page.title("PeriGauge · " + tr("开源许可"))
        box = ScrolledText(
            page,
            wrap="word",
            width=98,
            height=36,
            bg=BG,
            fg=INK,
            selectbackground=LIME,
            selectforeground=BG,
            font=(MONO, 10),
            padx=14,
            pady=10,
            bd=0,
        )
        box.pack(fill="both", expand=True)
        box.insert("end", (root / "licenses.txt").read_text(encoding="utf8"))
        box.configure(state="disabled")
        page.mainloop()
        return 0
    if "--output" in sys.argv:
        i = sys.argv.index("--output")
        if i + 1 == len(sys.argv):
            return 2
        filename = sys.argv[i + 1]
        del sys.argv[i : i + 2]
        if not {"--diagnose", "--once", "--json"}.intersection(sys.argv):
            return 2
        try:
            with open(filename, "x", encoding="utf8") as dst, redirect_stdout(dst):
                return main()
        except OSError:
            return 1
    return main()


if __name__ == "__main__":
    raise SystemExit(launch())
