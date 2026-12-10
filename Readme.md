# OTAA MCP Server

<p align="center">
  <img src="./icon.png" width="128" alt="OTAA MCP Server" />
</p>

把 ESP32 / ESP8266 设备的 **OTA 固件升级、设备管理与远程命令下发**能力，以 MCP（Model Context Protocol）Server 的形式提供给 AI 助手与自动化平台。

- 传输：Streamable HTTP（JSON-RPC 2.0 over HTTP POST）
- 协议版本：`2025-06-18`
- 公共端点：`https://otaa.top/mcp`

> 固件**发布**与**激活码**不下放给 MCP，只能在管理控制台人工完成。

---

## 服务配置

```json
{
  "mcpServers": {
    "otaa": {
      "type": "streamable-http",
      "url": "https://otaa.top/mcp",
      "headers": {
        "Authorization": "Bearer ot_xxxxxxxxxxxxxxxxxxxxxxxx"
      }
    }
  }
}
```

鉴权走请求头，二选一：

```
Authorization: Bearer ot_xxxxxxxxxxxxxxxxxxxxxxxx
```

```
X-API-Key: ot_xxxxxxxxxxxxxxxxxxxxxxxx
```

---

## 使用指引

### 1. 获取 API Key

1. 打开 <https://otaa.top>，注册并登录。
2. 进入控制台「MCP 接入 → API 密钥」页。
3. 点创建，填写名称、scopes（`read` / `write`，逗号分隔）、可选的过期时间。
4. **明文密钥只在创建时显示一次**，形如 `ot_xxxxxxxxxxxxxxxxxxxxxxxx`。服务端只存 SHA-256，丢了只能删掉重建。

### 2. 配到客户端

不同客户端的字段名不一样，按下表对齐：

| 客户端 | 配置文件 | 远程服务器字段 |
|---|---|---|
| Qoder | 连接器 → 添加 → 手动填写配置 | `type: "streamable-http"` + `url`，Headers 填 `Authorization: Bearer ot_xxx` |
| Cursor | `.cursor/mcp.json`（项目）/ `~/.cursor/mcp.json`（全局） | `url` + `headers` |
| VS Code Copilot | `.vscode/mcp.json` | 外层是 `servers` **不是** `mcpServers`，`type: "http"` |
| Windsurf | `~/.codeium/windsurf/mcp_config.json` | `serverUrl`（**不是** `url`） |
| OpenCode | `opencode.jsonc` | `type: "remote"` + `url` + `headers` |
| Codex / ChatGPT 桌面 | `~/.codex/config.toml` | `[mcp_servers.<name>]`，`url` + `http_headers` |
| Claude Desktop | `claude_desktop_config.json` | 只支持 stdio，需用 `mcp-remote` 桥接 |

#### Cursor

```json
{
  "mcpServers": {
    "otaa": {
      "url": "https://otaa.top/mcp",
      "headers": {
        "Authorization": "Bearer ${env:OTAA_API_KEY}"
      }
    }
  }
}
```

`${env:NAME}` 是 Cursor 的插值语法，密钥放 shell profile（`export OTAA_API_KEY=ot_xxx`）而不是写进配置文件。改完要完全退出重启 Cursor，只保存文件不生效。

#### VS Code Copilot

```json
{
  "servers": {
    "otaa": {
      "type": "http",
      "url": "https://otaa.top/mcp",
      "headers": {
        "Authorization": "Bearer ot_xxxxxxxxxxxxxxxxxxxxxxxx"
      }
    }
  }
}
```

#### Windsurf

```json
{
  "mcpServers": {
    "otaa": {
      "serverUrl": "https://otaa.top/mcp",
      "headers": {
        "Authorization": "Bearer ot_xxxxxxxxxxxxxxxxxxxxxxxx"
      }
    }
  }
}
```

#### OpenCode

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "otaa": {
      "type": "remote",
      "url": "https://otaa.top/mcp",
      "enabled": true,
      "headers": {
        "Authorization": "Bearer ot_xxxxxxxxxxxxxxxxxxxxxxxx"
      }
    }
  }
}
```

#### Claude Desktop（需桥接）

Claude Desktop 只支持本地 stdio，用 `mcp-remote` 把远程 Streamable HTTP 桥成 stdio（需本机有 Node.js）：

```json
{
  "mcpServers": {
    "otaa": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "https://otaa.top/mcp",
        "--transport",
        "http-only",
        "--header",
        "Authorization: Bearer ot_xxxxxxxxxxxxxxxxxxxxxxxx"
      ]
    }
  }
}
```

`--transport http-only` 是必须的：服务端不提供 SSE 端点，`mcp-remote` 探测 SSE 会失败。

### 3. 接入自检

配好之后先确认能看到工具列表，再确认能调通。`tools/list` 只返回当前密钥**生效权限**内的工具：FREE 账号只看到 7 个，只读密钥看不到任何写工具。

```bash
KEY=ot_xxxxxxxxxxxxxxxxxxxxxxxx
BASE=https://otaa.top

# 1) initialize，从响应头拿 Mcp-Session-Id
curl -sS -D - -X POST "$BASE/mcp" \
  -H "Authorization: Bearer $KEY" \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl","version":"1.0"}}}'

# 2) 通知 initialized（无 id）
curl -sS -X POST "$BASE/mcp" \
  -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H "Mcp-Session-Id: $SESSION" \
  -d '{"jsonrpc":"2.0","method":"notifications/initialized"}'

# 3) 工具列表
curl -sS -X POST "$BASE/mcp" \
  -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H "Mcp-Session-Id: $SESSION" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'

# 4) 调用工具
curl -sS -X POST "$BASE/mcp" \
  -H "Authorization: Bearer $KEY" -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H "Mcp-Session-Id: $SESSION" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_account_status","arguments":{}}}'
```

响应可能是 `text/event-stream`，JSON-RPC 负载在最后一行的 `data:` 里。

返回里带 `PLAN_UPGRADE_REQUIRED` 或 `SCOPE_FORBIDDEN` 说明鉴权链路是通的，只是权限不够——这属于预期结果，不是接入失败。

---

## 工具清单

### FREE（7 个）

| 工具 | 写 | 参数 | 返回 |
|---|---|---|---|
| `list_devices` | 否 | `page`, `size` | `{total,page,size,items[]}` |
| `get_device` | 否 | `deviceId` | 设备详情 |
| `list_device_types` | 否 | — | 数组 |
| `list_firmware` | 否 | `deviceTypeId?`, `page`, `size` | `{total,page,size,items[]}` |
| `list_ota_records` | 否 | `deviceId?`, `page`, `size` | `{total,page,size,items[]}` |
| `trigger_ota_check` | **是** | `deviceId` | `{deviceId,forceUpdate,message}` |
| `get_account_status` | 否 | — | 套餐、到期时间、设备数与各项配额上限 |

`page` 从 1 开始，默认 1；`size` 默认 20，最大 100。设备出参**不含** `deviceToken`，固件出参**不含**服务端文件路径。

### PRO（11 个）

| 工具 | 写 | 参数 |
|---|---|---|
| `list_command_templates` | 否 | — |
| `get_command_template` | 否 | `templateId` |
| `list_command_batches` | 否 | `page`, `size` |
| `get_command` | 否 | `commandId` |
| `list_device_commands` | 否 | `deviceId`, `page`, `size` |
| `get_device_logs` | 否 | `deviceId`, `date?`(默认今天), `keyword?`, `page`, `size` |
| `dispatch_command` | **是** | `templateId`, `targetType`(device/device_type/all), `deviceIds?`, `deviceTypeIds?`, `params`, `idempotencyKey?` |
| `cancel_command` | **是** | `commandId` |
| `cancel_batch` | **是** | `batchId` |
| `retry_failed_batch` | **是** | `batchId` |
| `update_device_name` | **是** | `deviceId`, `name`（≤64 字符） |

`dispatch_command` 说明：

- `requiresUpload=true`（需要上传附件）的模板会被拒绝，返回 `UPLOAD_NOT_SUPPORTED`，只能在控制台操作。
- `params` 可以传对象（服务端序列化为 JSON）或直接传 JSON 字符串，需符合模板的 `paramsSchema`。
- `idempotencyKey`：10 分钟内相同 key 重复调用只真正下发一次，重复调用返回首次结果并带 `"duplicate": true`。

---

## 权限模型

生效权限 = min(用户套餐, 密钥 scopes)。

| 维度 | 说明 |
|---|---|
| 套餐 | `FREE` 只见 FREE 工具；`PRO` 见全部。PRO 到期实时降级（不依赖定时任务） |
| scopes | `read` 只能调用只读工具；`write` 才能调用写工具 |

拦截点有两处：`tools/list` 按权限过滤（看不到的工具不会出现在列表里），`tools/call` 再校验一次（防止按名字硬调）。

`tools/call` 的校验顺序是：JSON Schema → 套餐（PRO）→ scope → 业务逻辑。所以只读密钥调用写工具时，如果参数本身不合法，先看到的是 schema 报错而不是 `SCOPE_FORBIDDEN`；参数合法才会走到 scope 拦截。

## 配额

| 项 | FREE | PRO | 说明 |
|---|---|---|---|
| 设备上限 | 10 台 | 不限 | 注册新设备时校验 |
| 每分钟调用（RPM） | 60 | 600 | 取 min(密钥自身上限, 套餐上限) |
| 每小时触发更新 | 60 次 | 不限 | MCP 与控制台**共用同一个计数桶**；设备自身轮询 `/api/device/ota/check` 不计入 |

配额计数在 Redis；Redis 故障时放行（免费配额是成本控制，不是安全边界）。

---

## 错误

工具执行失败统一以 `isError: true` 的 tool result 返回，**`content[0].text` 是给人看的中文说明，不含业务码**。业务码落在审计日志里，在控制台「MCP 调用记录」页可见。

| code | 含义 |
|---|---|
| `INVALID_API_KEY` | 密钥无效/禁用/过期（HTTP 401，不走 tool result） |
| `SCOPE_FORBIDDEN` | 只读密钥调用了写工具 |
| `PLAN_UPGRADE_REQUIRED` | 工具需要 PRO 套餐 |
| `RATE_LIMIT_EXCEEDED` | 每分钟调用超限 |
| `HOURLY_QUOTA_EXCEEDED` | 每小时触发更新超限 |
| `DEVICE_QUOTA_EXCEEDED` | 设备数达套餐上限 |
| `INVALID_ARGUMENT` | 业务层参数错误（如名称超长、`params` 无法序列化为 JSON） |
| `UPLOAD_NOT_SUPPORTED` | 模板需要上传附件 |
| `DEVICE_NOT_FOUND` / `FIRMWARE_NOT_FOUND` | 资源不存在或不属于当前账号 |

**缺必填参数或类型不对不会返回 `INVALID_ARGUMENT`。** 这类错误由 MCP SDK 的 JSON Schema 校验在进入业务逻辑之前拦下，文本形如：

```
Tool (get_device) input validation failed: Validation failed: JSON schema validation errors: [: required property 'deviceId' not found]
```

注意 `deviceId` 等 ID 类参数在 schema 里是**字符串**（形如 `esp32-s3_<chipid>`），传整数会被 schema 拒绝。

---

## 安全边界

- **固件发布与激活码不下放**，MCP 只提供查询与受控的写操作，高风险动作留在控制台人工闸门内。
- 密钥明文只在创建时返回一次，服务端只存 SHA-256。
- 每次工具调用都落审计日志（工具名、入参截断到 1KB、结果、业务码、耗时、密钥前缀），默认保留 90 天。
- MCP 端点只接受 HTTPS，密钥走 Bearer，不走明文公网。
- 设备出参不含 `deviceToken`，固件出参不含服务端文件路径。

---

## 链接

- 控制台：<https://otaa.top>
- 服务条款：<https://otaa.top/terms>
- 隐私政策：<https://otaa.top/privacy>
