# PeriGauge · Windows 无线外设电量监控

**简体中文**　·　[日本語](docs/README.ja.md)　·　[English](docs/README.en.md)　·　[한국어](docs/README.ko.md)

[![Windows 自动检查](https://github.com/Akkitoe/PeriGauge/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Akkitoe/PeriGauge/actions/workflows/ci.yml)
[![最新版本（含预发布）](https://img.shields.io/github/v/release/Akkitoe/PeriGauge?include_prereleases&color=cfff00&label=version)](https://github.com/Akkitoe/PeriGauge/releases)
[![所有附件累计下载次数](https://img.shields.io/github/downloads/Akkitoe/PeriGauge/total?color=cfff00&label=downloads)](https://github.com/Akkitoe/PeriGauge/releases)

在一个窗口查看无线鼠标、键盘和耳机的电量。支持部分 **2.4 GHz 接收器**和带电池字段的 **标准 HID 设备**。在系统托盘看百分比，电量低时收到提醒。Windows 保存的蓝牙记录单独显示。

**[↓ 下载 Windows x64 免安装版](https://github.com/Akkitoe/PeriGauge/releases/download/v0.4.0/PeriGauge-0.4.0-win64.exe)**　·　[v0.4.0 预发布版](https://github.com/Akkitoe/PeriGauge/releases/tag/v0.4.0)　·　[SHA-256](https://github.com/Akkitoe/PeriGauge/releases/download/v0.4.0/PeriGauge-0.4.0-SHA256.txt)

Windows 10 / 11 x64　·　[MIT](LICENSE)　·　未签名　·　[核对来源](CODE_SIGNING.md)

<p align="center">
  <a href="docs/dashboard.png"><img src="docs/images/zh/demo.gif" width="480" alt="刷新后从两台设备切换到四台，并打开续航曲线"></a>
</p>

演示使用模拟读数。键盘和手柄仅展示多设备布局。 [查看静态截图](docs/dashboard.png)

**[查找支持的设备](docs/compatibility.md)**　·　[反馈型号或读数](https://github.com/Akkitoe/PeriGauge/issues/new?template=device.yml)

已在 Razer DeathAdder V2 X HyperSpeed 和 HECATE G5 Max 无线版上读到电量。目录中的 136 组 USB 标识包含待验证规则。

## 第一次使用

1. 使用上方下载按钮获取 `PeriGauge-0.4.0-win64.exe`，也可在 **Releases → v0.4.0 → Assets** 中找到它。一个文件内置四种语言，无需安装 Python。
2. 把 EXE 放到准备长期保留的文件夹。此预发布版未签名，请确认下载来源。可以同时下载 `PeriGauge-0.4.0-SHA256.txt`，在下载目录打开 PowerShell，核对下方命令的结果与清单中同名文件的值。若不一致，请停止运行。
3. 插好接收器，打开外设并切换到对应的 2.4 GHz 模式。双击 EXE，等待首次扫描。默认每分钟刷新一次，按 **F5** 或点击「立即刷新」可立刻重读。
4. 初次启动跟随 Windows 显示语言，未匹配时使用英文。在底部黄绿色栏的刷新间隔左侧选择 **简体中文 / 日本語 / English / 한국어**，选择会保存。若其他设置窗口已打开，请先关闭它们。切换语言不会改设备原名。
5. 点击「创建桌面快捷方式」。想在后台查看时，勾选「常驻托盘」后关闭窗口。左键单击托盘图标刷新，右键打开面板，点「退出」才会结束后台进程。「登录时启动」可让程序下次登录时直接进入托盘。

```powershell
Get-FileHash .\PeriGauge-0.4.0-win64.exe -Algorithm SHA256
```

## 查看设备

| 只有一台设备 | 同时查看四台设备 |
|:---:|:---:|
| ![单设备大字读数](docs/single.png) | ![多设备列表中包含充电和低电量状态](docs/multiple.png) |

一台设备时放大百分比，两台上下平分，三到四台按行排列，更多设备可滚动查看。将鼠标移到某一行，在底部查看完整信息。图中的闪电表示充电，红色数字表示已达到提醒阈值。底部最右侧可切换为手动刷新，或选 30 秒至 30 分钟的预设间隔。

| 页面 | 读数怎么理解 |
|---|---|
| 设备电量 | 本轮收到的百分比、原生档位或电压。「暂无回复」表示匹配到读取方式，但本次未取得有效数据。破折号不代表 0%。 |
| 蓝牙记录 | Windows 保存的经典蓝牙或 BLE 属性。查看记录时间，设备断开后仍可能留在这里。 |
| 未支持 | 没有匹配的标准电量字段或协议，可能包括电脑内置 HID 接口。 |

**兼容范围**　标准 HID 电池字段不限制品牌。内置目录收录 **136 组 USB VID/PID**，涉及 Razer、HECATE、Logitech HID++、ASUS、ATK、VGN、VXE 和 DARKRIM 等部分型号。一个型号可能占用多组编号。早期 0.2 版实机验证了 Razer DeathAdder V2 X HyperSpeed 和 HECATE G5 Max 无线版。其余规则仍需验证，固件和连接模式会影响结果。

## 记录续航与设置提醒

<p align="center"><img src="docs/insights.png" alt="续航与提醒窗口中的 24 小时模拟曲线和 20% 提醒阈值" width="700"></p>

1. 打开「续航与提醒」，勾选本机记录，点击「应用设置」。历史默认关闭，仅在面板或托盘运行并刷新时保存实时百分比。
2. 选择设备和 **24 小时、7 天或 30 天**。白线表示充电，黄绿线表示放电。采样时自动清理 30 天前的数据。关闭记录会暂停采样，「清空历史」会删除所有设备已有的样本。
3. 默认提醒阈值为 **20%**，可改成 1–99，设成 0 可关闭。充电时不提醒。开始充电或回升到阈值以上 3 个百分点后会恢复提醒资格，上限为 100%。例如触发 20% 提醒后，回到 23% 再降至 20% 才会再次提醒。重启或更改阈值也会重置状态。

**为什么还没有剩余时间？** 同一段放电至少要有 4 个样本、覆盖 30 分钟且下降 3 个百分点。充电、读数回升、间隔超过 40 分钟或单次下降超过 15 个百分点会重新分段。程序用相隔至少 15 分钟的样本对计算耗电速度中位数，实际续航还取决于使用强度。

## 添加新设备与排查问题

<p align="center"><img src="docs/profiles.png" alt="协议库中的内置目录、报告选择、取值规则和测试按钮" width="700"></p>

- **一直没有回复**　唤醒外设，确认接收器配对与连接模式，按 F5。G5 Max 可尝试先打开一次 HECATE 客户端。只有电压或档位时，程序会保留原始单位。
- **找不到型号**　打开「协议库」查看内置目录。内置规则自动使用。对未收录的 USB 厂商接口，可以「导入 JSON」，或选择报告并填写已知偏移、最大值和可选前缀。第 0 字节是报告编号，偏移 1 对应第一个数据字节。
- **验证规则**　点击「测试读取」，与厂商软件对照，等电量变化后再次验证，再「保存并启用」。可「移除用户配置」撤销。向导只支持可直接读取的单字节字段，无法推断未知协议。参见[社区配置示例](community/README.md)。
- **提交反馈**　点击「导出诊断」，仅附上目标型号的标识、用途和报告长度，同时说明系统、固件、连接模式和复现步骤。请勿公开完整设备列表、原始报文、令牌或含个人信息的名称。
- **升级后仍看到旧界面**　先在旧面板取消「登录时启动」并点「退出」。启动新文件后重新设置启动项。若快捷方式仍指向旧文件，确认目标后删除旧的 PeriGauge 快捷方式再创建。更改系统缩放后也请重启程序。

## 命令行和本机数据

窗口版 EXE 的一次性查询搭配 `--output` 使用，只创建新文件。再次运行前请换一个文件名。

```powershell
.\PeriGauge-0.4.0-win64.exe --lang zh --once --output battery.txt
.\PeriGauge-0.4.0-win64.exe --diagnose --output interfaces.json
```

| 选项 | 用法 |
|---|---|
| `--lang zh` | 仅本次指定语言，可选 `zh`、`ja`、`en`、`ko`。已有窗口运行时会激活它，切换启动参数前请先退出。 |
| `--once` / `--json` | 一次性文本 / 本机 JSON，不写历史。JSON 包含设备名和缓存，语言切换不改变字段。 |
| `--diagnose` | 只列出接口规格，不发送厂商查询。 |
| `--standard-only` / `--tray` | 跳过厂商和社区读取，保留标准 HID 和蓝牙记录 / 启动到托盘。 |
| `--licenses` | 在 EXE 中查看随附许可。 |

源码需要带 Tk 的 64 位 Python 3.11–3.14。解压 `PeriGauge-0.4.0-source.zip` 后双击 `Start.cmd`，或在根目录运行 `python -m perigauge --lang zh`。也可用 `python -m pip install ./perigauge-0.4.0-py3-none-any.whl` 安装后执行 `perigauge`。源码运行无需第三方依赖。

**本地存储**　`%LOCALAPPDATA%\PeriGauge` 保存设置、用户配置和可选的 `history.sqlite`。历史使用哈希标识，不保存设备名、蓝牙记录或原始报文。程序不会自动上传数据或下载协议。

**本机 API**　默认关闭。在「续航与提醒」点「本次开启」和「复制 PowerShell 命令」，在自己的终端执行。接口只在 `127.0.0.1` 提供最近一次只读快照。命令含会话令牌，请勿分享。关闭 API 或退出后令牌失效。详见 [API 示例](docs/API.md)。

[贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md) · [来源与致谢](NOTICE.md) · [MIT 许可证](LICENSE)

PeriGauge 是独立项目，与所列品牌无官方隶属关系。

[Code signing policy](CODE_SIGNING.md) · v0.4.0 未签名，请核对下载来源和 SHA-256。
