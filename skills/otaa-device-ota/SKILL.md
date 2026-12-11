---
name: otaa-device-ota
description: 管理 OTAA 平台上的 ESP32/ESP8266 设备与固件升级。当用户要查看设备在线状态、列出固件版本、查询 OTA 升级记录、触发设备检查更新、下发或取消远程命令、拉取设备运行日志时使用。输入为设备 ID、固件版本号或自然语言诉求，输出设备状态表、升级评估结论与命令执行结果。需用户自行配置 OTAA MCP 连接器与 API 密钥。不适用于固件上传与发布、激活码管理、套餐购买——这些只能在 https://otaa.top 控制台人工完成。
---

# OTAA 设备与固件升级管理

通过 OTAA MCP Server 管理 ESP32 / ESP8266 设备的固件升级、在线状态、远程命令与运行日志。

## 连接方式

OTAA MCP Server 是远程 Streamable HTTP 服务，地址固定：

```
https://otaa.top/mcp
```

鉴权走 HTTP 请求头，把在控制台创建的密钥放进去（密钥以 `ot_` 开头，创建时只显示一次）：

```
Authorization: Bearer 你的密钥
```

部分平台禁用 `Authorization` 头，这种情况下改用：

```
X-API-Key: 你的密钥
```

密钥在 <https://otaa.top> 控制台的「MCP 接入 → API 密钥」页创建。创建时选 scopes：`read` 表示只读，`write` 允许写操作。

## 能力范围

### 只读工具

| 工具 | 用途 | 关键参数 |
|---|---|---|
| `list_devices` | 分页列出设备 | `page`（从 1 起）、`size`（默认 20，最大 100） |
| `get_device` | 单台设备详情 | `deviceId` |
| `list_device_types` | 设备型号列表 | 无 |
| `list_firmware` | 固件列表 | `deviceTypeId`（可选）、`page`、`size` |
| `list_ota_records` | OTA 升级记录 | `deviceId`（可选）、`page`、`size` |
| `get_account_status` | 套餐、到期时间、设备数与各项配额上限 | 无 |

### 写工具

| 工具 | 用途 | 关键参数 |
|---|---|---|
| `trigger_ota_check` | 触发某台设备立即检查更新 | `deviceId` |
| `dispatch_command` | 批量下发命令 | `templateId`、`targetType`、`params`、`idempotencyKey` |
| `cancel_command` | 取消单条命令 | `commandId` |
| `cancel_batch` | 取消整批命令 | `batchId` |
| `retry_failed_batch` | 重试整批失败命令 | `batchId` |
| `update_device_name` | 改设备显示名 | `deviceId`、`name`（≤64 字符） |

### 命令查询与日志

`list_command_templates`、`get_command_template`、`list_command_batches`、`get_command`、`list_device_commands`、`get_device_logs`。

## 典型工作流

不要把工具当独立接口零散调用。按下面的链路组合，才能给出有价值的结论。

### 设备健康巡检

1. `list_devices` 拿到全部设备，注意 `last_seen_at` 判断真实在线情况（`is_online` 可能滞后）。
2. 对可疑设备逐台 `get_device`，看 `fw_version` 是否落后于该型号最新固件。
3. 有异常时 `get_device_logs`，用 `keyword` 过滤错误关键字，`date` 缺省为今天。
4. 汇总成一张表：设备、型号、当前固件、最后心跳、异常摘要。

### 固件升级评估

1. `list_device_types` 确认型号与 `deviceTypeId`。
2. `list_firmware` 按 `deviceTypeId` 过滤，看可用版本。
3. `list_ota_records` 查该型号历史升级记录，统计成功率与失败原因。
4. 给出建议：哪些设备该升、风险点是什么。**不要直接触发升级**，先把评估结论给用户确认。

### 批量命令下发

1. `list_command_templates` 找到目标模板。
2. `get_command_template` 确认 `paramsSchema`，照 schema 组装 `params`。
3. `dispatch_command`，`targetType` 按范围选 `device` / `device_type` / `all`，务必带 `idempotencyKey` 防重复下发。
4. `list_device_commands` 核对每台设备的执行状态。
5. 有失败就 `retry_failed_batch`；需要中止用 `cancel_batch`。

### 单台升级

1. `get_device` 确认目标设备与当前版本。
2. `trigger_ota_check` 触发检查。
3. `list_ota_records` 确认是否产生了新的升级记录。

## 注意事项

- **`deviceId` 是字符串**，形如 `esp32-s3_` 加芯片 ID。传整数会被 schema 拒绝，报的是参数校验错误而不是业务错误。
- **生效权限 = min(用户套餐, 密钥 scopes)**。`tools/list` 只返回当前权限内的工具：免费账号只看到 7 个，只读密钥看不到任何写工具。
- **看到 `PLAN_UPGRADE_REQUIRED` 或 `SCOPE_FORBIDDEN` 不算接入失败**，说明鉴权链路是通的，只是权限不够。
- **`dispatch_command` 拒绝需要上传附件的模板**，返回 `UPLOAD_NOT_SUPPORTED`，这类只能在控制台操作。
- **`idempotencyKey` 10 分钟内去重**：相同 key 重复调用只真正下发一次，返回首次结果并带 `duplicate: true`。
- **固件发布与激活码不能通过 MCP 完成**。用户要发布新固件或管理激活码时，明确告知只能在 <https://otaa.top> 控制台人工操作，不要尝试用现有工具拼凑。
- **免费档有配额**：设备 10 台、每分钟 60 次调用、每小时 60 次触发更新。用 `get_account_status` 查当前用量。
- **工具失败时 `content[0].text` 是给人看的中文说明，不含业务码**。业务码在控制台「MCP 调用记录」页查。

## 验证方式

接好之后按顺序确认三件事：

1. **能看到工具** —— `tools/list` 返回的条数与权限匹配：免费账号 7 个，付费账号 18 个，只读密钥里没有写工具。
2. **能调通** —— 调 `get_account_status`，返回套餐、到期时间、设备数与配额上限。
3. **写操作被正确拦截** —— 用只读密钥调 `trigger_ota_check`，应当返回 `SCOPE_FORBIDDEN`。拿到这个错误说明链路正常。

三项都符合预期即可正常使用。
