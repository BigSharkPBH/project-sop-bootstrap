#!/usr/bin/env python3
"""Stop Hook：收尾前检查是否遗漏回写根目录 handoff.md（零第三方依赖）。

同时兼容 Antigravity (.agents/hooks.json) 与 Codex (.codex/hooks.json) 的 Stop 生命周期事件。
仅在近期（默认 60 分钟内）存在代码改动或新提交、且 handoff.md 缺失或早于最新改动时拦截一次，
避免纯讨论或只读排查场景产生打扰。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

IGNORED_STATUS_PREFIXES = ("temp/", "logs/")
IGNORED_STATUS_FILES = {"handoff.md"}


def emit(agent: str, *, should_continue: bool, reason: str = "") -> int:
    if agent == "antigravity":
        payload = {"decision": "continue", "reason": reason} if should_continue else {"decision": "allow"}
    else:
        payload = {"decision": "block", "reason": reason} if should_continue else {}
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def read_stdin_payload() -> dict:
    raw = sys.stdin.read().strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def run_git(repo_root: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def resolve_repo_root(payload: dict) -> Path | None:
    candidates: list[Path] = []
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        candidates.append(Path(cwd))
    workspace_paths = payload.get("workspacePaths")
    if isinstance(workspace_paths, list):
        for item in workspace_paths:
            if isinstance(item, str) and item.strip():
                candidates.append(Path(item))
    candidates.append(Path(__file__).resolve().parents[2])

    for cand in candidates:
        if not cand.exists():
            continue
        top = run_git(cand, "rev-parse", "--show-toplevel")
        if top:
            return Path(top.strip())
    return None


def parse_changed_paths(porcelain: str) -> list[str]:
    paths: list[str] = []
    for line in porcelain.splitlines():
        if len(line) < 4:
            continue
        raw_path = line[3:].strip()
        if " -> " in raw_path:
            raw_path = raw_path.split(" -> ", 1)[1].strip()
        raw_path = raw_path.strip('"').replace("\\", "/")
        if not raw_path or raw_path in IGNORED_STATUS_FILES or raw_path.startswith(IGNORED_STATUS_PREFIXES):
            continue
        paths.append(raw_path)
    return paths


def latest_activity_mtime(repo_root: Path, recent_seconds: int) -> tuple[float | None, str]:
    now = time.time()
    cutoff = now - recent_seconds
    latest_mtime: float | None = None
    activity_kind = ""

    porcelain = run_git(repo_root, "status", "--porcelain", "--untracked-files=normal")
    if porcelain:
        changed = parse_changed_paths(porcelain)
        for rel in changed:
            target = repo_root / rel
            if target.exists():
                try:
                    mtime = target.stat().st_mtime
                except OSError:
                    continue
            else:
                # 文件被删除时回退检查父目录或 git index 的修改时间
                fallback = target.parent if target.parent.exists() else (repo_root / ".git" / "index")
                try:
                    mtime = fallback.stat().st_mtime
                except OSError:
                    continue
            if mtime >= cutoff and (latest_mtime is None or mtime > latest_mtime):
                latest_mtime = mtime
                activity_kind = "工作区有未提交改动"

    head_ts_raw = run_git(repo_root, "log", "-1", "--format=%ct")
    if head_ts_raw:
        try:
            head_ts = float(head_ts_raw.strip())
        except ValueError:
            head_ts = 0.0
        if head_ts >= cutoff and (latest_mtime is None or head_ts > latest_mtime):
            latest_mtime = head_ts
            activity_kind = "本轮有新的 Git 提交"

    return latest_mtime, activity_kind


def check_handoff(agent: str, payload: dict, recent_minutes: int) -> int:
    # 防止无限循环或非正常结束误拦
    if agent == "antigravity":
        if payload.get("continuationActive"):
            return emit(agent, should_continue=False)
        reason_code = payload.get("terminationReason")
        if reason_code and reason_code != "NO_TOOL_CALL":
            return emit(agent, should_continue=False)
    else:
        if payload.get("stop_hook_active"):
            return emit(agent, should_continue=False)

    repo_root = resolve_repo_root(payload)
    if repo_root is None:
        return emit(agent, should_continue=False)

    latest_mtime, activity_kind = latest_activity_mtime(repo_root, recent_minutes * 60)
    if latest_mtime is None:
        return emit(agent, should_continue=False)

    handoff_path = repo_root / "handoff.md"
    if handoff_path.exists():
        try:
            handoff_mtime = handoff_path.stat().st_mtime
        except OSError:
            return emit(agent, should_continue=False)
        # 2 秒容差，避免文件系统时间戳精度误差
        if handoff_mtime + 2.0 >= latest_mtime:
            return emit(agent, should_continue=False)
        status_desc = "根目录 `handoff.md` 尚未在最新改动后更新"
    else:
        status_desc = "根目录尚无 `handoff.md`"

    agent_label = "Antigravity" if agent == "antigravity" else "Codex"
    reminder = (
        f"检测到{activity_kind}，但{status_desc}。"
        f"请先按 `AGENTS.md` 约定回写根目录 `handoff.md`（更新方标注 `{agent_label}`，记录当前任务、分支、状态、已完成项、验证结果与下一步），"
        f"若即将提交阶段成果也请顺手核对 `docs/近期进展.md`，完成后再结束。"
        f"如本轮仅为只读排查或无需交接，请简述原因后直接结束。"
    )
    return emit(agent, should_continue=True, reason=reminder)


def main() -> int:
    parser = argparse.ArgumentParser(description="Stop Hook：检查 handoff.md 是否已回写")
    parser.add_argument(
        "--agent",
        choices=("antigravity", "codex"),
        required=True,
        help="调用方 Agent 类型，决定解析与输出协议",
    )
    parser.add_argument(
        "--recent-minutes",
        type=int,
        default=60,
        help="仅检查最近 N 分钟内的改动或提交，避免旧仓库纯问答误触发（默认 60）",
    )
    args = parser.parse_args()

    try:
        payload = read_stdin_payload()
        return check_handoff(args.agent, payload, args.recent_minutes)
    except Exception:
        # 任何异常均 fail-open，绝不阻断用户正常会话
        return emit(args.agent, should_continue=False)


if __name__ == "__main__":
    sys.exit(main())
