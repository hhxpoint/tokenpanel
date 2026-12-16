"""路径与运行参数。

两种运行形态：
- 源码运行：以项目根目录为家目录
- PyInstaller 打包：以 exe 所在目录为家目录（可写、可携带），资源从 _MEIPASS 读

所有路径都允许用环境变量覆盖，方便测试与迁移。
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

HOME = Path.home()
FROZEN = bool(getattr(sys, "frozen", False))

# 打包后资源解压到 _MEIPASS；源码运行时就是项目根目录
BUNDLE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
# 可写目录：打包后放在 exe 旁边，源码运行时就是项目根
APP_HOME = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent.parent
ROOT = APP_HOME  # 兼容旧引用

WEB_DIR = (BUNDLE / "tokenpanel" / "web") if FROZEN else (Path(__file__).resolve().parent / "web")

DATA_DIR = Path(os.environ.get("TOKENPANEL_DATA", APP_HOME / "data"))
DB_PATH = DATA_DIR / "tokenpanel.db"
PRICING_PATH = Path(os.environ.get("TOKENPANEL_PRICING", APP_HOME / "pricing.json"))
CATALOG_PATH = Path(os.environ.get("TOKENPANEL_CATALOG", APP_HOME / "catalog.json"))
BLOG_CACHE = DATA_DIR / "blogs.json"

# 平台应用数据根目录（同一份代码在三大平台都能用）
_APPDATA = Path(os.environ.get("APPDATA", HOME / "AppData" / "Roaming"))
_LAPPDATA = Path(os.environ.get("LOCALAPPDATA", HOME / "AppData" / "Local"))
_APP_SUPPORT = HOME / "Library" / "Application Support"     # macOS
_XDG_DATA = HOME / ".local" / "share"                        # Linux
_XDG_CONFIG = HOME / ".config"


def first_existing(candidates: list[Path]) -> Path:
    """按优先级返回第一个存在的路径；都不存在时返回第一个候选（便于报错时展示）。

    换机器最容易出的问题是「客户端在哪里」这件事因平台而异，所以每个数据源
    都给多个候选位置，而不是写死一条路径。
    """
    for path in candidates:
        try:
            if path.exists():
                return path
        except OSError:
            continue
    return candidates[0]


def _source(env: str, candidates: list[Path]) -> Path:
    override = os.environ.get(env, "").strip()
    if override:
        return Path(override)
    return first_existing(candidates)


# 各客户端数据源位置：环境变量 > 第一个真实存在的位置 > 首选项
SOURCES = {
    "claude": _source("TP_CLAUDE_DIR", [
        HOME / ".claude" / "projects",
        _XDG_CONFIG / "claude" / "projects",
        _APP_SUPPORT / "Claude" / "projects",
    ]),
    "dsh": _source("TP_DSH_DIR", [
        HOME / ".dsh" / "sessions",
        _XDG_DATA / "dsh" / "sessions",
        _APP_SUPPORT / "dsh" / "sessions",
    ]),
    "codex": _source("TP_CODEX_DIR", [
        HOME / ".codex" / "sessions",
        _XDG_CONFIG / "codex" / "sessions",
        _APP_SUPPORT / "codex" / "sessions",
    ]),
    "opencode": _source("TP_OPENCODE_DB", [
        _XDG_DATA / "opencode" / "opencode.db",
        _APP_SUPPORT / "opencode" / "opencode.db",
        _APPDATA / "opencode" / "opencode.db",
        HOME / ".opencode" / "opencode.db",
    ]),
    "workbuddy": _source("TP_WORKBUDDY_DB", [
        HOME / ".workbuddy" / "workbuddy.db",
        _APP_SUPPORT / "WorkBuddy" / "workbuddy.db",
        _APPDATA / "WorkBuddy" / "workbuddy.db",
    ]),
    "workbuddy-projects": _source("TP_WORKBUDDY_DIR", [
        HOME / ".workbuddy" / "projects",
        _APP_SUPPORT / "WorkBuddy" / "projects",
        _APPDATA / "WorkBuddy" / "projects",
    ]),
    # 注意：Qoder 客户端自身会注入 QODER_CONFIG_DIR / QODERCN_CONFIG_DIR 指向当前版本，
    # 面板需要同时盘点国内版与国际版，所以只认面板自己的 TP_* 覆盖变量。
    "qoder-cn": _source("TP_QODER_CN_DIR", [
        HOME / ".qoder-cn",
        _APP_SUPPORT / "Qoder CN",
    ]),
    "qoder": _source("TP_QODER_DIR", [
        HOME / ".qoder",
        _APP_SUPPORT / "Qoder",
    ]),
    "zcode": _source("TP_ZCODE_DB", [
        HOME / ".zcode" / "cli" / "db" / "db.sqlite",
        _APP_SUPPORT / "ZCode" / "cli" / "db" / "db.sqlite",
    ]),
    "ccswitch": _source("TP_CCSWITCH_DB", [
        HOME / ".cc-switch" / "cc-switch.db",
        _APP_SUPPORT / "cc-switch" / "cc-switch.db",
    ]),
    "codebuddy": _source("CODEBUDDY_CONFIG_DIR", [
        HOME / ".codebuddy",
        _APP_SUPPORT / "CodeBuddy",
    ]),
    "codebuddy-ide": _source("TP_CODEBUDDY_IDE_DIR", [
        _LAPPDATA / "CodeBuddyExtension" / "Data",
        _APP_SUPPORT / "CodeBuddyExtension" / "Data",
        _XDG_DATA / "CodeBuddyExtension" / "Data",
    ]),
    "copilot": _source("TP_COPILOT_DIR", [
        HOME / ".copilot" / "session-state",
        _APP_SUPPORT / "Copilot" / "session-state",
    ]),
    "gemini": _source("TP_GEMINI_DIR", [
        HOME / ".gemini",
        _APP_SUPPORT / "Gemini",
    ]),
    "kimi": _source("KIMI_CODE_HOME", [
        HOME / ".kimi-code",
        _XDG_CONFIG / "kimi-code",
        _APP_SUPPORT / "Kimi Code",
    ]),
}

# 服务端与探索页面共用的「配置根目录」（技能 / MCP / 插件的来源）
CONFIG_ROOTS = {
    "claude": HOME / ".claude",
    "codex": HOME / ".codex",
    "dsh": HOME / ".dsh",
    "opencode": _XDG_CONFIG / "opencode",
    "workbuddy": HOME / ".workbuddy",
    "qoder-cn": SOURCES["qoder-cn"],
    "qoder": SOURCES["qoder"],
    "zcode": HOME / ".zcode" / "cli",
    "codebuddy": SOURCES["codebuddy"],
    "codebuddy-ide": Path(_LAPPDATA / "CodeBuddyExtension"),
    "copilot": HOME / ".copilot",
    "gemini": SOURCES["gemini"],
    "kimi": SOURCES["kimi"],
}

# 全量重扫的阈值：单文件超过这个大小就跳过（防止误读巨大文件卡死）。
MAX_FILE_BYTES = int(os.environ.get("TP_MAX_FILE_BYTES", 512 * 1024 * 1024))

# 关闭通用探测器（只用专用 adapter）。设置 TP_DISABLE_GENERIC=1 生效。
DISABLE_GENERIC = os.environ.get("TP_DISABLE_GENERIC", "").strip().lower() in ("1", "true", "yes")


def is_writable() -> tuple[bool, str]:
    """真实写入探测。os.access 在 Windows 上不可靠，必须实际落盘一次。"""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        probe = DATA_DIR / ".write-probe"
        probe.write_bytes(b"ok")
        probe.unlink()
        return True, ""
    except OSError as exc:
        return False, str(exc)


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    bundled = BUNDLE / "pricing.json"
    if bundled.exists() and bundled.resolve() == PRICING_PATH.resolve():
        return
    if not PRICING_PATH.exists():
        # 首次运行：把内置价格表复制到可写目录供用户修改
        try:
            shutil.copyfile(bundled, PRICING_PATH)
        except OSError:
            pass
        _sync_catalog()
        return
    # 已存在：只补充新版本新增的模型，绝不覆盖用户改过的价格
    _merge_pricing(bundled, PRICING_PATH)
    _sync_catalog()


def _sync_catalog() -> None:
    """价格总表随版本更新：内置版本更新时覆盖，否则保留本地。

    与 pricing.json 不同，catalog.json 是只读参考数据，不存在「用户自定义价格」，
    所以按 _meta.updated 比较新旧，新版本直接覆盖，保证价格不会停留在旧版。
    """
    import json

    bundled = BUNDLE / "catalog.json"
    if not bundled.exists() or bundled.resolve() == CATALOG_PATH.resolve():
        return
    target = Path(CATALOG_PATH)
    try:
        if not target.exists():
            shutil.copyfile(bundled, target)
            return
        new_meta = json.loads(bundled.read_text(encoding="utf-8")).get("_meta", {})
        old_meta = json.loads(target.read_text(encoding="utf-8")).get("_meta", {})
        if str(new_meta.get("updated", "")) > str(old_meta.get("updated", "")):
            shutil.copyfile(bundled, target)
    except (OSError, json.JSONDecodeError):
        pass


def _merge_pricing(bundled: Path, user: Path) -> None:
    import json

    try:
        base = json.loads(bundled.read_text(encoding="utf-8"))
        current = json.loads(user.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return

    changed = False
    models = current.setdefault("models", {})
    for name, price in base.get("models", {}).items():
        if name not in models:
            models[name] = price
            changed = True

    sources = current.setdefault("_sources", {})
    for name, note in base.get("_sources", {}).items():
        if name not in sources:
            sources[name] = note
            changed = True

    # 积分换算配置：补齐老版本 pricing.json 缺失的官方口径，但不覆盖用户已选方案
    base_credits = base.get("credits")
    if isinstance(base_credits, dict):
        cur_credits = current.get("credits")
        if not isinstance(cur_credits, dict):
            current["credits"] = base_credits
            changed = True
        else:
            for key, val in base_credits.items():
                if key.startswith("_"):
                    if key not in cur_credits:
                        cur_credits[key] = val
                        changed = True
                    continue
                if not isinstance(val, dict):
                    continue
                if not isinstance(cur_credits.get(key), dict):
                    cur_credits[key] = val
                    changed = True
                    continue
                target = cur_credits[key]
                for pname, plan in (val.get("plans") or {}).items():
                    target.setdefault("plans", {})
                    if isinstance(target["plans"], dict) and pname not in target["plans"]:
                        target["plans"][pname] = plan
                        changed = True
                for pname, plan in (val.get("plans") or {}).items():
                    # 计划说明与来源随版本更新（保留用户的价格修改不动）
                    if isinstance(target.get("plans"), dict) and isinstance(target["plans"].get(pname), dict):
                        for meta_key in ("source", "validity", "note"):
                            if meta_key in plan and meta_key not in target["plans"][pname]:
                                target["plans"][pname][meta_key] = plan[meta_key]
                                changed = True
                for meta_key in ("label", "currency", "sources"):
                    if meta_key not in target and meta_key in val:
                        target[meta_key] = val[meta_key]
                        changed = True
                if "plan" not in target and "plan" in val:
                    target["plan"] = val["plan"]
                    changed = True
                if "custom_price" not in target:
                    target["custom_price"] = val.get("custom_price")
                    changed = True

    if changed:
        try:
            user.write_text(
                json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        except OSError:
            pass
