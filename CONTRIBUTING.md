# 参与开发

请从 Windows x64 仓库根目录运行下列检查。Python 3.11–3.14 均需带 Tk。测试使用模拟接口和临时目录，不向真实设备发送查询。界面测试需要可用的 Windows 图形会话。

```powershell
python -m unittest discover -v
python -m scripts.compatibility --check
```

开发、构建工具仅需安装在开发环境。建议用独立的 Python 3.13 虚拟环境构建 Windows 单文件版本。

```powershell
python -m pip install build ruff pyinstaller==6.22.3
ruff check .
python -m build --wheel
python -m scripts.freeze
```

构建脚本读取标准 Windows Python 安装的 LICENSE.txt、Tk 8.6 授权文件和 PyInstaller 的 COPYING.txt。当前仓库附带 Tcl 8.6.15 的许可。变更运行环境时请核对对应版本。构建产物默认在 dist 目录。

## 发布 Windows 预览版

1. 更新 `perigauge/__init__.py` 中的三段版本号，同时更新四种语言的指南、下载链接与更新记录。参照 [v0.4.0 示例](docs/releases/v0.4.0.md) 编写 `docs/releases/vX.Y.Z.md`，标题中单独写出标签。检查文件名、截图和签名说明。
2. 合并到 `main`，等待 [Windows checks](https://github.com/Akkitoe/PeriGauge/actions/workflows/ci.yml) 通过。可在 Actions 手动运行主分支工作流演练。下载 `release-bundle-*`，核对包内的 `notes.md` 和 `files/`。主分支只生成候选文件及来源证明。外部拉取请求只有只读检查。
3. 确认准备公开后，在通过检查的提交上创建并单独推送新的 `vX.Y.Z` 标签。下面的命令会触发公开预发布，请先核对版本并确保标签从未使用。

```powershell
$tag = "v$(python -m perigauge --version)"
git tag -a $tag -m "PeriGauge $tag"
if ($LASTEXITCODE -eq 0) { git push origin "refs/tags/$tag" }
```

标签工作流重新构建 EXE 和 wheel，从同一提交导出源码 ZIP，生成 SHA-256 清单并验证四份[构建来源证明](CODE_SIGNING.md#build-provenance)。上传到草稿后，工作流核对 GitHub 返回的四个文件哈希与标签所指提交，全部一致才公开为预发布版。此操作不会自动设为稳定版。

如已有同名草稿或公开版本，工作流停止，不覆盖附件。若上传失败，检查 Actions 日志和对应草稿，不要移动已发布的标签。已经发布的文件应保留，修订内容使用新的版本号。

## 两种适配方式

- **已有可读报告** 参照 [社区指南](community/README.md)，以 JSON 实现。测试用例会检查目录格式和重复编号。文件由用户显式导入，仓库更新不自动改动本地规则。
- **需要主动查询** 在 [协议模块](perigauge/protocols.py) 中添加只读处理器。在 [USB 目录](perigauge/profiles/usb.json) 中登记经过核对的型号。新协议须核对接口、报告、长度和有效回复；遇到冲突或未知值停止查询。不得从用户 JSON 接受自定义写入指令。

运行 `python -m scripts.compatibility` 更新设备表。新增记录默认待验证。只有提供设备、连接模式、有效回复与对照结果后，才在生成器里标为实测。不要以一台设备的结果推断整个系列。

## 模块与测试

- native.py 负责配置管理器、HID 描述符、传输与设备锁。协议层只接收匹配的端点。
- adapters.py 决定读取顺序。core.py 分组并隔离无响应的设备，蓝牙缓存单独处理。
- library.py 与 wizard.py 负责数据规则和向导。insights.py 处理采样和提醒，local_api.py 只提供快照。
- 变更时请至少覆盖成功、异常值、错误型号或错误接口、无回复和重复设备。先用合成报文测试。提交前检查本地目录、设备名称、地址、真实报文、日志与令牌。

## 提交规范

请注明修改原因、测试范围、协议资料来源与授权。只提交有权按 MIT 发布的内容。避免复制无明确许可证的源码、厂商固件和品牌图像。安全问题如涉及个人数据，请不要在公开 Issue 里粘贴敏感内容。

## 视觉资源

运行 `python -m scripts.icon` 可重新生成 `perigauge/perigauge.ico`。Windows 源码、wheel 和 EXE 都需要这个文件。修改界面后请在高 DPI 和小窗口下检查 0、1、2、3、4、5 台以上设备布局。公开截图请使用模拟数据。
