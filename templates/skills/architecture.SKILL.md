---
name: {{PROJECT_SLUG}}-architecture
description: 理解 {{PROJECT_NAME}} 的系统总图、模块边界、数据流与状态归属。用于定位模块源码入口、追踪跨端调用链或评审架构调整。
---

# {{PROJECT_NAME}} 项目架构

按需读取对应分册，不要将全部架构细节平铺到 `AGENTS.md`：

| 关注点 | 参考分册 |
| --- | --- |
| 系统总图、核心技术栈与模块边界 | [系统设计](references/system-design.md) |
| 核心调用链与数据流 | [核心调用链](references/call-flows.md) |

## 维护原则

- 模块边界、数据归属、状态管理或外部依赖变更时，同次提交更新对应分册。
- 涉及重大取舍时，在 `docs/架构决策/` 记录 ADR 并从对应分册链接过去。
