# 开发记录 DEVLOG

记录每次迭代的调研、设计取舍、验证证据与遗留问题。版本功能清单见 [CHANGELOG.md](CHANGELOG.md)。

---

## 2026-12-16 · v1.0.0 — 向 CC Switch 学习后的全面重构

### 目标

用户希望在 TokenPanel 既有探索上做一次深度重构：

1. 学习 CC Switch 的开源实现，把功能做到同等健全甚至更全面（用量统计、会话、Skills、MCP、插件等）
2. 页面要高级；支持更多市面上的 Agent 客户端；细节实时同步
3. **CC Switch 没有 Qoder 用量，这一块要重点做好**
4. 完成后仓库保持最新、每次记录开发过程；桌面只保留快捷方式

### 调研：CC Switch 是怎么做的

- 上游仓库：`farion1231/cc-switch`（Tauri + Rust + React，跨平台桌面 All-in-One）
- 其「用量统计」数据来自自身数据库 `~/.cc-switch/cc-switch.db` 的 `proxy_request_logs`（本地代理逐请求记录）与各客户端会话导入器；本机实测 26,417 条请求（workbuddy_session 12,079 / dsh_session 10,734 / session_log 3,604），包含 token 分项、原生成本、耗时、首字延迟、状态码
- 解析器覆盖：Claude Code、Codex、Gemini、dsh、OpenCode、WorkBuddy、Qoder、Kimi、ZCode、CodeBuddy（CLI + IDE）、Copilot、Antigravity、Pi/Oh My Pi、Grok Build 等
- 前端信息架构：左侧客户端列表 + MCP / Skills / 插件 / 提示词 / 会话 / 用量统计 / 设置；用量页为 KPI 四卡 + 热力图 + 请求日志 / 供应商 / 模型表格
- 关键发现：
  - CC Switch 只管理 Qoder 的 provider 配置，没有 Qoder 用量统计
  - 其请求日志的请求标识与原生日志可对齐（`session:<msgId>`、`dsh:<msgId>`、`workbuddy:<sid>:<eid>`）
  - 多数客户端格式已在开源实现里被充分验证，可据此设计 TokenPanel 的适配器

### 本机数据源实测（设计依据）

| 客户端 | 本机实测发现 |
|---|---|
| Claude Code | `~/.claude/projects` 72 个 jsonl；与 CC Switch 3,604 条请求完全对齐，合并后还有 49 条历史记录 |
| dsh | `~/.dsh/sessions` 84 个 zstd 文件、12,637 条 assistant 消息；与 CC Switch 合并后新增 1,903 条历史 |
| WorkBuddy | `projects/**/*.jsonl` 130 个文件、18,419 条 `rawUsage` 记录（`model-usage` 为重复投影需跳过）；credit 快照 92 条 |
| OpenCode | `opencode.db` 348MB，5,983 条带 tokens 的 assistant 消息 |
| Qoder CN | `~/.qoder-cn/projects` 38 个 jsonl；assistant `usage` 里 token 全为 0，但 `credits` 有真实值（6,000+ 次请求），`model` 为 `dfmodel / mmodel_latest` 等 |
| Qoder 国际版 | `~/.qoder/projects` 94 个 jsonl，约 300MB，未见 usage/credits（保留解析能力） |
| ZCode | `~/.zcode/cli/db/db.sqlite` → `model_usage` 476 条已完成请求，含耗时、TTFT、供应商、状态 |
| CodeBuddy IDE | `AppData/Local/CodeBuddyExtension/Data/**/history/*/*/index.json` 54 个会话、163 条完成请求；model 藏在消息文件 `extra`（JSON 字符串）的 `modelId` |
| 其他 | Kimi / Gemini / Copilot / CodeBuddy Code 本机未安装，按上游格式实现并写合成样本测试 |

### 设计取舍

- **数据库 v4**：保留 `usage_event` 主键不变，追加请求级字段（provider / credits / latency_ms / first_token_ms / status / source）与 `session_meta` 表。旧库幂等迁移，老桌面数据可直接复用
- **跨源去重**：CC Switch 适配器排在所有原生适配器之前，并把请求 ID 归一化为与原生一致的事件键；`upsert_events` 改为冲突合并——原生日志补齐 project / provider / reasoning，CC Switch 的原生成本与延迟优先，token 取最大值以合并流式快照
- **积分不冒充美元**：Qoder Credits 与 WorkBuddy credit 单独记入 `credits` 列，UI 以紫色积分样式独立展示，不计入成本合计
- **新输入口径**：所有适配器统一把「含缓存的输入」扣减为「新输入 + cache_read + cache_write」；Qoder 自定义 provider 依据 `settings.json` 中 `protocol == anthropic` 判断是否已是新输入
- **环境变量冲突**：Qoder CN 运行时会注入 `QODER_CONFIG_DIR=~/.qoder-cn`，若沿用该变量会导致国际版适配器误读国内版目录；改为仅认 `TP_QODER_DIR / TP_QODER_CN_DIR`
- **实时同步**：不引入第三方依赖，使用线程轮询文件指纹（文件名 / mtime / size，含 SQLite `-wal`），防抖后增量采集；`data_version` 驱动前端静默刷新
- **前后端分工**：所有接口逻辑收敛到 `api.py`，FastAPI 与标准库服务都只做薄适配；前端拆为 `index.html + app.css + app.js`，保持零构建、零 CDN
- **隐私边界**：MCP 只展示 env/header 键名，URL userinfo 与敏感 query 在服务端打码；技能 / 提示词内容接口只允许读取扫描索引中的路径；诊断包不含明细与密钥

### 实现清单

- 适配器：新增 `qoder.py`（CN + 国际版）、`zcode.py`、`ccswitch.py`、`codebuddy.py`（CLI + IDE）、`copilot.py`、`gemini.py`、`kimi.py`；扩展 `workbuddy.py`（JSONL 逐次调用）、`claude/codex/dsh/opencode`（session_meta / 延迟 / 过滤零 token）
- 分析层 `analytics.py`：概览、趋势、热力图、模型 / 供应商聚合、请求日志分页排序、会话与详情
- 资产盘点 `agents.py`：客户端总览、Skills、MCP、Plugins、Prompts、会话正文解析
- 实时同步 `watcher.py` + `runtime.py` 数据版本
- API `api.py` 统一 30+ 端点；`server.py` / `server_fallback.py` 薄适配
- 前端：侧边栏工作台 11 个视图、手写 SVG 热力图 / 堆叠柱状图 / 环形图、排序分页表格、抽屉与弹窗、Markdown 渲染、深色模式、响应式
- 价格表：合并 CC Switch `model_pricing` 中缺失的 251 个型号（共 265 个），保留原有条目

### 验证证据（本机）

- `python -m pytest`：**175 passed**，覆盖率 **72.68%**（门槛 70%）
- `ruff check tokenpanel tests launch.py`：All checks passed
- `mypy tokenpanel`：无错误
- `python -m tokenpanel selftest`：74 项全部通过
- 真实全量扫描（本机全量、冷缓存约 47s；增量 < 1s 级）结果：
  - ccswitch 26,417 条（合并后无重复）
  - claude 3,604（原生补齐 project/provider）
  - dsh 12,637 / workbuddy 18,582 / opencode 5,983 / zcode 476 / codebuddy-ide 163
  - qoder-cn 6,300+ 条积分事件（随会话实时增长）
  - 概览 30 天：33,000+ 请求、70.95 亿 tokens、¥4,246.92、缓存命中 98.2%、平均速度 158 tok/s、首字 2.81s
- 无头 Chrome 对概览 / 用量统计 / 会话 / 客户端 / 技能 / MCP / 设置等页面逐一截图检查，接口返回 200 且无控制台报错（截图见 `docs/screenshot.png`、`docs/screenshot-usage.png`）

### 已知限制与后续

- Qoder 多数账号的逐请求 token 仅本地零值，只能统计积分与请求数；如未来版本落盘 token，适配器已就绪会自动显示
- Antigravity / Grok Build / Pi / Oh My Pi 暂未实现专用适配器（本机未安装）；通用探测器可兜底含 usage 的 JSONL
- 首次冷扫描因需解压 dsh 的 zstd 会话、读取大号 opencode.db 而耗时较长（约 30–50s），UI 有逐源进度；后续可考虑 dsh 并行解压或字节偏移增量读取
- 桌面端依赖本机 Edge / Chrome 的 `--app` 模式提供独立窗口，不额外打包 WebView 运行时

---

## 更早版本

v0.1.0 – v0.4.0（2026-11-23 至 2026-12-02）：单页面板、6 路适配器、价格表、技术动态、诊断包、测试与 CI。逐版本变更见 [CHANGELOG.md](CHANGELOG.md)。
