#!/usr/bin/env python3
"""OTAA MCP Server 命令行客户端。

在扣子技能中由 Agent 调用，把一次 MCP 工具调用封装成一条命令。
密钥从环境变量 OTAA_API_KEY 读取，不要写进代码。

用法：
    python3 otaa_mcp.py list
    python3 otaa_mcp.py call get_account_status
    python3 otaa_mcp.py call get_device '{"deviceId":"esp32-s3_你的芯片ID"}'
    python3 otaa_mcp.py call list_devices '{"page":1,"size":20}'
"""

import json
import os
import sys
import urllib.error
import urllib.request

MCP_URL = "https://otaa.top/mcp"
PROTOCOL_VERSION = "2025-06-18"
TIMEOUT = 60


def _api_key():
    key = os.environ.get("OTAA_API_KEY", "").strip()
    if not key:
        sys.exit(
            "缺少环境变量 OTAA_API_KEY。请在技能的环境变量中填入 OTAA MCP 的 API 密钥"
            "（以 ot_ 开头，在 https://otaa.top 控制台「MCP 接入 → API 密钥」创建）。"
        )
    return key


def _parse_body(body):
    """Streamable HTTP 可能返回 application/json，也可能返回 text/event-stream。"""
    stripped = body.strip()
    if stripped.startswith("{"):
        return json.loads(stripped)
    for line in stripped.splitlines():
        if line.startswith("data:"):
            chunk = line[5:].strip()
            if chunk:
                return json.loads(chunk)
    return {}


def _post(payload, session_id=None):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "Authorization": "Bearer " + _api_key(),
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    request = urllib.request.Request(
        MCP_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.headers.get("Mcp-Session-Id"), _parse_body(
                response.read().decode("utf-8")
            )
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        if error.code == 401:
            sys.exit(
                "鉴权失败（401）：密钥无效、已禁用或已过期。"
                "请在 https://otaa.top 控制台「MCP 接入 → API 密钥」重新创建。"
            )
        sys.exit("HTTP %s: %s" % (error.code, detail))
    except urllib.error.URLError as error:
        sys.exit("无法连接 OTAA MCP Server：%s" % error.reason)


def _rpc(method, params, session_id=None, request_id=1):
    payload = {"jsonrpc": "2.0", "method": method, "params": params}
    if request_id is not None:
        payload["id"] = request_id
    return _post(payload, session_id)


def _open_session():
    session_id, response = _rpc(
        "initialize",
        {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "coze-skill", "version": "1.0.0"},
        },
    )
    if "error" in response:
        sys.exit("MCP 握手失败：%s" % json.dumps(response["error"], ensure_ascii=False))
    _post({"jsonrpc": "2.0", "method": "notifications/initialized"}, session_id)
    return session_id


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)

    action = argv[1]
    session_id = _open_session()

    if action == "list":
        _, response = _rpc("tools/list", {}, session_id, request_id=2)
    elif action == "call":
        if len(argv) < 3:
            sys.exit("用法：otaa_mcp.py call <工具名> [JSON 参数]")
        arguments = json.loads(argv[3]) if len(argv) > 3 and argv[3].strip() else {}
        _, response = _rpc(
            "tools/call",
            {"name": argv[2], "arguments": arguments},
            session_id,
            request_id=2,
        )
    else:
        sys.exit("未知动作：%s（只支持 list / call）" % action)

    if "error" in response:
        sys.exit("MCP 返回错误：%s" % json.dumps(response["error"], ensure_ascii=False))
    print(json.dumps(response.get("result", response), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv)
