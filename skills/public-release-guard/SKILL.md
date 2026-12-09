---
name: public-release-guard
description: Pre-publish open-source privacy, secret, PII, and confidentiality gate scanning repositories before commit or push.
---

# Public Release Guard

Prevent accidental leakage of credentials, personal identifiers, local machine paths, or confidential employer/client material prior to public release.

## 1. Automated Scan

Run [../../tools/privacy_guard.py](../../tools/privacy_guard.py) across the repository root:

```bash
python3 tools/privacy_guard.py --root . --format text
```

Optionally pass a local, untracked custom blocklist file (kept outside the repo) for organization-specific terms:

```bash
python3 tools/privacy_guard.py --root . --blocklist ~/.config/release-blocklist.txt
```

## 2. What Is Checked

1. **Secret Patterns**: Private key headers, personal access tokens, cloud access keys, API keys, Slack tokens, and JWTs.
2. **Personal Data (PII)**: Private email addresses, mobile phone numbers, and local machine home paths.
3. **Custom Blocklist Terms**: Case-insensitive exact substring checks from an external blocklist file.

## 3. Manual Gate Checklist

Complete [../../PRIVACY_CHECKLIST.md](../../PRIVACY_CHECKLIST.md) before pushing:
- Confirm all fixtures use synthetic identifiers and synthetic numbers.
- Confirm removing internal names does not still allow inference of a real confidential project.
- Never bypass or ignore a non-zero exit code without remediating the flagged line.
