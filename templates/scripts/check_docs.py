#!/usr/bin/env python3
"""通用文档一致性检查（零第三方依赖，约定优于配置）。

默认检查项：
1. Markdown 相对链接目标是否存在（跳过外链与页内锚点）。
2. 正文反引号包裹的仓库内路径是否有效，且不含本机绝对路径（支持“路径基准：”声明）。
3. `.agents/skills/<dir>/SKILL.md` 的顶部元数据（name 唯一且与目录同名，description 非空）。

用法：
    python scripts/docs-check/check_docs.py
    python scripts/docs-check/check_docs.py --clean-checkout
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BT = chr(96)

# 自动跳过的非受治理目录（构建产物、依赖缓存、临时与日志目录）。
SKIP_PARTS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "target",
    "temp",
    "logs",
    "__pycache__",
    ".next",
    ".nuxt",
    ".cache",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
}

# 干净检出（如 CI 环境）可能不存在但允许在文档中引用的本地忽略路径。
LOCAL_ONLY_PATHS = frozenset(
    (ROOT / rel).resolve()
    for rel in (
        "temp",
        "logs",
        "handoff.md",
        ".env",
        "docs/密码",
        "docs/密码/README.md",
    )
)

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
BASELINE_RE = re.compile(r"路径基准：" + BT + r"([^" + BT + r"]+)" + BT)
SKILL_FRONTMATTER_RE = re.compile(r"\A---[ \t]*\n(.*?)^---[ \t]*$", re.M | re.S)
PATH_TOKEN_RE = re.compile(BT + r"([^" + BT + r"\n]+)" + BT)
ABSOLUTE_RE = re.compile(r"^(?:[A-Za-z]:[\\/]|/(?:home|Users|mnt|opt|var|etc|tmp)/)")

# 明显不属于仓库内文件路径的前缀（MIME、分支名、常见包作用域、构建产物）。
NON_PATH_PREFIXES = (
    "text/",
    "application/",
    "image/",
    "audio/",
    "video/",
    "multipart/",
    "feat/",
    "fix/",
    "chore/",
    "refactor/",
    "docs/",
    "test/",
    "release/",
    "hotfix/",
    "dist/",
    "build/",
    "target/",
    "node_modules/",
    ".venv/",
    "@",
)

# docs/ 本身是合法仓库目录，仅排除 Git 分支命名误判时不能把 docs/ 放进 NON_PATH_PREFIXES。
NON_PATH_PREFIXES = tuple(p for p in NON_PATH_PREFIXES if p != "docs/")

COMMAND_START_RE = re.compile(
    r"^(?:python(?:\d+(?:\.\d+)*)?|py|uv|pip|npm|npx|pnpm|yarn|node|git|docker|cargo|go|mvn|gradle|pwsh|powershell|bash|sh|pytest|ruff|mypy|tsc)(?:\s|$)",
    re.I,
)
HTTP_ENDPOINT_RE = re.compile(r"^(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+/")


def display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def discover_markdown_files() -> list[Path]:
    files: list[Path] = []
    for path in sorted(ROOT.rglob("*.md")):
        rel_parts = path.relative_to(ROOT).parts
        if SKIP_PARTS.intersection(rel_parts):
            continue
        files.append(path)
    return files


def strip_fenced_code_blocks(text: str) -> str:
    """移除围栏代码块，避免示例代码中的占位路径或假链接被误报。"""
    lines: list[str] = []
    fence: tuple[str, int] | None = None
    for line in text.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if marker is None:
            if fence is None:
                lines.append(line)
            continue
        run = marker.group(1)
        if fence is None:
            fence = (run[0], len(run))
            continue
        ch, min_len = fence
        if re.fullmatch(r" {0,3}" + re.escape(ch) + r"{" + str(min_len) + r",}[ \t]*", line):
            fence = None
    return "\n".join(lines)


def check_links(files: list[Path], *, clean_checkout: bool = False) -> list[str]:
    problems: list[str] = []
    for path in files:
        prose = strip_fenced_code_blocks(path.read_text(encoding="utf-8"))
        for match in LINK_RE.finditer(prose):
            target = match.group(1).strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "#", "file://")):
                continue
            raw = target.split("#", 1)[0].strip()
            if not raw:
                continue
            relative = urllib.parse.unquote(raw)
            candidate = (path.parent / relative).resolve()
            if not candidate.exists():
                if clean_checkout and candidate in LOCAL_ONLY_PATHS:
                    continue
                problems.append(f"{display(path)} -> 链接目标不存在: {target}")
    return problems


def skill_field(header: str, key: str) -> str:
    match = re.search(rf"^{key}:[ \t]*(.*)$", header, re.M)
    if match is None:
        return ""
    value = match.group(1).strip()
    quoted = re.fullmatch(r"""(["'])(.*?)\1(?:[ \t]+#.*)?""", value)
    if quoted:
        return quoted.group(2).strip()
    value = re.split(r"(?:^|\s)#", value, maxsplit=1)[0].rstrip()
    if key == "description" and re.fullmatch(r"[|>][-+]?", value):
        block = re.match(r"\n((?:[ \t]+[^\n]*\n|\n)*)", header[match.end() :])
        return block.group(1).strip() if block else ""
    return "" if value.lower() in {"null", "~", "[]", "{}"} else value


def check_skill_metadata(files: list[Path]) -> list[str]:
    problems: list[str] = []
    names: dict[str, Path] = {}
    for path in files:
        parts = path.relative_to(ROOT).parts
        if len(parts) != 4 or parts[:2] != (".agents", "skills") or parts[-1] != "SKILL.md":
            continue
        header = SKILL_FRONTMATTER_RE.match(path.read_text(encoding="utf-8"))
        if header is None:
            problems.append(f"{display(path)} -> 缺少完整的 YAML frontmatter")
            continue
        name = skill_field(header.group(1), "name")
        if not name:
            problems.append(f"{display(path)} -> name 缺失或为空")
        else:
            if name != path.parent.name:
                problems.append(f"{display(path)} -> name ({name}) 与目录名 ({path.parent.name}) 不一致")
            if name in names:
                problems.append(f"{display(path)} -> name ({name}) 与 {display(names[name])} 重复")
            names.setdefault(name, path)
        if not skill_field(header.group(1), "description"):
            problems.append(f"{display(path)} -> description 缺失或为空")
    return problems


def extract_path_tokens(prose: str) -> list[str]:
    tokens: list[str] = []
    for match in PATH_TOKEN_RE.finditer(prose):
        token = match.group(1).strip()
        if not token:
            continue
        if " " in token and (
            COMMAND_START_RE.match(token)
            or HTTP_ENDPOINT_RE.match(token)
            or re.search(r"(?:^|\s)--?[A-Za-z][A-Za-z0-9_-]*(?:\s|$)", token)
        ):
            continue
        if any(ch in token for ch in ("<", ">", "*", "=", "$", "{", "}", "...")):
            continue
        if token.startswith(("-", "#", "~", "http://", "https://")):
            continue
        if "/" not in token and "\\" not in token:
            continue
        if token.startswith("/"):
            if ABSOLUTE_RE.match(token):
                tokens.append(token)
            continue
        if "::" in token or token.startswith(NON_PATH_PREFIXES):
            continue
        # 排除明显为“A/B”中文或短词并列（如 格式化/Lint、前端/后端、push/PR）
        if re.search(r"[\u4e00-\u9fff]", token) and "." not in token and not token.endswith("/"):
            continue
        if re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_-]+", token) and "." not in token:
            # 仅当首段像真实目录时才校验，避免误判类似 "CI/CD"、"Lint/Test"
            first = token.split("/", 1)[0]
            if not (ROOT / first).exists():
                continue
        tokens.append(token)
    return tokens


def check_inline_paths(files: list[Path], *, clean_checkout: bool = False) -> list[str]:
    problems: list[str] = []
    for path in files:
        # 跳过私密索引文件内的路径细节校验
        if "密码" in path.relative_to(ROOT).parts:
            continue
        prose = strip_fenced_code_blocks(path.read_text(encoding="utf-8"))
        baseline_match = BASELINE_RE.search(prose)
        baseline = (ROOT / baseline_match.group(1).strip().strip("/")) if baseline_match else None

        for token in extract_path_tokens(prose):
            if ABSOLUTE_RE.match(token):
                problems.append(f"{display(path)} -> 禁止使用本机绝对路径: {token}")
                continue
            normalized = token.rstrip("/")
            bases = [b for b in (baseline, path.parent, ROOT) if b is not None]
            hits: set[Path] = set()
            local_ok = False
            for base in bases:
                candidate = (base / normalized).resolve()
                try:
                    candidate.relative_to(ROOT.resolve())
                except ValueError:
                    continue
                if candidate.exists():
                    hits.add(candidate)
                elif clean_checkout and candidate in LOCAL_ONLY_PATHS:
                    local_ok = True
            if not hits and not local_ok:
                problems.append(f"{display(path)} -> 引用路径不存在: `{token}`")
            elif len(hits) > 1:
                problems.append(f"{display(path)} -> 引用路径有歧义: `{token}`")
    return problems


def run_checks(*, clean_checkout: bool = False) -> int:
    files = discover_markdown_files()
    all_problems: list[tuple[str, list[str]]] = [
        ("链接检查", check_links(files, clean_checkout=clean_checkout)),
        ("Skill 元数据检查", check_skill_metadata(files)),
        ("引用路径检查", check_inline_paths(files, clean_checkout=clean_checkout)),
    ]

    failed = False
    for title, problems in all_problems:
        if problems:
            failed = True
            print(f"[FAIL] {title} ({len(problems)}):")
            for item in problems:
                print(f"  - {item}")
        else:
            print(f"[PASS] {title}")

    print(f"已扫描 {len(files)} 份 Markdown 文件。")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="通用文档一致性检查")
    parser.add_argument(
        "--clean-checkout",
        action="store_true",
        help="干净检出模式（如 CI），忽略本地产物路径（temp/logs/handoff.md 等）",
    )
    args = parser.parse_args()
    return run_checks(clean_checkout=args.clean_checkout)


if __name__ == "__main__":
    sys.exit(main())
