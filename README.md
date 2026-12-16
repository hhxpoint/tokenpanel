# TokenPanel

[![CI](https://github.com/hhxpoint/tokenpanel/actions/workflows/ci.yml/badge.svg)](https://github.com/hhxpoint/tokenpanel/actions/workflows/ci.yml)

**自动检索本机所有 AI 客户端，把散落各处的 token 用量、成本、会话与 Agent 资产汇总到一个本地面板。**

![面板截图](docs/screenshot.png)

你同时用着 Claude Code、Codex、OpenCode、dsh、Qoder、WorkBuddy、ZCode、CodeBuddy、Gemini CLI、Kimi Code……每家的数据都躺在自己的目录里，格式互不兼容，官方面板各看各的。TokenPanel 把它们统一采集、去重、按同一口径量化，并给出完整的 Agent 工作台：**用量统计、请求日志、热力图、会话回放、技能 / MCP / 插件 / 提示词盘点，以及实时增量同步**。

---

## 直接下载（无需安装 Python）

**官网 · https://hhxpoint.github.io/tokenpanel/**

**[⬇ 下载 TokenPanel.exe](https://github.com/hhxpoint/tokenpanel/releases/latest)**

双击就能用，几秒后看到本机所有 AI 客户端的用量。

- 单文件，内置 Python 运行时与全部依赖，不写注册表、不改系统环境
- 数据保存在 exe 同目录的 `data\` 下，整个文件夹可以拷到 U 盘带走
- 系统要求：Windows 10/11 x64

### 校验下载的文件

每个 Release 都附带 `SHA256SUMS.txt` 和 `verify.bat`。把它们与 exe 放在同一目录，双击 `verify.bat` 即可自动比对：

```
  file     : <sha256>
  expected : <sha256>
  RESULT   : OK - matches the published checksum
```

手动校验：`Get-FileHash .\TokenPanel.exe -Algorithm SHA256`

### 关于「Windows 已保护你的电脑」

exe 没有做代码签名，首次运行会弹这个提示。需要说明的是：**即使签名了，首次下载照样会弹**——EV 证书自 2023 年起已不再绕过 SmartScreen，这是微软官方文档的现行规则。

已经核对过校验值后，可以去掉那一次提示：右键 `TokenPanel.exe` → **属性** → 勾选 **解除锁定 / Unblock** → 确定。

完整说明（含免费签名方案的真实门槛）：[docs/signing.md](docs/signing.md)

---

## 特性

### 用量与成本
- **自动发现** — 扫描 `~`、`AppData`、`~/.config` 等位置，按目录结构与文件指纹识别客户端；未专门适配的未知客户端仍由通用 JSONL 探测器兜底
- **逐次精确** — 能拿到逐条 usage 的就精确到每一次 API 调用，含缓存读写、推理 token、请求耗时与首字延迟
- **CC Switch 数据融合** — 读取 `~/.cc-switch/cc-switch.db` 的请求日志（成本 / 延迟 / 首字 / 状态码），按同一事件键与原生日志合并去重，不重复计数
- **Qoder 专属采集（CC Switch 未覆盖）** — 同时解析 Qoder CN（`~/.qoder-cn`）与 Qoder 国际版（`~/.qoder`）：当 token 字段被置零时，按请求记录 **Credits 积分** 与模型明细；有 token 的自定义模型按 Anthropic / OpenAI 口径自动换算新输入
- **Qoder 积分官方口径折算成本** — Qoder CN 默认按官方个人资源包 **40 元 / 1,000 Credits（¥0.04/积分）** 折算；可在设置页切换为 Pro（59 元/2,000）、Pro+（169 元/6,000）、Ultra（559 元/20,000）、Teams（99 元/3,000）的有效单价或自定义单价；Qoder 国际版按官方美元口径（默认 20 美元 / 1,500 Credits）。切换后立即重算全部历史成本，数据来源与文档链接一并展示
- **双币种显示** — 成本统一以 USD 存储，按公开汇率折算为 ¥ / $ 展示，可随时切换
- **价格对比** — 250+ 型号单价表（含 Claude Opus 5.5、GLM-5.4、DeepSeek V4.1、Kimi、MiniMax 等），标注核实状态与来源

### 界面（新版工作台）
- **侧边栏布局** — 概览 / 用量统计 / 会话 / 客户端 / 技能 / MCP / 插件 / 提示词 / 模型价格 / 技术动态 / 设置
- **用量统计** — 总成本、请求数、真实消耗 Tokens、缓存命中率四张 KPI；53 周热力图（Tokens / 成本 / 积分三种口径）；按客户端堆叠的趋势图；可排序可筛选的 **请求日志 / 供应商 / 模型** 三视图表格；成功率、速度（tok/s）与首字延迟
- **会话** — 跨客户端会话列表；点击打开详情抽屉：请求统计、模型拆分、请求记录，以及 **会话正文回放**（用户 / 助手 / 工具 / 思考）
- **客户端** — 每个客户端的安装状态、数据路径、用量摘要、能力标签（用量/会话/技能/MCP/插件/提示词）与采集源状态
- **技能 Skills** — 聚合 Claude / Qoder CN / Qoder / dsh / WorkBuddy / Codex / CodeBuddy / Copilot / OpenCode 等技能目录，按名称去重、展示跨客户端安装矩阵，点击查看完整 `SKILL.md`
- **MCP 服务** — 从各客户端 `mcp.json` / `settings.json` / `config.toml` 只读汇总；**环境变量、请求头只显示键名，URL 中的账号与敏感参数自动打码**
- **插件 / 提示词** — Qoder / ZCode / Claude / Codex 插件与 `commands / prompts` 目录盘点
- **深色模式 / 响应式** — 浅色、深色、跟随系统；窄屏自适应
- **零前端依赖** — 原生 JS + SVG 手绘图表，无 CDN、无构建步骤，断网可用

### 实时与稳健
- **实时同步** — 后台线程轮询会话目录与数据库 WAL 文件指纹，检测到新写入后自动增量采集；页面通过数据版本号自动刷新
- **中文计量** — 所有数字按「万 / 亿」展示，原始整数在悬停提示中可见
- **零上报** — 只读本地文件，不发任何网络请求（抓取技术动态 / 检查更新 / 刷新汇率需手动触发）
- **可降级** — FastAPI 未安装时自动切换标准库 HTTP 服务，接口完全一致
- **可导出** — 逐条明细导出 CSV（含供应商/积分/延迟/首字/状态/来源），UTF-8 BOM Excel 双击即开
- **可自更新** — 设置页一键检查新版本，平时不联网
- **自愈与诊断** — 数据库损坏自动隔离重建；运行日志轮转；一键导出诊断包（不含用量明细与密钥）
- **技术动态** — 26 个官方源：厂商博客 + arXiv 论文，按类型与来源筛选

---

## 支持的客户端

自动发现 **20+ 类**客户端，其中 **13 路**可量化：

| 客户端 | 数据源 | 采集粒度 | 成本 / 积分 |
|---|---|---|---|
| **Claude Code** | `~/.claude/projects/**/*.jsonl` | 逐次调用（含缓存读写、thinking） | 价格表回算 / CC Switch 增强 |
| **Codex CLI** | `~/.codex/sessions/**/rollout-*.jsonl[.zst]` | 逐回合 | 价格表回算 |
| **DeepSeek Harness (dsh)** | `~/.dsh/sessions/**/session.v4.jsonl.zstd` | 逐次调用 | 价格表回算 / CC Switch 增强 |
| **OpenCode** | `~/.local/share/opencode/opencode.db` | 逐次调用 | 原生 `cost` |
| **WorkBuddy** | `~/.workbuddy/projects/**/*.jsonl` + `workbuddy.db` | 逐次 `rawUsage` + 会话 credit 快照 | 价格表回算 / credits |
| **Qoder CN** | `~/.qoder-cn/projects/**/*.jsonl` | 逐次调用（tokens 或 Credits 积分） | Credits 按官方口径折算 / 价格表回算 |
| **Qoder（国际版）** | `~/.qoder/projects/**/*.jsonl` | 逐次调用 | Credits 按官方美元口径折算 / 价格表回算 |
| **ZCode** | `~/.zcode/cli/db/db.sqlite` → `model_usage` | 逐次调用 + 耗时 / 首字 / 状态 | 价格表回算 |
| **CodeBuddy Code** | `~/.codebuddy/projects/**/*.jsonl` | 逐次调用 | 价格表回算 / credits |
| **CodeBuddy IDE** | `AppData/Local/CodeBuddyExtension/Data/**/history/**/index.json` | 逐请求 | 价格表回算 / credits |
| **GitHub Copilot CLI** | `~/.copilot/session-state/*/events.jsonl` | 逐次调用（`session.usage_record`） | 价格表回算 |
| **Gemini CLI** | `~/.gemini/tmp/*/chats/session-*.json(l)` | 逐次调用 | 价格表回算 |
| **Kimi Code** | `~/.kimi-code/sessions/**/agents/*/wire.jsonl` | 逐请求 | 价格表回算 |
| **CC Switch 代理日志** | `~/.cc-switch/cc-switch.db` → `proxy_request_logs` | 逐请求（成本/延迟/首字/状态） | 原生成本，与原生源同键合并 |
| **通用探测器** | 其余任意含 usage 的 jsonl / jsonl.zst / jsonl.gz | 逐次调用 | 价格表回算 |

以下客户端会被自动发现，但**本地确实没有 token 记录**，因此如实标注为「仅发现」，不做估算：

| 客户端 | 原因 |
|---|---|
| Trae / Cursor / Windsurf | 用量在云端 Dashboard |
| Marvis / 通义灵码 | 本地日志未写入 usage |

> 估算出来的假数字比没有数字更糟。宁可显示「不做」，也不猜。

### Qoder 说明

CC Switch 只接管 Qoder 的 provider 配置，不统计它的用量。TokenPanel 直接解析 Qoder 会话转录：

- Qoder CN 的 assistant 消息沿用 Anthropic 形状的 `usage`，但大多数账号的 token 字段被置零、`credits`（积分）有真实数值——面板同时记录 **积分** 并折算为成本
- **成本换算依据官方定价**（2026-12-16 核对）：Qoder CN 官方个人资源包 40 元 / 1,000 Credits（¥0.04/积分，默认口径）；订阅方案 Pro 59 元/2,000、Pro+ 169 元/6,000、Ultra 559 元/20,000、Teams 99 元/3,000 可一键切换；来源：[Qoder CN 计费说明（阿里云帮助中心）](https://help.aliyun.com/zh/lingma/billing-description) 与 [Qoder CN Credits 文档](https://docs.qoder.cn/product-overview/credits)。Qoder 国际版 Credits 与国内不等价、不可互通，单独按 [Qoder Pricing 官方文档](https://docs.qoder.com/zh/account/pricing) 的美元口径（默认 20 美元 / 1,500 Credits）折算
- 使用自定义模型时若写入真实 token，按 `customProviderId` 对应 provider 的协议（Anthropic / OpenAI）自动换算「新输入 + 缓存读写」
- 积分原始值与折算成本在请求日志、会话、客户端卡片中同时展示；切换计价口径后立即重算历史成本，无需重新扫描
- 流式快照按 `message.id` 合并取最大值；子代理转录归入父会话并去重
- 同时盘点 Qoder 的技能、MCP 与插件

---

## 从源码运行

### Windows：三步用上

| 步骤 | 做什么 | 预期结果 |
|---|---|---|
| 1 | 双击 **`setup.bat`** | 自动检查 Python、安装 `zstandard`、跑环境体检 |
| 2 | 双击 **`TokenPanel.vbs`** | 弹出一个无地址栏的独立窗口，自动开始扫描 |
| 3 | 等待首次扫描 | 看到本机所有客户端的汇总数据；之后实时同步增量更新 |

### 环境要求

- Python **3.10 及以上**（已在 3.10.11 与 3.13.14 实测通过）
- 唯一必需依赖：`zstandard`（`setup.bat` 会自动装）

### macOS / Linux

```bash
pip install -r requirements.txt
python -m tokenpanel doctor      # 先体检
python -m tokenpanel scan        # 采集
python -m tokenpanel report      # 终端看结果
python -m tokenpanel serve       # 浏览器打开 http://127.0.0.1:8765
```

### 首次运行的预期

- 首次扫描较慢（取决于日志量，本机多客户端全量约 30–50 秒），之后增量扫描 1–3 秒
- 只读本地文件，不联网、不上传
- 数据落在 `data/tokenpanel.db`，删掉会自动重建

---

## 界面怎么看

| 页面 | 内容 |
|---|---|
| **概览** | 总成本 / Tokens / 请求数 / 缓存命中率；Qoder 积分横幅；趋势与客户端占比；模型与项目 Top；最近会话 |
| **用量统计** | 时间范围与客户端筛选；四张核心 KPI；53 周热力图（Tokens/成本/积分）；堆叠趋势；请求日志 / 供应商 / 模型表格（排序、搜索、分页、导出 CSV） |
| **会话** | 跨客户端会话列表；详情抽屉含统计、模型拆分、请求记录与正文回放 |
| **客户端** | 每个客户端的安装状态、数据路径、用量、能力与资产计数；采集源状态；检查过的数据位置 |
| **技能 Skills** | 跨客户端技能去重与安装矩阵，点击查看完整 `SKILL.md` |
| **MCP 服务** | 各客户端 MCP 配置总览（命令 / 地址 / 环境变量键名），敏感值已隐藏 |
| **插件 / 提示词** | 已安装插件与启用状态；自定义命令与提示词模板 |
| **模型价格** | 平台单价表、官方来源链接、汇率换算 |
| **技术动态** | 26 个官方源（厂商博客 + arXiv 论文） |
| **设置** | 主题、显示货币、汇率、默认时间范围、Qoder 积分计价（官方方案 / 自定义单价）、数据与同步、运行状态、更新检查 |

右上角可在 **今天 / 7 天 / 30 天 / 90 天 / 1 年 / 全部** 之间切换，并在 **¥ CNY / $ USD** 之间切换显示货币。

---

## 实时同步

桌面模式与 `serve` 模式都会启动后台 watcher：

- 每 5 秒（`TP_WATCH_INTERVAL` 可调，0 为关闭）对所有数据源做一次轻量指纹扫描（只看文件名 / mtime / size）
- 发现变化后防抖 1.2 秒，再触发增量采集（`source_file` 指纹表保证未变化的大文件不重读）
- 采集完成后 `data_version` 自增；页面轮询 `/api/health?lite=1` 发现版本变化即静默刷新当前页
- 侧边栏左下角实时显示「实时同步中 · 上次同步 HH:MM:SS」与扫描进度条

---

## 故障排查

| 现象 | 原因 | 解决 |
|---|---|---|
| 双击 vbs 没反应 | Python 不在 PATH | 跑 `setup.bat`，按提示装 Python 并勾选 Add to PATH |
| 打开后一片空白，提示无法连接 | 服务没起来或端口被占 | 双击 `TokenPanel.bat` 看控制台报错；或 `python -m tokenpanel doctor` |
| dsh / Codex 显示 0 条 | 缺 `zstandard` | 跑 `setup.bat`，然后点右上角「重新同步」 |
| 某个客户端完全没出现 | 本机没有这个客户端，或它不记 token | 打开「客户端」页确认是否被识别及原因 |
| 金额全是「—」 | 模型不在价格表里 | 编辑 `pricing.json` 补单价，再 `scan --recalc` |
| 数字比官方少 | 官方可能含订阅内额度或未落盘的调用 | 以面板的「未定价/未采集」提示为准，两者口径不同 |
| 端口 8765 被占用 | 已经有一个实例在跑 | 直接双击 vbs 会复用它；或 `serve --port 8766` |

## 换机器 / 备份

- **要带走数据**：复制 `data/tokenpanel.db`
- **要带走价格配置**：复制 `pricing.json`
- **不要复制**：`__pycache__`、`dist/`、`build/`
- 换机器后重新跑 `setup.bat` 即可，数据会自动重建（也可以手动覆盖 db）

## 验证是否装好了

```bash
python -m tokenpanel doctor      # 环境体检，全绿即可用
python -m tokenpanel selftest    # 74 项内建自检
python -m tokenpanel scan        # 能打印「新增 N 条」即正常
```

## 命令行全量命令

```bash
python -m tokenpanel discover           # 检索本机 harness
python -m tokenpanel discover --deep    # 附带各目录体积
python -m tokenpanel scan               # 增量采集
python -m tokenpanel scan --force --recalc    # 全量重扫 + 按新价格重算
python -m tokenpanel report --days 30   # 终端报表
python -m tokenpanel doctor             # 环境体检
python -m tokenpanel selftest           # 内建自检
python -m tokenpanel diagnostics --out d.zip   # 导出诊断包
python -m tokenpanel desktop            # 桌面窗口
python -m tokenpanel serve --port 8765  # 仅启动网页服务
```

---

## 本地 API

面板本身就是一个静态页面 + 本地只读接口，全部绑定 `127.0.0.1`，不对外暴露。

| 端点 | 说明 |
|---|---|
| `GET /api/meta` | 版本与客户端注册表（标签 / 颜色 / 能力） |
| `GET /api/overview?days=30&client=` | 总量、成本、积分、成功率、平均速度、首字、环比、各客户端分布、Qoder 摘要 |
| `GET /api/trend?days=30&client=` | 按本地日期的每日堆叠序列（tokens / cost / calls / credits） |
| `GET /api/heatmap?days=365&client=` | 连续 N 日每日 tokens / cost / credits / calls |
| `GET /api/requests?days=&client=&model=&provider=&status=&q=&sort=&order=&limit=&offset=` | 请求日志（分页 + 排序 + 搜索） |
| `GET /api/models?days=&client=&q=&sort=&order=` | 模型维度聚合（命中率 / 成功率 / 速度 / 首字） |
| `GET /api/providers?days=&client=&q=&sort=&order=` | 供应商维度聚合 |
| `GET /api/sessions?days=&client=&q=&limit=` | 会话维度聚合（含标题） |
| `GET /api/session?client=&id=&transcript=1` | 会话详情：统计、模型拆分、请求记录、正文 |
| `GET /api/transcript?client=&id=&limit=` | 会话正文消息列表（按需解析，体积受限） |
| `GET /api/projects?days=&client=` | 项目维度聚合 |
| `GET /api/credits` | WorkBuddy 会话级 credit 快照 |
| `GET /api/agents` | 客户端总览：安装状态、用量、能力、资产计数 |
| `GET /api/skills` · `GET /api/skill?path=` | 技能列表 / 单个 SKILL.md 内容（仅限已扫描到的路径） |
| `GET /api/mcp` | MCP 服务汇总（密钥打码，环境变量仅键名） |
| `GET /api/plugins` · `GET /api/prompts` · `GET /api/prompt?path=` | 插件 / 提示词 |
| `GET /api/discovery` | 本机 harness 探测报告 |
| `GET /api/health?lite=1` | 数据版本、实时同步状态、扫描进度、依赖、未定价模型、告警 |
| `GET /api/export?days=&client=` | 导出 CSV（UTF-8 BOM） |
| `GET /api/catalog` · `GET /api/fx` | 模型价格总表 / 汇率 |
| `GET /api/credits-pricing` · `POST /api/credits-plan?client=&plan=&custom=` | 积分的官方计价口径与换算信息 / 切换方案并重算历史成本 |
| `GET /api/blogs` · `POST /api/blogs/refresh` | 技术动态缓存 / 主动抓取 |
| `GET /api/diagnostics` | 诊断包 zip |
| `GET /api/version` · `GET /api/update` | 版本信息 / 检查更新 |
| `POST /api/scan?force=true` · `POST /api/heartbeat` | 触发采集 / 页面心跳 |

`days=0` 表示全部时间。

## 更新记录与开发记录

- 功能变更见 [CHANGELOG.md](CHANGELOG.md)
- 每次迭代的调研、设计与验证记录见 [DEVLOG.md](DEVLOG.md)

## 泛化机制

新客户端层出不穷，逐个写适配器永远追不上。TokenPanel 用三层策略应对：

1. **已知位置表** — 对格式稳定的客户端走专用 adapter，精度最高
2. **结构指纹识别** — 对陌生目录检查「有没有 `projects/` 或 `sessions/`」「sqlite 里有没有 token 字段」，判断是否值得采集
3. **通用 JSONL 探测器** — 兜底方案：递归查找任意嵌套结构里同时含输入/输出 token 的节点

为避免误采和拖慢主流程，它有三道约束：只扫「发现但未专门适配」的目录；前置双关键词正则；文件数与时间预算上限。

---

## 开发与测试

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt

python -m pytest                          # 181 项单元/集成测试
python -m pytest --cov=tokenpanel         # 覆盖率门槛 70%（当前 ~72.7%）
python -m ruff check tokenpanel tests launch.py
python -m mypy tokenpanel
python -m tokenpanel selftest             # 端到端自检，含本地服务
```

数据库结构用 `PRAGMA user_version` 管理，当前 v4：旧库打开时按版本逐级补列与索引，幂等且不丢数据；损坏的库会被改名成 `*.corrupt-时间戳.db` 保留。

## 隐私与安全边界

- 不修改任何客户端文件；所有配置（MCP / 插件 / 技能）只读解析
- MCP 的环境变量、请求头只输出键名；URL 中的 userinfo 与 token/key/secret 参数打码为 `***`
- 技能 / 提示词内容接口只允许读取扫描索引里出现过的路径，拒绝任意文件读取
- 诊断包只含版本、路径、计数、日志尾部与表结构，不含 token 明细、会话正文或密钥
- 绑定的 HTTP 服务仅监听 `127.0.0.1`

## 代码签名策略（Code signing policy）

- 只发布从本仓库源码构建的二进制，不接受第三方提交的可执行文件
- 每个 Release 附带 `SHA256SUMS.txt`，校验值必须与上传资产一致
- 发布前必须通过 `pytest`、`ruff`、`mypy`、`selftest` 与 CI 矩阵
- 如获得代码签名证书，将对全部可执行文件统一签名并附加可信时间戳
- 每次签名请求由仓库维护者本人确认，不做无人值守的自动签名

当前**未进行代码签名**，原因与替代验证方式见 [docs/signing.md](docs/signing.md)。

## 计量口径

- Token 总量 = 输入（新输入）+ 输出 + 缓存读 + 缓存写；推理 token 是输出的子集，不重复相加
- 「新输入」：Anthropic 口径本身不含缓存；OpenAI / Gemini / ZCode / WorkBuddy / CodeBuddy 等含缓存的计数在入库时已扣除缓存读写
- 缓存命中率 = 缓存读 / (新输入 + 缓存读 + 缓存写)
- 速度 = 输出 token / (耗时 − 首字延迟)，仅对有耗时数据的请求统计
- Qoder Credits 按官方公开定价折算成本（默认个人资源包：Qoder CN 40 元 / 1,000 Credits，国际版 20 美元 / 1,500 Credits；可切换订阅方案有效单价或自定义），统一以 USD 存储、按汇率折算展示，原始积分值始终保留；WorkBuddy credit 暂无官方兑换口径，单独展示不折算
- 未定价模型成本为 `NULL`，显示为「—」，不猜测

## 许可

MIT
