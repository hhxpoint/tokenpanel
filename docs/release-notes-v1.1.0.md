# TokenPanel v1.1.0

**Qoder Credits 接入官方计价：积分也能算成钱了。**

## 新增

- **Qoder 积分官方换算**：Qoder CN 默认按官方个人资源包 **40 元 / 1,000 Credits（¥0.04/积分）** 折算；可在「设置 → Qoder 积分计价」切换 Pro / Pro+ / Ultra / Teams 方案有效单价或自定义单价；Qoder 国际版按官方美元口径（默认 20 美元 / 1,500 Credits）
- 每个方案、价格与单位换算均标注官方来源（阿里云帮助中心计费说明、Qoder CN Credits 文档、Qoder Pricing 文档），切换后立即重算全部历史成本
- **界面联动**：概览 Qoder 横幅显示折合成本；用量统计总成本计入积分折算，自动在无 Token 记录时按成本/积分展示热力图与趋势；请求日志 / 模型 / 供应商 / 会话 / 客户端卡片同时展示成本与积分
- 新增 API：`GET /api/credits-pricing`、`POST /api/credits-plan`
- 支持 `#usage?client=qoder-cn` 这类带筛选参数的深链

## 升级说明

- 直接覆盖旧版 exe 即可，旧 `pricing.json` 启动时自动补齐积分配置，保留你已有的模型价格与方案选择
- 首次启动扫描/重算后，历史 Qoder 积分记录会自动折算成本并刷新页面

## 验证

- 181 项 pytest 通过（覆盖率 72.66%），ruff / mypy / 74 项 selftest 全绿
- 本机实测：Qoder CN 4,518.06 积分 → ¥180.72
