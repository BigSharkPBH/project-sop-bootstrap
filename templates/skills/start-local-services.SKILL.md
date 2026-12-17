---
name: start-local-services
description: 统一启动、重启或停止 {{PROJECT_NAME}} 的本地开发服务（优先通过 Docker Compose 管理以便在 Docker Desktop 中直观查看状态，兼容本机/混合模式），并在启动前核实环境/端口归属、启动后验证服务就绪。点名某一服务时只操作该服务。
---

# 本地服务启停

> 默认运行模式：`{{RUNTIME_MODE}}`（Docker Compose / 混合模式 / 本机直启）；Docker 编排文件：`compose.dev.yml`（Docker Desktop Stack 名称：`{{PROJECT_SLUG}}`）。

## 服务清单与默认端口

| 服务 | 运行方式 | Compose 服务名 / 目录 | 默认端口 | 启动 / 重启入口 | 就绪检查 |
| --- | --- | --- | --- | --- | --- |
| {{SERVICE_1_NAME}} | {{SERVICE_1_MODE}} | `{{SERVICE_1_TARGET}}` | `{{SERVICE_1_PORT}}` | `{{SERVICE_1_CMD}}` | `{{SERVICE_1_HEALTH}}` |

## Docker 服务操作约束（优先模式）

1. **先确认 Docker Desktop 在线**：操作 Docker 服务前先运行 `docker info`（或 `docker compose -f compose.dev.yml ps`）；若 Docker daemon 未运行，直接报告阻断并提示用户启动 Docker Desktop，**不静默回退到本机后台启动进程**。
2. **只动指定服务**：点名操作单个服务时加 `--no-deps`，例如 `docker compose -f compose.dev.yml up -d --no-deps <service>`、`docker compose -f compose.dev.yml restart <service>`、`docker compose -f compose.dev.yml stop <service>`，不连带重启其他无关服务。
3. **按需重建镜像**：日常启停直接 `up -d` / `restart`；仅当 `Dockerfile` 或依赖清单（如 `package.json`、`pyproject.toml`、`go.mod`）发生变化时附加 `--build`。
4. **以健康状态为准**：`up -d` 返回 0 不等于服务就绪，必须通过 `docker compose -f compose.dev.yml ps` 确认状态为 `healthy`（或健康检查端点可访问）后再回复访问地址；异常时先查 `docker compose -f compose.dev.yml logs --tail=100 <service>`。
5. **端口冲突先核归属**：宿主机端口被占用时，先通过 `docker ps` 与本机端口查询确认占用方是否属于本项目；归属不明的容器或进程不强杀，直接报告冲突。

## 本机服务操作约束（混合 / 纯本机模式适用）

适用于桌面端（Electron / Tauri）、移动端（Flutter / RN）或宿主机原生工具等不宜容器化的服务：

1. **只动指定服务**：用户只点名某一个服务时，不重启其他无关服务。
2. **先查端口归属再停进程**：端口被占用时先确认进程归属本项目再重启；归属不明的进程不强杀，直接报告冲突。
3. **以就绪探测为准**：子进程启动或命令退出不足以证明就绪，必须验证目标端口或健康检查端点可访问后再回复访问地址。
