#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SKILLS_SRC="${REPO_ROOT}/skills"

TARGET=""
DRY_RUN=0

usage() {
  cat <<'EOF'
Usage: scripts/install_skills.sh --target <claude|codex|agents|cursor> [--dry-run]

Install all skills from ./skills/ into your coding agent skills directory.

Options:
  --target   Agent target: claude | codex | agents | cursor
  --dry-run  Print planned copy operations without writing files
  -h, --help Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      [[ $# -ge 2 ]] || { echo "Error: --target requires a value" >&2; exit 2; }
      TARGET="$2"
      shift 2
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: Unknown option '$1'" >&2
      usage >&2
      exit 2
      ;;
  esac
done

case "${TARGET}" in
  claude)
    DEST_DIR="${HOME}/.claude/skills"
    ;;
  codex)
    DEST_DIR="${HOME}/.codex/skills"
    ;;
  agents)
    DEST_DIR="${HOME}/.agents/skills"
    ;;
  cursor)
    DEST_DIR="${HOME}/.cursor/skills"
    ;;
  *)
    echo "Error: --target must be one of: claude, codex, agents, cursor" >&2
    usage >&2
    exit 2
    ;;
esac

if [[ ! -d "${SKILLS_SRC}" ]]; then
  echo "Error: Skills directory not found: ${SKILLS_SRC}" >&2
  exit 1
fi

if [[ "${DRY_RUN}" -eq 0 ]]; then
  mkdir -p "${DEST_DIR}"
fi

installed=0
for skill_dir in "${SKILLS_SRC}"/*; do
  [[ -d "${skill_dir}" && -f "${skill_dir}/SKILL.md" ]] || continue
  skill_name="$(basename "${skill_dir}")"
  target_path="${DEST_DIR}/${skill_name}"

  if [[ "${DRY_RUN}" -eq 1 ]]; then
    echo "[dry-run] install ${skill_name} -> ${target_path}"
  else
    rm -rf "${target_path}"
    cp -R "${skill_dir}" "${target_path}"
    echo "Installed ${skill_name} -> ${target_path}"
  fi
  installed=$((installed + 1))
done

echo "Done (${installed} skills processed for target '${TARGET}')."
