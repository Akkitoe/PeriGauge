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

## Privacy policy

PeriGauge does not transmit information to other networked systems. It queries attached peripherals and local Windows device records.
Settings and optional battery history stay on the computer. The optional read-only API listens on `127.0.0.1` and requires a session token.
Diagnostic exports stay local until you share them. Review the device identifiers before sharing.
The bundled Python, Tcl/Tk and PyInstaller runtime components do not add telemetry to the application.
See [NOTICE](NOTICE.md) for dependencies and sources.
