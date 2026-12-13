# 本地只读 API

在「续航与提醒」中点击「本次开启」，再点击「复制 PowerShell 命令」。程序选择随机本地端口和随机会话令牌。仅限本机，关闭 API 或退出后失效。复制的命令包含实际令牌，请注意剪贴板历史和终端记录。

接口为 `GET http://127.0.0.1:<port>/v1/batteries`，请求头为 `Authorization: Bearer <token>`。仅接受对应的 Host，不接受携带 Origin 的请求。无控制设备、强制扫描、读取历史或修改配置的接口。

```powershell
# 从面板复制当前命令，以下地址与令牌仅作示例
$result = Invoke-RestMethod 'http://127.0.0.1:12345/v1/batteries' -Headers @{Authorization='Bearer EXAMPLE'}
$result.devices | Where-Object { $_.state -eq 'live' -and $null -ne $_.level }
```

示意响应

```json
{
  "updated": 1700000000,
  "devices": [
    {"id":"sample","model":"FFFF:EEEE","level":56,"charging":null,"value":"","state":"live"}
  ]
}
```

- `updated` 为最近一次面板扫描完成的 Unix 秒数。启用手动刷新时，务必检查快照时间。
- `id` 为本机设备标识的截断哈希，用于分辨相同型号。更换接口、接收器、配对设备或系统环境后可能变化，不宜公开。
- `live` 表示扫描时取得有效数据。`level` 允许为 0，未知时为 null。仅有档位或原生电压时见 `value`。`charging` 为 true、false 或 null。
- `unavailable` 表示匹配到协议但未获取有效数据。API 不返回名称、路径、序列号、原始报文、蓝牙历史、未匹配设备或令牌。
- `401` 表示缺失或无效的令牌，`403` 表示主机头或来源不允许，`404` 表示接口不存在。

不需要常驻服务时可直接运行 `python -m perigauge --json`。其结构为 rows 与 warnings，包含本地设备名称及 cached、unsupported 等状态，不能与上述精简快照混用。
