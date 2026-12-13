# PeriGauge 0.2 · Sources and scope

PeriGauge is an unofficial project. Device names and trademarks identify hardware and belong to their respective owners.

## Implementation

The 0.2 tree keeps PeriGauge's own application components from 0.1. The 0.1 vendored Python modules and their Git history are not part of this distribution. Native HID access, Bluetooth inventory, packet handling, tray and shell integration were rewritten. Our team had access to upstream code during earlier development. This is not a claim of clean-room development or exclusive ownership of protocol facts.

## Device metadata and protocol references

The built-in USB catalogue retains device identifiers, model labels, slot counts and protocol parameters based on the 0.1 compatibility matrix and [PULSE at 93c02fd](https://github.com/SHISGAY114514/pulse-wireless-battery/tree/93c02fd133c605cb5218e88a9a4dd3caebf554f4). We retain the [MIT notices](LICENSE) for this material. See the [PULSE provenance statement](https://github.com/SHISGAY114514/pulse-wireless-battery/blob/93c02fd133c605cb5218e88a9a4dd3caebf554f4/NOTICE.md). The implementation in this repository is independently maintained.

- [2.4G-battery-viewer](https://github.com/yszyszysz233/2.4G-battery-viewer) inspired the original tool and documented ATK and DARKRIM status messages.
- [PULSE protocol notes](https://github.com/SHISGAY114514/pulse-wireless-battery/blob/93c02fd133c605cb5218e88a9a4dd3caebf554f4/docs/PROTOCOLS.md) describe HECATE, ASUS, MouseEnc and Weisheng formats. G5 Max status and Razer HID replies were checked on hardware.
- [OpenRazer](https://github.com/openrazer/openrazer) and [Solaar](https://github.com/pwr-Solaar/Solaar) are references for hardware identities and protocol semantics. No third-party drivers, firmware or vendor artwork are bundled.
- [Windows Configuration Manager](https://learn.microsoft.com/windows/win32/api/cfgmgr32/) and [Windows HID](https://learn.microsoft.com/windows-hardware/drivers/hid/value-capability-arrays) document the platform interfaces.

## Windows bundle

The executable bundles Python, Tk, Tcl and the PyInstaller bootloader. Bundled license texts are accessible using the executable's --licenses option. The Tcl 8.6.15 notice comes from [Tcl](https://github.com/tcltk/tcl/blob/core-8-6-15/license.terms). No third-party package installation is required to run the source with a Tk-enabled Windows Python.
