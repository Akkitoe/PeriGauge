# PeriGauge v0.3.1 (pre-release)

The dashboard emphasizes one reading, splits two evenly, and uses compact rows for three or more. Scroll the list when more than four devices are shown. Hover over a device to see the full name and details.

The app renders text and controls at native Windows DPI. History charts resize with the window and tray digits use the system icon size.

PeriGauge recognizes USB collections without interface numbers, filters interleaved input reports within one 900 ms timeout and re-arms high battery thresholds at full charge. A 10-minute refresh interval is also available.

Windows x64 peripheral battery monitor with a Chinese dashboard and a scriptable CLI. Run the unsigned portable EXE or use Python 3.11–3.14 with Tk and run `python -m perigauge`. No third-party Python package is needed at runtime from source.

[中文](../README.md) · [Device matrix](compatibility.md) · [Protocol library](../community/README.md) · [License](../LICENSE)

F5 refreshes the device list. Choose optional tray mode to keep monitoring after closing the window. Left-click a tray icon to refresh and right-click to reopen. Use Exit to stop.

- Standard HID battery fields are independent of the USB catalogue. Known receiver protocols can issue fixed status queries. Use `--standard-only` to disable both proprietary and community readers.
- The project has physically checked a Razer DeathAdder V2 X HyperSpeed and a HECATE G5 Max wireless headset. Other catalogue entries await verification. Windows Bluetooth records may belong to disconnected devices.
- The wizard accepts declarative JSON for directly readable single-byte fields on vendor collections. No executable plugins or custom device writes. The community example is synthetic.
- Optional local SQLite history retains up to 30 days during recording. Discharge projections require at least four readings, 30 minutes and a drop of three percentage points. Default low-battery threshold is 20%, with zero disabling alerts.
- The optional loopback API provides a token-protected snapshot for the current session. See [API](API.md). History and API are off by default.
- Use `--once`, `--json` or `--diagnose` with Python. Add `--output new-file.json` when using the GUI executable. For support tickets, share only the relevant entry in the diagnostic report. Never post the unfiltered local JSON or your API token.

See [NOTICE](../NOTICE.md) for the origins of device metadata and the scope of the rewrite.
