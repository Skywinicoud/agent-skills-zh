#!/usr/bin/env python3
"""agent-skills-zh :: multi-platform build & validation.

Zero third-party dependencies. Reads every ``skills/<name>/SKILL.md`` and emits
platform-specific bundles under ``dist/``:

    dist/claude/<name>/SKILL.md      verbatim (Anthropic / WorkBuddy style)
    dist/codex/<name>/SKILL.md       + dist/codex/AGENTS.md router
    dist/deepseek/<name>.prompt.md   single flattened prompt file
    dist/harness/<name>/...          manifest.json + prompt.md (generic)
    dist/index.json                  machine-readable registry

Usage:
    python scripts/build.py            # build dist/
    python scripts/build.py --check    # validate only, exit 1 on problems
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
DIST_DIR = ROOT / "dist"

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_DESCRIPTION = 1024
# Raw third-party corpora are never redistributed; derived references are kept.
EXCLUDE_GLOBS = ("ocr-corpus-full.txt", "*.zip", "__pycache__", "*.pyc")


# --------------------------------------------------------------------------- #
# frontmatter parsing (deliberately minimal: no PyYAML dependency)
# --------------------------------------------------------------------------- #
def split_frontmatter(text: str) -> tuple[str, str]:
    if not text.startswith("---"):
        return "", text
    end = text.find("\n---", 3)
    if end == -1:
        return "", text
    return text[3:end], text[end + 4 :].lstrip("\n")


def parse_frontmatter(block: str) -> dict[str, str]:
    data: dict[str, str] = {}
    key = None
    quote = None
    buf: list[str] = []

    def flush() -> None:
        nonlocal key, buf, quote
        if key is not None:
            data[key] = "\n".join(buf).strip()
        key, buf, quote = None, [], None

    for raw in block.splitlines():
        if quote:
            buf.append(raw)
            if raw.rstrip().endswith(quote):
                line = "\n".join(buf).rstrip()
                buf = [line[: -len(quote)] if quote else line]
                quote = None
                flush()
            continue
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            continue
        k, _, v = stripped.partition(":")
        flush()
        key = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] in "'\"" and not (v.endswith(v[0]) and len(v) > 1):
            quote = v[0]
            buf = [v[1:]]
            continue
        if len(v) >= 2 and v[0] in "'\"" and v.endswith(v[0]):
            v = v[1:-1]
        buf = [v]
        flush()
    flush()
    return data


# --------------------------------------------------------------------------- #
# discovery + validation
# --------------------------------------------------------------------------- #
def discover() -> tuple[list[dict], list[str]]:
    problems: list[str] = []
    skills: list[dict] = []
    if not SKILLS_DIR.is_dir():
        return [], [f"missing directory: {SKILLS_DIR}"]

    for path in sorted(SKILLS_DIR.iterdir()):
        if not path.is_dir() or path.name.startswith((".", "_")):
            continue
        skill_md = path / "SKILL.md"
        if not skill_md.is_file():
            problems.append(f"{path.name}: SKILL.md not found")
            continue
        text = skill_md.read_text(encoding="utf-8")
        fm_block, body = split_frontmatter(text)
        if not fm_block:
            problems.append(f"{path.name}: missing YAML frontmatter")
            continue
        meta = parse_frontmatter(fm_block)
        name = meta.get("name", "")
        desc = meta.get("description", "")
        if not NAME_RE.match(name):
            problems.append(f"{path.name}: invalid name '{name}' (lowercase-kebab required)")
        if name != path.name:
            problems.append(f"{path.name}: frontmatter name '{name}' != directory name")
        if not desc:
            problems.append(f"{path.name}: empty description")
        elif len(desc) > MAX_DESCRIPTION:
            problems.append(f"{path.name}: description {len(desc)} chars (max {MAX_DESCRIPTION})")
        if not body.strip():
            problems.append(f"{path.name}: empty body")

        skills.append(
            {
                "name": name or path.name,
                "dir": path,
                "description": desc,
                "version": (meta.get("version") or "0.1.0").lstrip("vV") or "0.1.0",
                "author": meta.get("author", ""),
                "license": meta.get("license", "MIT"),
                "tags": [t.strip() for t in re.split(r"[,，]", meta.get("tags", "")) if t.strip()],
                "body": body,
                "files": sorted(
                    str(p.relative_to(path)).replace("\\", "/")
                    for p in path.rglob("*")
                    if p.is_file() and not _excluded(p)
                ),
            }
        )
    return skills, problems


def _excluded(p: Path) -> bool:
    for pattern in EXCLUDE_GLOBS:
        if p.match(pattern) or any(part == pattern.lstrip("*") for part in p.parts):
            return True
    return False


# --------------------------------------------------------------------------- #
# emitters
# --------------------------------------------------------------------------- #
def flatten(skill: dict, deep: bool = False) -> str:
    """Self-contained prompt: SKILL.md body + inlined references.

    ``deep=False`` inlines only the top level of ``references/`` and merely
    *lists* nested corpora — keeps the system message inside a normal context
    budget. ``deep=True`` inlines everything, for offline / large-context use.
    """
    parts = [
        f"# {skill['name']}\n",
        f"> 版本 {skill['version']} · 许可 {skill['license']}\n",
        skill["body"].strip(),
    ]
    top_refs = [
        f
        for f in skill["files"]
        if re.fullmatch(r"references/[^/]+\.md", f)
    ]
    nested_refs = [
        f
        for f in skill["files"]
        if f.startswith("references/") and f.endswith(".md") and f not in top_refs
    ]
    for ref in (top_refs + nested_refs if deep else top_refs):
        content = (skill["dir"] / ref).read_text(encoding="utf-8").strip()
        parts.append(f"\n\n---\n\n## 附录 · {ref[len('references/'):-3]}\n\n{content}")

    if nested_refs and not deep:
        listing = "\n".join(f"- `{r}`" for r in nested_refs)
        parts.append(
            "\n\n---\n\n## 附录 · 深度语料（未内联）\n\n"
            "以下文件属于按需查阅的深度语料，本单文件未内联以减少体积。"
            "需要时请读取原文件：\n\n" + listing
        )

    scripts = [f for f in skill["files"] if f.startswith("scripts/")]
    if scripts:
        listing = "\n".join(f"- `{s}`" for s in scripts)
        parts.append(
            "\n\n---\n\n## 附录 · 随附脚本\n\n"
            "以下脚本位于本技能目录 `scripts/`，需要时直接运行：\n\n" + listing
        )
    return "\n".join(parts).strip() + "\n"


def emit(skills: list[dict]) -> dict:
    # Emit in place instead of wiping dist/: keeps the build safe to run while a
    # preview server or editor has files open, and avoids mass-delete prompts.
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    index = []

    for skill in skills:
        name = skill["name"]

        # claude / workbuddy: verbatim tree
        target = DIST_DIR / "claude" / name
        shutil.copytree(skill["dir"], target, ignore=shutil.ignore_patterns(*EXCLUDE_GLOBS), dirs_exist_ok=True)

        # codex: skill dir + shared AGENTS.md router (written once, below)
        target = DIST_DIR / "codex" / "skills" / name
        shutil.copytree(skill["dir"], target, ignore=shutil.ignore_patterns(*EXCLUDE_GLOBS), dirs_exist_ok=True)

        # deepseek: one flattened prompt per skill, plus a full variant when the
        # skill carries nested corpora that would blow past a context budget
        ds_dir = DIST_DIR / "deepseek"
        ds_dir.mkdir(parents=True, exist_ok=True)
        (ds_dir / f"{name}.prompt.md").write_text(flatten(skill), encoding="utf-8")
        has_nested = any(re.fullmatch(r"references/[^/]+/.+\.md", f) for f in skill["files"])
        if has_nested:
            (ds_dir / f"{name}.prompt.full.md").write_text(
                flatten(skill, deep=True), encoding="utf-8"
            )

        # generic harness: manifest + prompt + assets
        h_dir = DIST_DIR / "harness" / name
        h_dir.mkdir(parents=True, exist_ok=True)
        (h_dir / "prompt.md").write_text(flatten(skill), encoding="utf-8")
        if has_nested:
            (h_dir / "prompt.full.md").write_text(flatten(skill, deep=True), encoding="utf-8")
        manifest = {
            "name": name,
            "version": skill["version"],
            "description": skill["description"],
            "entry": "prompt.md",
            "entry_full": "prompt.full.md" if has_nested else None,
            "format": "markdown",
            "inputs": ["user-request"],
            "license": skill["license"],
            "source": f"skills/{name}/SKILL.md",
            "assets": [f for f in skill["files"] if not f.startswith(("references/", "scripts/"))],
            "deferred": [f for f in skill["files"] if re.fullmatch(r"references/[^/]+/.+\.md", f)],
        }
        (h_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

        index.append(
            {
                "name": name,
                "version": skill["version"],
                "description": skill["description"],
                "tags": skill["tags"],
                "license": skill["license"],
                "paths": {
                    "claude": f"dist/claude/{name}/SKILL.md",
                    "codex": f"dist/codex/skills/{name}/SKILL.md",
                    "deepseek": f"dist/deepseek/{name}.prompt.md",
                    "deepseek_full": f"dist/deepseek/{name}.prompt.full.md" if has_nested else None,
                    "harness": f"dist/harness/{name}",
                },
            }
        )

    # codex router
    codex_dir = DIST_DIR / "codex"
    codex_dir.mkdir(parents=True, exist_ok=True)
    rows = "\n".join(
        f"| `{s['name']}` | {_short(s['description'])} | `skills/{s['name']}/SKILL.md` |"
        for s in skills
    )
    (codex_dir / "AGENTS.md").write_text(
        "# AGENTS.md — agent-skills-zh\n\n"
        "中文 Agent 技能集。按任务类型选取技能，先读对应 `SKILL.md` 再执行。\n\n"
        "| 技能 | 适用任务 | 入口 |\n| --- | --- | --- |\n" + rows + "\n\n"
        "规则：命中技能后必须先完整读取其 `SKILL.md`；"
        "技能内的 `references/` 为按需查阅的细则，`scripts/` 为可直接运行的脚本。\n",
        encoding="utf-8",
    )

    registry = {
        "schema": "agent-skills-zh/index@1",
        "generated": date.today().isoformat(),
        "count": len(index),
        "skills": index,
    }
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    (DIST_DIR / "index.json").write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return registry


def _short(text: str, limit: int = 90) -> str:
    first = text.split("。")[0].strip()
    return first if len(first) <= limit else first[: limit - 1] + "…"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate only, do not write dist/")
    args = parser.parse_args()

    skills, problems = discover()
    if problems:
        print("validation failed:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    if not skills:
        print("validation failed: no skills found", file=sys.stderr)
        return 1

    print(f"validated {len(skills)} skill(s)")
    for s in skills:
        print(f"  ok  {s['name']:<24} v{s['version']:<10} {len(s['files'])} file(s)")

    if args.check:
        return 0

    registry = emit(skills)
    print(f"built dist/ ({registry['count']} skills x 4 targets)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
