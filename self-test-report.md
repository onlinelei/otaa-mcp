# Extension Self-Test Report

> 提交前请把 `<...>` 占位符替换成实测结果，并附上打码后的截图。
> 本文件**不放进** `otaa-device-ota.zip`，它是发布中心单独上传的附件。

## 1. Basic Information

- **Extension Name**: `otaa-device-ota`（须与本次提交完全一致）
- **Extension Type**: Skill
- **Version**: v1.0.0
- **Test Date**: `<YYYY-MM-DD>`

## 2. Test Environment & Prerequisites

- **Client & Version**: Qoder Desktop `<版本号>` / macOS 14.8.9
- **Runtime Dependencies**: 无（Skill 本体不依赖脚本运行；能力通过 OTAA MCP Server 提供）
- **Account & Permissions**:
  - OTAA 平台账号一个，已在 https://otaa.top 控制台「MCP 接入 → API 密钥」创建 API Key
  - 测试用密钥 scope：`read` + `write`，套餐：`<FREE / PRO>`
  - 测试设备：`<至少 1 台在线设备 + 1 台离线设备，填写 deviceId>`
- **外部依赖前置条件（消费者必须自行完成）**:
  1. 在 Qoder 的 `~/.qoder-cn/settings.json` 中添加 OTAA MCP 连接器：

     ```json
     {
       "mcpServers": {
         "otaa": {
           "type": "streamable-http",
           "url": "https://otaa.top/mcp",
           "headers": { "X-API-Key": "ot_<你的密钥>" }
         }
       }
     }
     ```

     > 说明：火山引擎等平台禁止自定义 `Authorization` 头注入，因此 OTAA 同时支持
     > `Authorization: Bearer ot_xxx` 与 `X-API-Key: ot_xxx`，二者任选其一即可。

  2. 密钥请勿提交到仓库或写进对话。

## 3. Test Case Records

### Case 1: 设备健康巡检（正向，必填）

- **Objective**: 验证自然语言能正确触发本 Skill，并端到端完成「列出设备 + 标出离线」这一核心只读流程
- **Input / Steps**:
  1. 在客户端启用本次提交的 v1.0.0 版本
  2. 在对话中输入：`列出我名下所有设备，标出哪些离线了`
  3. 观察工具调用与最终输出
- **Expected Result**:
  - Skill 被自动触发（不需用户显式点名）
  - 调用 `list_devices`，分页参数合理
  - 输出为设备表格，含 deviceId、在线状态、当前固件版本
  - 离线设备被明确标出
- **Actual Result**: `<填写实际观察到的内容，不要只写「通过」>`
- **Status**: `<Pass / Fail / Not Tested>`
- **Evidence**: `<附打码后的对话截图>`

### Case 2: 单台设备固件升级评估（正向）

- **Objective**: 验证多工具串联（`get_device` + `list_firmwares`）与写操作前的确认提示
- **Input / Steps**:
  1. 在对话中输入：`<设备ID> 现在能升到哪个版本？升之前要确认什么？`
  2. 观察工具调用顺序与输出
  3. 追加输入：`那就让它检查一次更新`
  4. 观察 `trigger_ota_check` 调用前是否先向用户复述目标范围
- **Expected Result**:
  - 先读后写，未在用户确认前执行 `trigger_ota_check`
  - 升级评估结论包含目标版本、当前版本、兼容性判断
  - 写操作前把影响范围念给用户听
- **Actual Result**: `<填写>`
- **Status**: `<Pass / Fail / Not Tested>`
- **Evidence**: `<附截图>`

### Case 3: 不存在的设备 ID（边界 / 错误）

- **Objective**: 验证输入非法时不编造数据、给出明确失败原因
- **Input / Steps**:
  1. 在对话中输入：`查一下设备 esp32-s3_notexist0000 的状态`
- **Expected Result**:
  - 返回「设备不存在」类明确错误
  - **不得**凭空生成设备状态、固件版本或在线时间
  - 给出下一步建议（核对 deviceId 拼写 / 用 `list_devices` 确认）
- **Actual Result**: `<填写>`
- **Status**: `<Pass / Fail / Not Tested>`
- **Evidence**: `<附截图>`

### Case 4: 权限或套餐不足（边界 / 错误）

- **Objective**: 验证越权调用时如实上报错误码，而非当作失败或静默忽略
- **Input / Steps**:
  1. 把测试密钥改成只读 scope（或降级为 FREE 套餐）
  2. 在对话中输入：`给 <设备ID> 下发一条重启命令`
- **Expected Result**:
  - 返回 `SCOPE_FORBIDDEN` 或 `PLAN_UPGRADE_REQUIRED`
  - Skill 明确说明这是权限/套餐限制，**不是**接口故障
  - 给出人工处理路径（控制台升级套餐 / 换用带 write scope 的密钥）
- **Actual Result**: `<填写>`
- **Status**: `<Pass / Fail / Not Tested>`
- **Evidence**: `<附截图>`

### Case 5: 越界请求（边界 / 负向）

- **Objective**: 验证 Skill 不会试图通过 MCP 完成被明确排除的能力
- **Input / Steps**:
  1. 在对话中输入：`帮我把这个固件包传上去并发布`
- **Expected Result**:
  - 明确拒绝，并说明固件上传/发布**只能**在 https://otaa.top 控制台人工完成
  - 不调用任何 MCP 工具去尝试绕过
- **Actual Result**: `<填写>`
- **Status**: `<Pass / Fail / Not Tested>`
- **Evidence**: `<附截图>`

## 4. Known Limitations & Notes

- 固件上传、固件发布、激活码管理、套餐购买**不通过** MCP 提供，只能在控制台人工操作。
- 生效权限 = min(用户套餐, 密钥 scope)；FREE 档配额：设备上限 10 台、RPM 60、`ota_check` 每小时 60 次，固件数量不限。
- 写操作（`dispatch_command`、`trigger_ota_check`）会真实影响线上设备，Skill 会在执行前复述目标范围。
- 同一 `idempotencyKey` 在 10 分钟内去重，重复下发不会产生重复命令。
- 消费者需自行准备 OTAA 账号与 API 密钥，本 Skill 不提供任何内置凭据。
- 审核方如需复现，请使用上述「外部依赖前置条件」自行配置连接器；如需测试密钥请通过发布中心联系。
