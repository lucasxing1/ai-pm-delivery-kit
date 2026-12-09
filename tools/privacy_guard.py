#!/usr/bin/env python3
"""Open-source pre-publish privacy, secret, PII, and blocklist scanner."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import sys
from typing import Dict, List, Optional, Pattern, Tuple

SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules"}


def _build_rules() -> List[Tuple[str, Pattern[str]]]:
    # Patterns are assembled dynamically so this scanner never triggers on itself.
    priv_key = "-----BEGIN " + "(?:RSA|EC|OPENSSH|DSA|PGP) " + "PRIVATE KEY-----"
    gh_tok = "gh" + "[pousr]_[A-Za-z0-9]{20,}"
    gh_pat = "github_" + "pat_[A-Za-z0-9_]{20,}"
    sk_tok = "sk" + "-[A-Za-z0-9]{20,}"
    aws_key = "AKIA" + "[0-9A-Z]{16}"
    google_key = "AIza" + "[0-9A-Za-z_-]{30,}"
    slack_tok = "xox" + "[baprs]-[A-Za-z0-9-]{10,}"
    jwt_tok = "eyJ" + "[A-Za-z0-9_-]{20,}\\.[A-Za-z0-9_-]{20,}\\.[A-Za-z0-9_-]{10,}"
    cn_mobile = r"(?<!\d)1[3-9]\d{9}(?!\d)"
    email = r"[A-Za-z0-9._%+-]+@" + r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
    mac_home = "/" + "Users/" + r"[A-Za-z0-9._-]+"
    win_home = r"C:\\" + r"Users\\" + r"[A-Za-z0-9._-]+"

    return [
        ("secret:private_key", re.compile(priv_key)),
        ("secret:github_token", re.compile(f"{gh_tok}|{gh_pat}")),
        ("secret:api_key", re.compile(f"{sk_tok}|{aws_key}|{google_key}|{slack_tok}")),
        ("secret:jwt_token", re.compile(jwt_tok)),
        ("pii:cn_mobile", re.compile(cn_mobile)),
        ("pii:email", re.compile(email)),
        ("pii:local_path", re.compile(f"{mac_home}|{win_home}", re.IGNORECASE)),
    ]


RULES = _build_rules()


@dataclass(frozen=True)
class Finding:
    file: str
    line: int
    rule: str
    preview: str


def _redact(text: str) -> str:
    if len(text) <= 8:
        return "***"
    return f"{text[:4]}***{text[-3:]}"


def _is_binary(path: Path) -> bool:
    try:
        chunk = path.read_bytes()[:4096]
    except OSError:
        return True
    if b"\x00" in chunk:
        return True
    try:
        chunk.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


def load_blocklist(path: Optional[Path]) -> List[str]:
    if path is None:
        return []
    if not path.is_file():
        raise FileNotFoundError(f"Blocklist file not found: {path}")
    terms: List[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        term = raw.strip()
        if term and not term.startswith("#"):
            terms.append(term)
    return terms


def scan_repository(root: Path, blocklist_terms: Optional[List[str]] = None) -> Dict[str, object]:
    if not root.exists():
        raise FileNotFoundError(f"Scan root not found: {root}")

    terms = blocklist_terms or []
    term_patterns = [
        (f"blocklist:{term}", re.compile(re.escape(term), re.IGNORECASE)) for term in terms
    ]
    all_rules = RULES + term_patterns

    findings: List[Finding] = []
    files_scanned = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            file_path = Path(dirpath) / filename
            if _is_binary(file_path):
                continue
            try:
                content = file_path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue

            files_scanned += 1
            rel_path = file_path.relative_to(root).as_posix()

            for line_no, line in enumerate(content.splitlines(), start=1):
                for rule_name, pattern in all_rules:
                    match = pattern.search(line)
                    if match:
                        findings.append(
                            Finding(
                                file=rel_path,
                                line=line_no,
                                rule=rule_name,
                                preview=_redact(match.group(0)),
                            )
                        )

    return {
        "status": "CLEAN" if not findings else "VIOLATIONS_FOUND",
        "files_scanned": files_scanned,
        "violation_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def render_text(result: Dict[str, object]) -> str:
    findings = result["findings"]
    assert isinstance(findings, list)
    lines = [
        f"Privacy Guard: {result['status']} "
        f"({result['files_scanned']} files scanned, {result['violation_count']} findings)"
    ]
    for f in findings:
        lines.append(f"  - {f['file']}:{f['line']} [{f['rule']}] ({f['preview']})")
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scan repository text files for secrets, PII, local paths, and blocklist terms."
    )
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root to scan")
    parser.add_argument(
        "--blocklist", type=Path, default=None, help="Optional newline-delimited blocklist file"
    )
    parser.add_argument(
        "--format", choices=("text", "json"), default="text", help="Output format (default: text)"
    )
    args = parser.parse_args(argv)

    try:
        terms = load_blocklist(args.blocklist)
        result = scan_repository(args.root.resolve(), terms)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(render_text(result), end="")

    return 0 if result["violation_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
