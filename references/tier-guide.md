# 治理分档与演进指南（L1 → L2 → L3）

根据项目当前成熟度选择档位，避免 Day 0 过度工程化。同一仓库后续随时可再次唤醒 `project-sop-bootstrap` 做增量升级。

## 档位总览

| 档位 | 适用阶段 | 核心目标 | 建议升级信号 |
| --- | --- | --- | --- |
| **L1** | Day 0 ~ 早期探索（0→1） | 建立清晰边界、不失忆交接、轻量文档与基础质量门禁 | 出现前后端/多模块联调、需要统一启停多服务，或文档开始撑大上下文 |
| **L2** | 多端/多模块联调成型期 | 模块职责隔离、按需加载架构与契约 Skill、服务启停标准化 | 架构取舍增多、多环境凭据增多、或文档开始出现隐性漂移 |
| **L3** | 长期演进/多人多 Agent 协作 | ADR 决策留档、存量定期巡检、完整发布与验收闭环 | 已具备完整治理体系，按需局部裁剪即可 |

## L1：最小可用骨架

落地清单：

1. `AGENTS.md`：项目边界、分支与提交规范、冷启动与 `handoff.md` 约定、目录与临时文件规范、质量门禁命令、验证与高风险设计审查原则。
2. `docs/AGENTS.md`：文档单一事实来源、命名规范与更新触发点。
3. `docs/开发进度.md`：轻量规划 + 当前看板（控制在 5–8 KB 内，只保留目标、当前状态、卡点与下一步）。
4. `docs/近期进展.md`：按时间倒序滚动保留最近 15–20 条关键推进，随代码提交（不单占提交）。
5. `scripts/docs-check/check_docs.py`：纯 Python 标准库脚本，检查 Markdown 相对链接、反引号仓库路径、Skill 元数据。
6. `.gitignore` 增量补充：`temp/`、`logs/`、`handoff.md`、`.env`、`*.local`（若选配 Docker 同步追加 `compose.override.yml`）。
7. `.env.example`（若缺失）：只列配置键名与用途注释，不放真实值。
8. **收尾交接 Stop Hook（推荐默认开启）**：共享脚本 `scripts/hooks/check_handoff_stop.py` + `.agents/hooks.json`（Antigravity）和/或 `.codex/hooks.json`（Codex），在近期存在代码改动或新提交且未更新 `handoff.md` 时拦截一次提醒回写。
9. `.github/workflows/quality-ci.yml`（可选）：Push / PR 自动运行 Lint + Test + `docs-check`。
10. **本地服务与并行工作树骨架（按需选配）**：若项目在 Day 0 即包含服务端/前端/中间件启动需求，可在 L1 提前落地 `compose.dev.yml`（默认变量化端口与 `infra` profile）、`start-local-services` 与 `manage-worktree` Skill，并按需登记到本机端口台账 `~/.project-sop/ports.json`。

## L2：多端与联调扩展

在 L1 基础上增量补充：

1. **子工程 `AGENTS.md`**：在每个独立子工程（如前端、后端、移动端、独立服务）根目录放置 `AGENTS.md`，只写该端的技术栈约束、目录约定、本地运行与测试命令，继承根 `AGENTS.md`。
2. **项目内按需加载 Skills（`.agents/skills/`）**：
   - `<project>-architecture/SKILL.md`：按场景路由到 `references/` 中的系统总图、模块职责与核心调用链，避免将大段架构文档塞入 `AGENTS.md`。
   - `<project>-api-contract/SKILL.md`：按主题路由到 `references/` 中的跨端接口契约、鉴权、错误码与流式事件协议。
   - `start-local-services/SKILL.md`：固化各服务启停入口、Docker Desktop 优先、按当前 `.env` 识别主仓/Worktree 槽位与健康检查标准（兼容混合/本机模式）。
   - `manage-worktree/SKILL.md`：指导并行 Git Worktree 的目录约定、槽位端口偏移（`+10`）、`.env` 覆写、共享 DB 实例逻辑库隔离与合并后“三清”回收。
   - `.agents/skills/README.md`：项目 Skill 索引表与维护规则。
3. **开发环境容器编排（Docker / 混合模式推荐）**：根目录落地 `compose.dev.yml`，默认采用项目专属百位端口段（并登记至本机 `~/.project-sop/ports.json`）、不写死 `container_name`、有状态基础设施通过 `profiles: ["infra"]` 供主仓运行并由 Worktree 共享实例；所有需宿主机访问/调试的服务与中间件在容器内监听 `0.0.0.0` 并通过 `ports:` 显式对外映射（默认 `0.0.0.0`），同时配置 `healthcheck` 与热重载挂载约定。
4. **质量门禁扩展**：补齐集成测试/端到端测试入口；按需在 `scripts/docs-check/check_docs.py` 增加接口路由与契约文档的双向核对。

## L3：长期演进与巡检扩展

在 L2 基础上增量补充：

1. **架构决策记录（ADR）**：创建 `docs/架构决策/README.md`，记录重大架构/选型取舍（状态、背景、选择理由、接受代价、取代关系）。
2. **多环境私密索引**：创建 `docs/密码/README.md`，只登记环境、服务、用途、本地 `.env` 路径与键名，禁止写入真实口令。
3. **存量文档巡检 Skill**：在 `.agents/skills/audit-project-docs/SKILL.md` 落地定期/手动巡检流程，在当次聊天中直接汇报偏差，不堆积巡检报告文件。
4. **交付前复核扩展**：在 L1 收尾交接 Hook 的基础上，按需扩展提交前检查（如 `pre-commit` 或契约一致性校验）。
