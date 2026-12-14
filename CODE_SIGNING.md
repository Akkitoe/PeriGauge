# Code signing policy

**PeriGauge v0.4.0 is unsigned.** No signing service has approved or signed this release.
Download the Windows executable and SHA-256 manifest from the
[release page](https://github.com/Akkitoe/PeriGauge/releases/tag/v0.4.0).
The checksum lets you compare the download with the listed build. It cannot authenticate the publisher by itself.

## Verify a download

In PowerShell, run these commands from the download folder.

```powershell
Get-FileHash .\PeriGauge-0.4.0-win64.exe -Algorithm SHA256
Get-AuthenticodeSignature .\PeriGauge-0.4.0-win64.exe | Select-Object Status
```

Compare the first result with the matching entry in `PeriGauge-0.4.0-SHA256.txt`.
The expected signature status for this release is `NotSigned`.
If the hash differs, do not run the file. Check that you downloaded the matching release asset.

## Build provenance

The original **v0.4.0** downloads predate this workflow. Use their SHA-256 manifest above.
Later builds from [Windows checks](https://github.com/Akkitoe/PeriGauge/actions/workflows/ci.yml)
use GitHub artifact attestations for the EXE, wheel, source ZIP and checksum manifest.
These bind the bytes to the repository, workflow and source commit. They do not provide
a Windows Authenticode signature or guarantee that the program is safe.

For a release produced by the new workflow, use a recent [GitHub CLI](https://cli.github.com/manual/gh_attestation_verify).
Run the following in the download folder and enter the exact release tag when prompted.

```powershell
$tag = Read-Host "Release tag (vX.Y.Z)"
if ($tag -notmatch '^v[0-9]+\.[0-9]+\.[0-9]+$') { throw "Invalid release tag" }
$file = "PeriGauge-$($tag.Substring(1))-win64.exe"
gh attestation verify $file --repo Akkitoe/PeriGauge --signer-workflow Akkitoe/PeriGauge/.github/workflows/ci.yml --source-ref "refs/tags/$tag"
```

Use the matching filename to check the other three assets. A candidate built on
`refs/heads/main` is separate from a release built on `refs/tags/vX.Y.Z`.
If verification fails, check the filename, release tag and source before running the program.

## Privacy policy

PeriGauge does not transmit information to other networked systems. It queries attached peripherals and local Windows device records.
Settings and optional battery history stay on the computer. The optional read-only API listens on `127.0.0.1` and requires a session token.
Diagnostic exports stay local until you share them. Review the device identifiers before sharing.
The bundled Python, Tcl/Tk and PyInstaller runtime components do not add telemetry to the application.
See [NOTICE](NOTICE.md) for dependencies and sources.
