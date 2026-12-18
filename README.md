# project-sop-bootstrap

一套面向 AI-Native 工程协作的 **Agent Skill**：用于为新项目从零搭建开发流程、文档治理与代码质量 SOP 骨架，或为已有项目按需增量升级（**L1 → L2 → L3**）治理体系。

所有模板均与具体业务解耦，落地时会先探测目标仓库的技术栈与现状，再按阶段裁剪生成，避免过度工程化。

## 核心能力

- **全局 Agent 约定随 Skill 继承**：内置 `templates/AGENTS.global.md` 承载跨项目全局协作约束，换机安装本 Skill 后可按需一键同步到 Codex（`~/.codex/AGENTS.md`）、Antigravity（`~/.gemini/GEMINI.md`）或 Claude Code（`~/.claude/CLAUDE.md`），并与项目级 `AGENTS.md` 保持职责分离。
- **仓库探测与轻量访谈**：先只读识别语言/框架、单仓或多端结构及存量治理文件，再集中确认治理档位与质量门禁命令。
- **L1 → L2 → L3 分档治理**：
  - **L1（Day 0 最小骨架）**：根 `AGENTS.md`、`docs/AGENTS.md`、进度文档（`docs/开发进度.md`、`docs/近期进展.md`）、文档防漂移机检脚本 `scripts/docs-check/check_docs.py`、双端收尾交接 Stop Hook（Antigravity + Codex）、`.gitignore` / `.env.example` 与可选最小 CI workflow（支持按需提前选配 Docker 启动骨架）。
  - **L2（多端/联调成型期）**：子工程/核心模块 `AGENTS.md`、开发环境 `compose.dev.yml`（Docker Desktop 可视化分组与健康检查）、项目专属 Skill 骨架（架构、API 契约、Docker 优先的本地服务启停）以及扩展契约/配置检查。
  - **L3（长期演进/高频交付期）**：ADR 架构决策目录、多环境私密索引规范（仅记录路径与键名，不存真实值）与 `audit-project-docs` 定期巡检 Skill。
- **双端收尾交接兜底**：内置共享 `Stop` Hook 脚本，同时适配 Antigravity（`.agents/hooks.json`）与 Codex（`.codex/hooks.json`），仅在近期有代码改动或新提交且未更新 `handoff.md` 时拦截提醒一次，避免纯讨论误触发。
- **Docker 优先的本地服务管理与多任务并行**：通过 `compose.dev.yml` + `start-local-services` + `manage-worktree` Skill 将后端/Web/中间件统一纳入 Docker Desktop 可视化管理，默认支持单机多项目端口段（`+100`，配本机端口台账 `~/.project-sop/ports.json`）与 Git Worktree 槽位偏移（`+10`）、共享 DB 实例逻辑库隔离及合并后“三清”回收，兼容桌面端/原生端的混合或本机启动模式。
- **可机检的文档防漂移**：内置 `check_docs.py` 校验文档链接与结构约定，并可接入 CI 作为最小质量门禁。
- **存量仓库无损升级**：面对已有 `AGENTS.md`、`.gitignore` 或 `docs/` 的仓库，默认采用增量合并策略，保留原有有效约束。

## 目录结构

```text
project-sop-bootstrap/
├── SKILL.md                             # Skill 主入口与执行 SOP
├── references/
│   ├── tier-guide.md                    # L1 / L2 / L3 分档清单与升级规则
│   └── quality-gates.md                 # 常见技术栈质量门禁命令参考
└── templates/
    ├── AGENTS.global.md                 # 跨项目全局 Agent 约束模板（新机同步用）
    ├── AGENTS.root.md                   # 根目录 AGENTS.md 模板
    ├── AGENTS.module.md                 # 子模块 AGENTS.md 模板
    ├── ci/
    │   └── quality-ci.yml               # 最小质量门禁 GitHub Actions 模板
    ├── docker/
    │   └── compose.dev.yml              # 本地开发环境 Docker Compose 模板
    ├── docs/
    │   ├── AGENTS.md                    # 文档目录治理规则模板
    │   ├── progress.md                  # 开发进度模板
    │   └── recent-progress.md           # 近期进展模板
    ├── hooks/
    │   ├── antigravity.hooks.json       # Antigravity Stop Hook 配置模板
    │   └── codex.hooks.json             # Codex Stop Hook 配置模板
    ├── scripts/
    │   ├── check_docs.py                # 文档防漂移检查脚本
    │   └── check_handoff_stop.py        # 双端共享 handoff 收尾检查脚本
    └── skills/
        ├── api-contract.SKILL.md        # API 契约 Skill 模板
        ├── architecture.SKILL.md        # 架构说明 Skill 模板
        ├── audit-project-docs.SKILL.md  # 文档巡检 Skill 模板
        ├── manage-worktree.SKILL.md     # 并行 Git Worktree 管理 Skill 模板
        └── start-local-services.SKILL.md # Docker 优先的本地服务启停 Skill 模板
```

## 安装与使用

### 方式一：克隆到本地全局 Skills 目录

按你使用的 AI 编码工具，将本仓库克隆或复制到对应的 `skills/project-sop-bootstrap` 目录：

```bash
git clone https://github.com/BigSharkPBH/project-sop-bootstrap.git
```

常见路径示例：
- 项目级：`<your-project>/.agents/skills/project-sop-bootstrap`
- 全局（例如 Antigravity / Gemini / Codex / Claude Code / `cc-switch`）：放入对应工具的全局 `skills/` 目录，或通过 `cc-switch` 直接从本 GitHub 仓库安装与更新。

### 方式二：在对话中触发

安装完成后，在目标项目仓库中对 Agent 说：
- “帮我用 `project-sop-bootstrap` 给这个新项目初始化 L1 开发与文档治理骨架”
- “按 `project-sop-bootstrap` 把当前仓库的治理体系从 L1 升级到 L2”
- “用 `project-sop-bootstrap` 把我的全局 Agent 约定同步到这台新电脑”

## 许可证

本项目基于 [MIT License](LICENSE) 开源。
