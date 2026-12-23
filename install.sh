#!/usr/bin/env sh
# Install the Personal Manufacturing skill folder for one or more agents.
#
#   ./install.sh                 Claude Code   (~/.claude/skills/personal-manufacturing)
#   ./install.sh --codex         Codex         (~/.codex/skills/personal-manufacturing)
#   ./install.sh --agents        shared folder (~/.agents/skills/personal-manufacturing)
#   ./install.sh --all           all three
#   ./install.sh --link ...      symlink instead of copy (follows this checkout)
#   ./install.sh --dir PATH      any other skills folder
#
# An existing copy is replaced only when it was installed by this script.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
name=personal-manufacturing
src="$here/skills/$name"
mode=copy
targets=""

while [ $# -gt 0 ]; do
  case "$1" in
    --claude) targets="$targets $HOME/.claude/skills" ;;
    --codex) targets="$targets $HOME/.codex/skills" ;;
    --agents) targets="$targets $HOME/.agents/skills" ;;
    --all) targets="$targets $HOME/.claude/skills $HOME/.codex/skills $HOME/.agents/skills" ;;
    --link) mode=link ;;
    --dir) shift; targets="$targets $1" ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
[ -n "$targets" ] || targets="$HOME/.claude/skills"

for dir in $targets; do
  dest="$dir/$name"
  mkdir -p "$dir"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    if [ -L "$dest" ] || [ -f "$dest/.pm-installed" ]; then
      rm -rf -- "$dest"
    else
      echo "skip: $dest exists and was not installed by this script" >&2
      continue
    fi
  fi
  if [ "$mode" = link ]; then
    ln -s "$src" "$dest"
  else
    cp -R "$src" "$dest"
    : > "$dest/.pm-installed"
  fi
  echo "installed: $dest ($mode)"
done
echo "Restart your agent, then tell it what you want to make."
