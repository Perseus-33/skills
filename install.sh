#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$HOME/.gemini/config/skills" "$HOME/.codex/skills"
cp -r "$DIR/antigravity/skills/." "$HOME/.gemini/config/skills/"
cp "$DIR/antigravity/GEMINI.md" "$HOME/.gemini/config/GEMINI.md"
cp -r "$DIR/codex/skills/." "$HOME/.codex/skills/"
cp "$DIR/codex/AGENTS.md" "$HOME/.codex/AGENTS.md"

echo "Installed Antigravity skills -> ~/.gemini/config/skills ($(ls -1 "$DIR/antigravity/skills" | wc -l) skills + GEMINI.md)"
echo "Installed Codex skills       -> ~/.codex/skills ($(ls -1 "$DIR/codex/skills" | wc -l) skills + AGENTS.md)"
echo "Restart Antigravity / Codex to pick up all skills."
