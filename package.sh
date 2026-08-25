#!/usr/bin/env bash
# Builds the Chrome Web Store upload zip containing only runtime files.
set -euo pipefail
cd "$(dirname "$0")"

version=$(node -p "require('./manifest.json').version" 2>/dev/null \
  || sed -n 's/.*"version"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' manifest.json | head -1)
out="fullsnap-${version}.zip"

rm -f "$out"
zip -r -X "$out" \
  manifest.json \
  background.js \
  content.js \
  options.html \
  options.js \
  icons/icon16.png \
  icons/icon48.png \
  icons/icon128.png > /dev/null

echo "$out"
unzip -l "$out"
