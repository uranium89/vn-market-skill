#!/usr/bin/env bash
# Link or copy this skill into the agent directories on this machine.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="vn-market"  # must match the name field in SKILL.md
MODE="link"
TARGETS=()
VERSION="$(sed -n 's/^version: *//p' "$ROOT/SKILL.md" | head -1)"

usage() {
  cat <<'EOF'
usage: ./install.sh [--copy] [--dir PATH]...

  --copy       copy instead of symlink
  --dir PATH   install into PATH/<name> (repeatable)
  default      every agent directory that exists on this machine
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --copy) MODE="copy"; shift ;;
    --dir) TARGETS+=("$2"); shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown option: $1" >&2; usage; exit 2 ;;
  esac
done

if [ ${#TARGETS[@]} -eq 0 ]; then
  for candidate in "$HOME/.claude/skills" "$HOME/.config/opencode/skills" "$HOME/.codex/skills"; do
    [ -d "$candidate" ] && TARGETS+=("$candidate")
  done
fi

if [ ${#TARGETS[@]} -eq 0 ]; then
  echo "no agent skills directory found. Pass one explicitly:" >&2
  echo "  ./install.sh --dir ~/.claude/skills" >&2
  exit 1
fi

for base in "${TARGETS[@]}"; do
  mkdir -p "$base"
  dest="$base/$NAME"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    if [ "$MODE" = "copy" ]; then
      rm -rf "$dest"
    else
      rm -f "$dest"
    fi
  fi
  if [ "$MODE" = "copy" ]; then
    cp -R "$ROOT" "$dest"
    rm -rf "$dest/.git"
    echo "copied   $dest"
  else
    ln -s "$ROOT" "$dest"
    echo "linked   $dest"
  fi
done

if python3 "$ROOT/scripts/check.py"; then
  echo "vn-market $VERSION installed, skill checks passed"
else
  echo "skill checks failed, see above" >&2
  exit 1
fi
