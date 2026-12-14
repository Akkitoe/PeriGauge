# PeriGauge · Wireless battery monitor for Windows

[简体中文](../README.md)　·　[日本語](README.ja.md)　·　**English**　·　[한국어](README.ko.md)

[![Windows checks](https://github.com/Akkitoe/PeriGauge/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Akkitoe/PeriGauge/actions/workflows/ci.yml)
[![Latest version including prereleases](https://img.shields.io/github/v/release/Akkitoe/PeriGauge?include_prereleases&color=cfff00&label=version)](https://github.com/Akkitoe/PeriGauge/releases)
[![Total asset downloads](https://img.shields.io/github/downloads/Akkitoe/PeriGauge/total?color=cfff00&label=downloads)](https://github.com/Akkitoe/PeriGauge/releases)

Check your wireless mouse, keyboard and headset batteries in one window. PeriGauge reads supported **2.4 GHz receivers** and **standard HID battery fields**, shows percentages in the system tray and warns you when a battery runs low. Saved Bluetooth readings appear separately with a timestamp.

**[↓ Download portable EXE for Windows x64](https://github.com/Akkitoe/PeriGauge/releases/download/v0.4.0/PeriGauge-0.4.0-win64.exe)**　·　[v0.4.0 preview](https://github.com/Akkitoe/PeriGauge/releases/tag/v0.4.0)　·　[SHA-256](https://github.com/Akkitoe/PeriGauge/releases/download/v0.4.0/PeriGauge-0.4.0-SHA256.txt)

Windows 10 / 11 x64　·　[MIT](../LICENSE)　·　unsigned　·　[Verify downloads](../CODE_SIGNING.md)

<p align="center">
  <a href="images/en/dashboard.png"><img src="images/en/demo.gif" width="480" alt="Refresh from two devices to four, then open the battery history chart"></a>
</p>

The demo uses sample data. The keyboard and gamepad illustrate the layout. [View still image](images/en/dashboard.png)

**[Check device support](compatibility.md)**　·　[Report a device or reading](https://github.com/Akkitoe/PeriGauge/issues/new?template=device.yml)

Hardware tests confirmed readings on the Razer DeathAdder V2 X HyperSpeed and wireless HECATE G5 Max. The 136 USB ID pairs in the catalog include unverified rules.

## Get started

1. Use the download link above or choose `PeriGauge-0.4.0-win64.exe` under **Releases → v0.4.0 → Assets**. The EXE includes all four languages. No Python installation is needed.
2. Save the EXE in a permanent folder. This preview is unsigned. Check the source of the download. To verify the file, download `PeriGauge-0.4.0-SHA256.txt` and run the command below in PowerShell in the same folder. Stop if the hash differs from the entry for that filename.
3. Plug in the receiver, turn the peripheral on and select its 2.4 GHz mode. Double-click the EXE. After the first scan, the dashboard refreshes every minute by default. Press **F5** or click **Refresh** for an immediate reading.
4. PeriGauge initially follows the Windows display language and defaults to English for other languages. In the lime bar, use the selector to the left of the refresh interval to choose **简体中文 / 日本語 / English / 한국어**. Close Profiles and Power & alerts first. Your choice is saved and device names stay as supplied.
5. Select **Desktop shortcut** for easy access. Enable **Stay in tray** and close the window to keep monitoring. Left-click a tray icon to refresh, right-click to open the panel and select **Exit** to quit. **Start at login** launches directly in the tray.

```powershell
Get-FileHash .\PeriGauge-0.4.0-win64.exe -Algorithm SHA256
```

## Read the dashboard

| One device | Four devices |
|:---:|:---:|
| ![One large percentage](images/en/single.png) | ![Four rows with charging and low battery indicators](images/en/multiple.png) |

One device gets a large percentage. Two share the panel equally. Three or four appear in rows, with scrolling for longer lists. Hover over a row to see full details at the bottom. A lightning bolt means charging. Red digits mark a low battery. The rightmost selector offers **Manual** and presets from 30 seconds to 30 minutes.

| Tab | What the reading means |
|---|---|
| Devices | A percentage, a native charge band or voltage from the latest scan. **No response** means a matching reader returned no valid data. A dash means unknown. |
| Bluetooth | Classic Bluetooth or BLE values saved by Windows. Check the timestamp, as disconnected devices may still appear. |
| Unsupported | HID interfaces without a matching reader or standard battery field. Some may be internal to the PC. |

**Coverage**　Supported standard HID fields work across brands. The built-in catalog covers **136 USB VID/PID pairs** across selected Razer, HECATE, Logitech HID++, ASUS, ATK, VGN, VXE and DARKRIM devices. A single model can use several IDs. The Razer DeathAdder V2 X HyperSpeed and wireless HECATE G5 Max were tested on hardware in the 0.2 series. Other entries still need confirmation. Firmware and connection mode matter.

## Track battery life and set alerts

<p align="center"><img src="images/en/insights.png" alt="Power and alerts with a simulated 24-hour graph and a 20 percent threshold" width="700"></p>

1. Open **Power & alerts**, enable local history and click **Apply**. Recording is off by default. Only live percentages are sampled when the panel or tray refreshes.
2. Pick a device and **24 hours, 7 days or 30 days**. White segments show charging and lime segments show discharge. Recording prunes samples older than 30 days. Turning it off pauses collection. **Clear history** deletes saved samples for all devices.
3. The default threshold is **20%**. Set it to 1–99 or use 0 to disable alerts. Charging suppresses alerts. They rearm when charging begins or the battery rises three percentage points above the threshold, capped at 100%. For example, after a 20% warning, a rise to 23% allows another warning at 20%. Restarting or changing the threshold also resets alerts.

**Why is the time estimate missing?** The latest discharge segment needs at least four samples spanning 30 minutes and a drop of three percentage points. Charging, a rise, a gap over 40 minutes or a single drop over 15 points starts a new segment. The estimate uses the median drain rate across sample pairs at least 15 minutes apart. Actual runtime depends on usage.

## Troubleshoot and add a device

<p align="center"><img src="images/en/profiles.png" alt="Profiles showing the USB catalog and steps for testing a custom battery field" width="700"></p>

- **No response**　Wake the device, check pairing and the wireless mode, then press F5. For the G5 Max, try opening the HECATE client once before refreshing. Devices that only report voltage or bands keep those units.
- **Missing model**　Open **Profiles** to browse the built-in catalog. Built-in rules apply automatically. For an unlisted vendor USB interface, use **Import JSON** or choose a report and enter a known offset, maximum and optional prefix. Byte 0 is the report ID. Offset 1 is the first data byte.
- **Verify a profile**　Click **Test reading**. Compare with the vendor app, repeat after the charge changes and only then select **Save & enable**. Use **Remove profile** to undo it. The wizard reads a known single-byte field and cannot infer an unknown protocol. See the [community example](../community/README.md).
- **Report a problem**　Use **Export diagnostics** and keep only the target device's IDs, usage and report lengths. Include Windows and firmware versions, connection mode and steps to reproduce. Omit full device lists, raw reports, private names and tokens.
- **Still seeing the old build?**　Turn off **Start at login** in the old app and select **Exit**. Launch the new file and re-enable startup. If the desktop link still opens the old file, check its target, remove the old PeriGauge shortcut and recreate it. Restart the app after changing Windows display scaling.

## Command line and local data

For one-shot queries with the windowed EXE, add `--output`. Choose a fresh filename each time. Existing files are never overwritten.

```powershell
.\PeriGauge-0.4.0-win64.exe --lang en --once --output battery.txt
.\PeriGauge-0.4.0-win64.exe --diagnose --output interfaces.json
```

| Option | Purpose |
|---|---|
| `--lang en` | Set the language for this run only. Options are `zh`, `ja`, `en` and `ko`. Exit any open dashboard before relaunching with different startup options. |
| `--once` / `--json` | Print a text snapshot or JSON including local names and cached records. Neither writes history. JSON fields stay consistent across languages. |
| `--diagnose` | List interface specifications without vendor queries. |
| `--standard-only` / `--tray` | Skip vendor and community readers while keeping standard HID and Bluetooth records / start in the tray. |
| `--licenses` | View licenses bundled with the EXE. |

For source builds, use 64-bit Python 3.11–3.14 with Tk. Extract `PeriGauge-0.4.0-source.zip` and run `Start.cmd` or `python -m perigauge --lang en` from the project root. Alternatively, run `python -m pip install ./perigauge-0.4.0-py3-none-any.whl` and start `perigauge`. No third-party runtime dependencies are required.

**Storage**　Settings, user profiles and optional `history.sqlite` live in `%LOCALAPPDATA%\PeriGauge`. History uses hashed device IDs and excludes device names, Bluetooth records and raw reports. PeriGauge does not automatically upload data or download profiles.

**Local API**　Off by default. In **Power & alerts**, choose **Start for session**, then **Copy PowerShell command**. Run it locally to read the latest snapshot from `127.0.0.1`. Keep the command private because it contains a session token. Stopping the API or exiting invalidates it. See the [API example](API.md).

[Contributing](../CONTRIBUTING.md) · [Changelog](../CHANGELOG.md) · [Credits](../NOTICE.md) · [MIT license](../LICENSE)

PeriGauge is an independent project unaffiliated with the listed brands.

[Code signing policy](../CODE_SIGNING.md) · v0.4.0 is unsigned. Check the download source and SHA-256.
