#!/usr/bin/env python3
"""Validate skill frontmatter, line budgets, and relative markdown links."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys
from typing import Dict, List, Optional, Tuple

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def parse_frontmatter(text: str) -> Tuple[Optional[Dict[str, str]], int]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, len(lines)

    end_idx: Optional[int] = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, len(lines)

    meta: Dict[str, str] = {}
    for line in lines[1:end_idx]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        meta[key.strip()] = val.strip().strip('"').strip("'")
    return meta, len(lines)


def validate_links(md_path: Path, repo_root: Path) -> List[str]:
    errors: List[str] = []
    content = md_path.read_text(encoding="utf-8")
    for raw_target in LINK_RE.findall(content):
        target = raw_target.strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        file_part = target.split("#", 1)[0].strip()
        if not file_part:
            continue
        resolved = (md_path.parent / file_part).resolve()
        if not resolved.exists():
            rel_md = md_path.relative_to(repo_root).as_posix()
            errors.append(f"{rel_md}: broken relative link -> {raw_target}")
    return errors


def validate_skills(root: Path, max_lines: int = 180) -> Tuple[List[str], int]:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return [f"Missing skills directory under {root}"], 0

    skill_files = sorted(skills_dir.glob("*/SKILL.md"))
    if not skill_files:
        return [f"No skills/*/SKILL.md files found under {skills_dir}"], 0

    errors: List[str] = []
    for skill_md in skill_files:
        skill_dir = skill_md.parent
        rel_skill = skill_md.relative_to(root).as_posix()
        text = skill_md.read_text(encoding="utf-8")
        meta, line_count = parse_frontmatter(text)

        if meta is None:
            errors.append(f"{rel_skill}: missing or unclosed YAML frontmatter")
        else:
            name = meta.get("name", "")
            desc = meta.get("description", "")
            if not name:
                errors.append(f"{rel_skill}: frontmatter missing non-empty 'name'")
            elif name != skill_dir.name:
                errors.append(
                    f"{rel_skill}: frontmatter name {name!r} does not match folder {skill_dir.name!r}"
                )
            if not desc:
                errors.append(f"{rel_skill}: frontmatter missing non-empty 'description'")

        if line_count > max_lines:
            errors.append(f"{rel_skill}: line count {line_count} exceeds max {max_lines}")

        errors.extend(validate_links(skill_md, root))

        refs_dir = skill_dir / "references"
        if refs_dir.is_dir():
            for ref_md in sorted(refs_dir.glob("*.md")):
                errors.extend(validate_links(ref_md, root))

    return errors, len(skill_files)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate SKILL.md YAML frontmatter, line budgets, and relative links."
    )
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root path")
    parser.add_argument("--max-lines", type=int, default=180, help="Max lines per SKILL.md")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    errors, count = validate_skills(root, max_lines=args.max_lines)
    if errors:
        print(f"Skill validation FAILED ({count} skills checked, {len(errors)} error(s)):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"Skill validation PASSED ({count} skills checked, 0 errors).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
