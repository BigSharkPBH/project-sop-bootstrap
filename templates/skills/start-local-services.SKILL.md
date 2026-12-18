---
name: start-local-services
description: 统一启动、重启或停止 {{PROJECT_NAME}} 的本地开发服务（优先通过 Docker Compose 管理以便在 Docker Desktop 中直观查看状态，兼容本机/混合模式与多 Worktree 并行），并在启动前核实环境/端口归属、启动后验证服务就绪。点名某一服务时只操作该服务。
---

# 本地服务启停

> 默认运行模式：`{{RUNTIME_MODE}}`（Docker Compose / 混合模式 / 本机直启）；Docker 编排文件：`compose.dev.yml`；本项目默认端口基准段：`{{PORT_BASE}}`（主仓 Slot 0 偏移 `+0`，Worktree Slot `N` 偏移 `+N*10`）。

## 服务清单与默认端口（Slot 0 主仓）

| 服务 | 运行方式 | Compose 服务名 / 目录 | 端口变量（Slot 0 默认） | 启动 / 重启入口 | 就绪检查 |
| --- | --- | --- | --- | --- | --- |
| {{SERVICE_1_NAME}} | {{SERVICE_1_MODE}} | `{{SERVICE_1_TARGET}}` | `{{SERVICE_1_PORT_VAR}}`（`{{SERVICE_1_PORT}}`） | `{{SERVICE_1_CMD}}` | `{{SERVICE_1_HEALTH}}` |

## 启动前环境与槽位确认

1. **先读当前工作区 `.env`**：读取 `COMPOSE_PROJECT_NAME`（缺省为 `{{PROJECT_SLUG}}`）、`COMPOSE_PROFILES` 及各服务宿主机端口变量，确认当前是在主仓（Slot 0）还是并行 Worktree（Slot `N`），**所有操作均仅针对当前工作区对应的 Stack 与端口**。
2. **Worktree 共享基础设施检查**：若当前为 Worktree（未启用 `infra` profile）且应用依赖主仓 DB/Redis，先确认主仓（Slot 0）对应基础设施已健康运行，且当前 `.env` 指向独立逻辑库名（如 `{{PROJECT_SLUG}}_wt<N>`）而非主仓默认库。

## Docker 服务操作约束（优先模式）

1. **先确认 Docker Desktop 在线**：操作 Docker 服务前先运行 `docker info`（或 `docker compose -f compose.dev.yml ps`）；若 Docker daemon 未运行，直接报告阻断并提示用户启动 Docker Desktop，**不静默回退到本机后台启动进程**。
2. **只动指定服务**：点名操作单个服务时加 `--no-deps`，例如 `docker compose -f compose.dev.yml up -d --no-deps <service>`、`docker compose -f compose.dev.yml restart <service>`、`docker compose -f compose.dev.yml stop <service>`，不连带重启其他无关服务或基础设施容器。
3. **按需重建镜像**：日常启停直接 `up -d` / `restart`；仅当 `Dockerfile` 或依赖清单（如 `package.json`、`pyproject.toml`、`go.mod`）发生变化时附加 `--build`。
4. **以宿主机可达为准（不只看容器内 `healthy`）**：`up -d` 返回 0 不等于服务就绪，容器内 `healthcheck` 通过也不代表宿主机可访问。必须通过 `docker compose -f compose.dev.yml ps` 确认状态为 `healthy` 且已显式映射宿主机端口（如 `0.0.0.0:<port>->...`），并**从宿主机侧实际探测映射端口或健康检查端点可连通**后再回复访问地址（按当前 `.env` 端口）；若容器显示 `healthy` 但宿主机连不上，优先排查容器内进程是否未监听 `0.0.0.0`（仅绑了 `127.0.0.1`）或 `compose.dev.yml` 缺少 `ports:` 映射；异常时先查 `docker compose -f compose.dev.yml logs --tail=100 <service>`。
5. **端口冲突先核归属**：宿主机端口被占用时，先通过 `docker ps`、本机端口查询及本机端口台账（`~/.project-sop/ports.json`，若存在）确认占用方是否属于当前工作区；属于其他项目、其他 Worktree 或归属不明的容器/进程**严禁强杀**，直接报告占用方并提示调整槽位或端口。

## 本机服务操作约束（混合 / 纯本机模式适用）

适用于桌面端（Electron / Tauri）、移动端（Flutter / RN）或宿主机原生工具等不宜容器化的服务：

1. **只动指定服务**：用户只点名某一个服务时，不重启其他无关服务。
2. **先查端口归属再停进程**：端口被占用时先确认进程归属当前工作区再重启；属于其他项目/Worktree 或归属不明的进程不强杀，直接报告冲突。
3. **以就绪探测为准**：子进程启动或命令退出不足以证明就绪，必须验证目标端口或健康检查端点可访问后再回复访问地址。
