#!/usr/bin/env bash
# Runs every check CI runs: formatting, lint, and strict type analysis.
# Prereqs: `rokit install` and `wally install` (type analysis resolves Packages/).
set -euo pipefail
cd "$(dirname "$0")/.."

TYPES_URL="https://raw.githubusercontent.com/JohnnyMorganz/luau-lsp/main/scripts/globalTypes.d.luau"

stylua --check src
selene src
rojo sourcemap default.project.json --output sourcemap.json
[ -f globalTypes.d.luau ] || curl -sSfL -o globalTypes.d.luau "$TYPES_URL"
luau-lsp analyze \
	--platform=roblox \
	--sourcemap=sourcemap.json \
	--definitions=@roblox=globalTypes.d.luau \
	--base-luaurc=.luaurc \
	--ignore="Packages/**" \
	--ignore="ServerPackages/**" \
	src
echo "All checks passed."
