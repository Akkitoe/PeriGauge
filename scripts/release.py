"""Collect CI outputs and export a source archive from the exact build commit."""

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urljoin

from perigauge import __version__


def validate_ref(ref, version):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Expected a three-part version")
    if ref not in ("refs/heads/main", f"refs/tags/v{version}"):
        raise ValueError(f"Expected main or v{version}, got {ref}")


def release_notes(tag, sha, repo):
    notes = Path("docs/releases", f"{tag}.md").read_text("utf8")
    title, _, body = notes.partition("\n")
    if tag not in title.split() or not body.strip():
        raise ValueError(f"Missing release notes for {tag}")
    project = f"https://github.com/{repo}"
    base = f"{project}/blob/{sha}/docs/releases/"
    body = re.sub(r"\]\((\.\.?/[^)]+)\)", lambda m: "](" + urljoin(base, m[1]) + ")", body)
    download = f"{project}/releases/download/{tag}/PeriGauge-{tag[1:]}"
    return (
        f"[Download Windows x64 EXE]({download}-win64.exe) · "
        f"[SHA-256]({download}-SHA256.txt) · "
        f"[Verify build provenance]({project}/blob/{sha}/CODE_SIGNING.md)\n\n"
        + body.strip()
        + "\n\n![PeriGauge dashboard with sample data]"
        + f"({project}/raw/{sha}/docs/images/en/dashboard.png)\n"
    )


def build_bundle(inputs, output, ref, sha, repo):
    validate_ref(ref, __version__)
    if (
        not re.fullmatch("[a-f0-9]{40}", sha)
        or sha != subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    ):
        raise ValueError("Checkout does not match the workflow commit")
    prefix = f"PeriGauge-{__version__}"
    binaries = (
        inputs / f"{prefix}-win64.exe",
        inputs / f"perigauge-{__version__}-py3-none-any.whl",
    )
    for file in binaries:
        if not file.is_file() or file.is_symlink() or not file.stat().st_size:
            raise FileNotFoundError(f"Missing or invalid build output: {file}")
    notes = release_notes(f"v{__version__}", sha, repo)
    assets = output / "files"
    assets.mkdir(parents=True, exist_ok=False)
    for file in binaries:
        shutil.copyfile(file, assets / file.name)
    subprocess.run(
        [
            "git",
            "archive",
            "--format=zip",
            "--prefix=PeriGauge/",
            f"--output={assets / (prefix + '-source.zip')}",
            sha,
        ],
        check=True,
    )
    lines = []
    for file in sorted(assets.iterdir()):
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        lines.append(f"{digest}  {file.name}\n")
    (assets / f"{prefix}-SHA256.txt").write_text("".join(lines), "ascii", newline="\n")
    (output / "notes.md").write_text(notes, "utf8", newline="\n")


if __name__ == "__main__":
    build_bundle(
        Path("inputs"),
        Path("bundle"),
        os.environ["GITHUB_REF"],
        os.environ["GITHUB_SHA"],
        os.environ["GITHUB_REPOSITORY"],
    )
