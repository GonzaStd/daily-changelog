#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://raw.githubusercontent.com/GonzaStd/daily-changelog/refs/heads/main"

if ! command -v git >/dev/null 2>&1; then
    echo "Error: Git is not installed."
    exit 1
fi

if ! ROOT_DIR="$(git rev-parse --show-toplevel 2>/dev/null)"; then
    echo "Error: Run this script from inside a Git repository."
    exit 1
fi

cd "$ROOT_DIR"

INSTALL_DIR=".daily-changelog"
mkdir -p "$INSTALL_DIR"

echo "Downloading Daily Changelog..."

curl -fsSL "$REPO_URL/daily_tags.py" -o "$INSTALL_DIR/daily_tags.py"
curl -fsSL "$REPO_URL/cliff.toml" -o "$INSTALL_DIR/cliff.toml"

touch .gitignore

if ! grep -qxF "$INSTALL_DIR/" .gitignore; then
    printf '\n%s/\n' "$INSTALL_DIR" >> .gitignore
fi

echo "Installation completed."
echo "Files installed in: $ROOT_DIR/$INSTALL_DIR"
