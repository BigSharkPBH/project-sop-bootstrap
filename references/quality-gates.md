# 通用代码质量门禁参考

在落地根 `AGENTS.md`、子目录 `AGENTS.md` 或 CI 工作流时，按目标项目实际技术栈选取对应命令，确保每个项目只有一套权威命令入口。

## 1. 常见技术栈标准门禁命令映射

| 技术栈 | Format / Lint | Typecheck | Unit / Integration Test | Build |
| --- | --- | --- | --- | --- |
| **Python (uv / ruff / pytest)** | `ruff check .` / `ruff format --check .` | `mypy .` 或 `pyright` | `pytest` | `python -m build`（如发包） |
| **TypeScript / Node (npm / pnpm)** | `pnpm lint`（ESLint / Biome） | `pnpm typecheck`（`tsc --noEmit`） | `pnpm test`（Vitest / Jest） | `pnpm build` |
| **Go** | `gofmt -l .` / `golangci-lint run` | `go vet ./...` | `go test ./...` | `go build ./...` |
| **Rust** | `cargo fmt --check` / `cargo clippy -- -D warnings` | （含在 clippy/check） | `cargo test` | `cargo build --release` |
| **Java (Maven / Gradle)** | `mvn spotless:check` / `./gradlew checkstyleMain` | （编译期检查） | `mvn test` / `./gradlew test` | `mvn package -DskipTests` |

若项目尚未引入某类工具，落地时先填现有命令，缺失项记为 `待配置` 并列入 `docs/开发进度.md`，不虚构不可执行的命令。

## 2. 分层验证策略

按改动影响面选择成本最低且能暴露问题的最近真实入口，避免过度或缺失验证：

1. **静态门禁（每次提交必跑）**：Format / Lint + Typecheck + `python scripts/docs-check/check_docs.py`。
2. **单元测试（改逻辑必跑）**：覆盖新增规则、边界条件与可复发缺陷的回归用例。
3. **集成 / 联调验证（改接口、数据读写、权限或外部依赖必跑）**：在真实或隔离测试环境验证主路径与关键失败路径。
4. **端到端 / 界面验证（改 UI 或关键用户流程必跑）**：从实际页面或真实入口走通核心交互，区分工程验证、业务效果与用户验收。

## 3. 高风险改动前的独立设计审查

触发以下任意条件时，在编码前先做独立设计审查（具备子 Agent 时派发只读审查；否则对照需求与源码独立复核）：

- 重大架构调整、模块职责重划或核心调用链变化
- 鉴权、权限边界、数据归属或数据一致性机制变更
- 新增外部依赖、基础设施或不可逆的数据迁移
- 同类缺陷反复出现或修复引发回归

审查聚焦 4 件事：原始需求核对、现有原生能力复用、异常/回滚路径、可核验的验收标准。

## 4. 交付与提交前质量自检清单

每次提交前由执行方逐项快速过一遍：

- **范围干净**：`git diff` 只包含本次任务改动，无无关修改、无残留调试日志或临时文件。
- **边界与异常**：输入校验、空值、失败返回与错误提示清晰，不静默吞错。
- **安全与凭据**：源码、测试、日志、配置示例和文档中均无真实密钥、密码或敏感业务数据。
- **清理旧实现**：确认替换的旧模块、路由、无用兼容层和死代码已同步清理。
- **测试与文档同步**：新增/修改行为有对应验证证据；架构、契约、入口变化已同步文档与 `docs/近期进展.md`。
