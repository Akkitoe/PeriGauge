"""Build in a disposable environment with Python 3.13 and PyInstaller."""

import importlib.metadata
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from perigauge import __version__


def windows_version(version):
    """Generate PyInstaller's Windows resource using the package version."""
    numbers = tuple(map(int, version.split("."))) + (0,)
    if len(numbers) != 4 or not all(0 <= n <= 65535 for n in numbers):
        raise ValueError("Expected three 16-bit version components")
    return f"""VSVersionInfo(
    ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=63, flags=0,
                      OS=0x40004, fileType=1, subtype=0, date=(0, 0)),
    kids=[
        StringFileInfo([StringTable('040904B0', [
            StringStruct('ProductName', 'PeriGauge'),
            StringStruct('FileDescription', 'PeriGauge wireless peripheral battery monitor'),
            StringStruct('FileVersion', '{version}'),
            StringStruct('ProductVersion', '{version}'),
            StringStruct('OriginalFilename', 'PeriGauge-{version}-win64.exe')
        ])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200])])
    ]
)"""


def build():
    root = Path(__file__).resolve().parents[1]
    prefix = Path(sys.base_prefix)
    target = Path(os.environ.get("PERIGAUGE_DIST", root / "dist")).resolve()
    package = importlib.metadata.distribution("pyinstaller")
    terms = next(package.locate_file(p) for p in package.files if p.name == "COPYING.txt")
    documents = [
        root / "LICENSE",
        root / "NOTICE.md",
        prefix / "LICENSE.txt",
        prefix / "tcl/tk8.6/license.terms",
        root / "docs/TCL-LICENSE.txt",
        terms,
    ]
    with tempfile.TemporaryDirectory() as tmp:
        resource = Path(tmp) / "version.txt"
        resource.write_text(windows_version(__version__), encoding="utf8")
        credits = Path(tmp) / "licenses.txt"
        credits.write_text(
            "\n\n".join(f"=== {p.name} ===\n" + p.read_text(encoding="utf-8") for p in documents),
            encoding="utf8",
        )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                "--onefile",
                "--windowed",
                "--version-file",
                str(resource),
                "--icon",
                str(root / "perigauge/perigauge.ico"),
                "--add-data",
                str(root / "perigauge/perigauge.ico") + ";perigauge",
                "--noupx",
                "--noconfirm",
                "--log-level",
                "WARN",
                "--specpath",
                tmp,
                "--workpath",
                tmp,
                "--distpath",
                str(target),
                "--paths",
                str(root),
                "--name",
                f"PeriGauge-{__version__}-win64",
                "--add-data",
                str(root / "perigauge/profiles") + ";perigauge/profiles",
                "--add-data",
                str(credits) + ";.",
                str(root / "launcher.py"),
            ],
            cwd=root,
            check=True,
        )


if __name__ == "__main__":
    build()
