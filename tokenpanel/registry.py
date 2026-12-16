"""客户端注册表：界面标签、品牌色与能力声明。

前后端共用同一份元数据，避免「支持列表」散落在多个文件里各说各话。
仅包含静态展示信息，不含任何密钥或本机路径。
"""

from __future__ import annotations

# capabilities: usage(用量) / sessions(会话) / skills / mcp / prompts / plugins
CLIENTS: dict[str, dict] = {
    "claude": {
        "label": "Claude Code",
        "short": "Claude",
        "vendor": "Anthropic",
        "color": "#D97757",
        "capabilities": ["usage", "sessions", "skills", "mcp", "prompts", "plugins"],
        "note": "~/.claude/projects 逐次调用，含缓存读写与思考 token",
    },
    "codex": {
        "label": "Codex CLI",
        "short": "Codex",
        "vendor": "OpenAI",
        "color": "#10A37F",
        "capabilities": ["usage", "sessions", "skills", "mcp"],
        "note": "~/.codex/sessions 逐回合 token_count（自动扣减缓存命中）",
    },
    "dsh": {
        "label": "DeepSeek Harness",
        "short": "dsh",
        "vendor": "DeepSeek",
        "color": "#4D6BFE",
        "capabilities": ["usage", "sessions", "skills", "mcp"],
        "note": "~/.dsh/sessions 的 zstd 会话流，逐次调用",
    },
    "opencode": {
        "label": "OpenCode",
        "short": "OpenCode",
        "vendor": "OpenCode",
        "color": "#F97316",
        "capabilities": ["usage", "sessions", "skills", "mcp"],
        "note": "本地 opencode.db 的 message 表，原生 cost 字段",
    },
    "workbuddy": {
        "label": "WorkBuddy",
        "short": "WorkBuddy",
        "vendor": "腾讯",
        "color": "#22B8A7",
        "capabilities": ["usage", "sessions", "skills", "mcp"],
        "note": "会话 JSONL 逐次 rawUsage + 会话级 credit 快照",
    },
    "qoder-cn": {
        "label": "Qoder CN",
        "short": "Qoder CN",
        "vendor": "Qoder",
        "color": "#6C5CE7",
        "capabilities": ["usage", "sessions", "skills", "mcp", "plugins"],
        "note": "~/.qoder-cn/projects 逐次调用 + Credits 积分明细",
    },
    "qoder": {
        "label": "Qoder",
        "short": "Qoder",
        "vendor": "Qoder",
        "color": "#8B5CF6",
        "capabilities": ["usage", "sessions", "skills", "mcp", "plugins"],
        "note": "~/.qoder/projects（国际版），与国内版独立计量",
    },
    "zcode": {
        "label": "ZCode",
        "short": "ZCode",
        "vendor": "Z.ai",
        "color": "#0EA5E9",
        "capabilities": ["usage", "sessions", "mcp", "plugins"],
        "note": "~/.zcode/cli/db/db.sqlite → model_usage，含耗时与首字延迟",
    },
    "codebuddy": {
        "label": "CodeBuddy Code",
        "short": "CodeBuddy",
        "vendor": "腾讯",
        "color": "#2F7CF6",
        "capabilities": ["usage", "sessions", "skills", "mcp"],
        "note": "~/.codebuddy/projects 会话 JSONL 的 providerData.rawUsage",
    },
    "codebuddy-ide": {
        "label": "CodeBuddy IDE",
        "short": "CodeBuddy IDE",
        "vendor": "腾讯",
        "color": "#38BDF8",
        "capabilities": ["usage", "sessions"],
        "note": "CodeBuddyExtension 历史会话 index.json 的请求级 usage",
    },
    "copilot": {
        "label": "GitHub Copilot CLI",
        "short": "Copilot",
        "vendor": "GitHub",
        "color": "#6E7B8B",
        "capabilities": ["usage", "sessions", "skills", "mcp"],
        "note": "~/.copilot/session-state 的 session.usage_record 事件",
    },
    "gemini": {
        "label": "Gemini CLI",
        "short": "Gemini",
        "vendor": "Google",
        "color": "#4285F4",
        "capabilities": ["usage", "sessions", "mcp"],
        "note": "~/.gemini/tmp/*/chats 会话 JSON 的逐条 tokens",
    },
    "kimi": {
        "label": "Kimi Code",
        "short": "Kimi",
        "vendor": "Moonshot",
        "color": "#111827",
        "capabilities": ["usage", "sessions", "skills", "mcp"],
        "note": "~/.kimi-code/sessions 的 wire.jsonl 逐请求 usage",
    },
    "ccswitch": {
        "label": "CC Switch 代理日志",
        "short": "CC Switch",
        "vendor": "CC Switch",
        "color": "#14B8A6",
        "capabilities": ["usage"],
        "note": "~/.cc-switch/cc-switch.db 的请求日志，含耗时与首字延迟",
    },
    "trae": {
        "label": "Trae",
        "short": "Trae",
        "vendor": "字节跳动",
        "color": "#22C55E",
        "capabilities": [],
        "note": "用量在云端 Dashboard，本地仅配置与缓存",
    },
    "cursor": {
        "label": "Cursor",
        "short": "Cursor",
        "vendor": "Anysphere",
        "color": "#334155",
        "capabilities": [],
        "note": "用量在云端 Dashboard",
    },
    "windsurf": {
        "label": "Windsurf",
        "short": "Windsurf",
        "vendor": "Windsurf",
        "color": "#06B6D4",
        "capabilities": [],
        "note": "用量在云端 Dashboard",
    },
    "marvis": {
        "label": "Marvis",
        "short": "Marvis",
        "vendor": "腾讯",
        "color": "#F59E0B",
        "capabilities": [],
        "note": "本地日志未写入 usage",
    },
    "lingma": {
        "label": "通义灵码",
        "short": "Lingma",
        "vendor": "阿里云",
        "color": "#8B5CF6",
        "capabilities": [],
        "note": "本地无 token 记录",
    },
}

# 规范名：把同一产品的不同数据来源合并到同一个客户端名下
ALIASES = {
    "qoder_cn": "qoder-cn",
    "qoder-cn": "qoder-cn",
    "qoder": "qoder",
    "workbuddy_session": "workbuddy",
    "claude_session": "claude",
    "qodercn": "qoder-cn",
}

FALLBACK_COLORS = [
    "#D97757", "#10A37F", "#4D6BFE", "#F97316", "#22B8A7",
    "#6C5CE7", "#0EA5E9", "#2F7CF6", "#EC4899", "#84CC16",
]


def canonical(client: str) -> str:
    return ALIASES.get(client, client)


def label_of(client: str) -> str:
    if client.startswith("generic:"):
        return "通用·" + client[8:]
    meta = CLIENTS.get(client)
    return str(meta["label"]) if meta else client


def color_of(client: str) -> str:
    meta = CLIENTS.get(client)
    if meta:
        return str(meta["color"])
    # 稳定散列：同一未知客户端每次颜色一致
    n = sum(ord(c) for c in client)
    return FALLBACK_COLORS[n % len(FALLBACK_COLORS)]


def client_meta(client: str) -> dict:
    key = canonical(client)
    meta = CLIENTS.get(key)
    if meta:
        return {
            "id": key,
            "label": label_of(client),
            "short": meta.get("short", meta["label"]),
            "vendor": meta.get("vendor", ""),
            "color": color_of(client),
            "capabilities": list(meta.get("capabilities", [])),
            "note": meta.get("note", ""),
        }
    return {
        "id": client,
        "label": label_of(client),
        "short": label_of(client),
        "vendor": "",
        "color": color_of(client),
        "capabilities": [],
        "note": "",
    }


def all_clients() -> list[dict]:
    return [client_meta(k) for k in CLIENTS]
