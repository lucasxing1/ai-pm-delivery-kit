# Privacy and Public Release Checklist

Run this checklist and `python3 tools/privacy_guard.py --root .` before every public commit or release.

## 1. Secrets & Credentials

- [ ] No API keys, bearer tokens, passwords, or private keys (`BEGIN ... PRIVATE KEY`, `sk-`, `ghp_`, `AKIA`, `AIza`, `xox*`, JWTs)
- [ ] No `.env` files, cookies, or session tokens in fixtures or docs
- [ ] No real credentials inside CI workflows or test suites

## 2. Personal Privacy (PII)

- [ ] No private email addresses, mobile phone numbers, or messaging IDs
- [ ] No local machine usernames or absolute home directory paths
- [ ] No screenshots containing browser tabs, bookmarks, or internal URLs

## 3. Confidentiality & Originality

- [ ] No employer names, internal platform names, or internal codenames
- [ ] No real customer orders, financial totals, or proprietary schemas
- [ ] All fixtures (`examples/`) and test cases use 100% synthetic data
- [ ] All skills, docs, and CLI operators are original work

## 4. Automated Verification

- [ ] `python3 tools/privacy_guard.py --root .` exits `0`
- [ ] `python3 tools/validate_skills.py --root .` exits `0`
- [ ] `python3 -m unittest discover -s tests -v` passes completely
