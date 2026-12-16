# TokenPanel v1.0.0

**从单页用量面板升级为多页面本地 Agent 工作台。**

## 亮点

- **13 路客户端用量适配**：新增 Qoder CN / Qoder（Credits 积分 + token）、ZCode、WorkBuddy 会话 JSONL、CC Switch 请求日志融合、CodeBuddy Code / IDE、Copilot CLI、Gemini CLI、Kimi Code
- **CC Switch 同款用量体验**：总成本 / 请求数 / 真实消耗 Tokens / 缓存命中率四卡、53 周热力图、按客户端堆叠趋势、请求日志 / 供应商 / 模型三视图（排序、搜索、分页、导出）、成功率 / 速度 / 首字延迟
- **Agent 资产盘点**：客户端总览、Skills 跨客户端矩阵、MCP 服务（密钥打码）、插件、提示词
- **会话回放**：跨客户端会话列表 + 详情抽屉（统计、模型拆分、请求记录、会话正文）
- **实时同步**：后台监控会话目录与数据库 WAL，有新写入自动增量采集并刷新页面
- **全新界面**：侧边栏工作台、深色模式、¥/$ 货币切换、响应式布局、零前端依赖

## 升级说明

- 旧版 `data/tokenpanel.db` 可直接沿用，首次启动自动迁移到 schema v4
- 首次扫描需要解压 / 解析全部历史日志（30–50 秒，取决于日志量），之后增量扫描很快
- 价格表从 14 个型号扩充到 265 个；如需自定义价格请编辑 `pricing.json`

## 验证

- 175 项 pytest 全部通过（覆盖率 72.9%）、ruff、mypy、74 项 selftest 全绿
- 完整说明见仓库 README、CHANGELOG 与 DEVLOG
