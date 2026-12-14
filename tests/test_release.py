"""Release assembly must reject mixed versions and keep the four published assets verifiable."""

import hashlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.release import build_bundle, release_notes, validate_ref


class ReleaseTests(unittest.TestCase):
    def test_tag_must_match_package(self):
        validate_ref("refs/heads/main", "0.4.0")
        validate_ref("refs/tags/v0.4.0", "0.4.0")
        for ref in ("refs/tags/v0.4.1", "refs/tags/v0.4.0-rc1", "refs/heads/v0.4.0"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                validate_ref(ref, "0.4.0")
        with self.assertRaises(ValueError):
            validate_ref("refs/tags/v0.4.0/extra", "0.4.0/extra")

    def test_links_point_to_immutable_tree(self):
        body = release_notes("v0.4.0", "a" * 40, "Akkitoe/PeriGauge")
        self.assertIn("blob/" + "a" * 40 + "/docs/README.ja.md", body)
        self.assertNotIn("](..", body)
        self.assertIn("releases/download/v0.4.0/PeriGauge-0.4.0-win64.exe", body)

    @unittest.skipUnless(Path(".git").exists() and shutil.which("git"), "Requires a Git checkout")
    def test_bundle(self):
        from perigauge import __version__

        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        prefix = f"PeriGauge-{__version__}"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exe = root / f"{prefix}-win64.exe"
            wheel = root / f"perigauge-{__version__}-py3-none-any.whl"
            exe.write_bytes(b"MZ-test")
            wheel.write_bytes(b"test")
            out = root / "bundle"
            build_bundle(root, out, "refs/heads/main", sha, "Akkitoe/PeriGauge")
            assets = out / "files"
            source = assets / f"{prefix}-source.zip"
            with ZipFile(source) as z:
                self.assertEqual(z.comment.decode(), sha)
                self.assertIn("PeriGauge/README.md", z.namelist())
                self.assertNotIn("PeriGauge/" + exe.name, z.namelist())
            manifest = assets / f"{prefix}-SHA256.txt"
            self.assertEqual(len(list(assets.iterdir())), 4)
            expected = {
                f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}"
                for p in (exe, wheel, source)
            }
            self.assertEqual(set(manifest.read_text().splitlines()), expected)
            self.assertIn("PeriGauge", (out / "notes.md").read_text("utf8"))
            exe.unlink()
            with self.assertRaises(FileNotFoundError):
                build_bundle(root, root / "other", "refs/heads/main", sha, "Akkitoe/PeriGauge")
