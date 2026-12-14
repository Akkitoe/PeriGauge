# Code signing policy

**PeriGauge v0.4.0 is unsigned.** No signing service has approved or signed this release.
Download the Windows executable and SHA-256 manifest from the
[release page](https://github.com/Akkitoe/PeriGauge/releases/tag/v0.4.0).
The checksum lets you compare the download with the listed build. It cannot authenticate the publisher by itself.

## Scope and responsibilities

This project plans to apply for the free signing program. The following attribution applies only to future releases explicitly identified as signed through that program.

> Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

- **Committer and reviewer** — [Akkitoe](https://github.com/Akkitoe) maintains the source and build scripts and reviews external contributions before merging.
- **Signing approver** — [Akkitoe](https://github.com/Akkitoe) must approve each signing request after checking the release tag, source commit, automated build and test results.

Signing requires multi-factor authentication for project members on GitHub and SignPath.
Only the PeriGauge Windows executable built from this repository by GitHub Actions is eligible.
The product name must be `PeriGauge` and the product version must match the release.
Third-party executables, arbitrary uploads and builds from pull requests are ineligible.
For signed releases, verify the Authenticode signature and timestamp before generating the final SHA-256 manifest.

## Privacy policy

PeriGauge does not transmit information to other networked systems. It queries attached peripherals and local Windows device records.
Settings and optional battery history stay on the computer. The optional read-only API listens on `127.0.0.1` and requires a session token.
Diagnostic exports stay local until you share them. Review the device identifiers before sharing.
The bundled Python, Tcl/Tk and PyInstaller runtime components do not add telemetry to the application.
See [NOTICE](NOTICE.md) for dependencies and sources.
