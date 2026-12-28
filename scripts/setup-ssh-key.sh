#!/bin/bash
# Setup SSH key for wintweaks remote testing
# Generates a dedicated key pair locally and provides instructions to add it to the Windows host

set -e

if [ -f ".env" ]; then
    source .env
fi

WIN_HOST="${WIN_HOST:-${SSH_TEST_HOST:-}}"

if [ -z "$WIN_HOST" ]; then
    echo "Error: WIN_HOST not found in .env or SSH_TEST_HOST environment variable" >&2
    exit 1
fi

echo "╔════════════════════════════════════════════╗"
echo "║     Windows Tweaks SSH Key Setup            ║"
echo "╚════════════════════════════════════════════╝"
echo ""
echo "Target host: $WIN_HOST"
echo ""

if ! command -v ssh &> /dev/null; then
    echo "✗ SSH client not found. Please install OpenSSH client first." >&2
    exit 1
fi

KEY_DIR="$HOME/.ssh/wintweaks_test"
KEY_FILE="$KEY_DIR/id_ed25519"
PUB_KEY_FILE="$KEY_DIR/id_ed25519.pub"

if [ ! -f "$KEY_FILE" ]; then
    echo "Generating new SSH key pair..."
    mkdir -p "$KEY_DIR"
    ssh-keygen -t ed25519 -f "$KEY_FILE" -N "" -C "wintweaks-test@$WIN_HOST" 2>/dev/null
    echo "✓ Key pair created at $KEY_FILE"
else
    echo "✓ Key pair already exists at $KEY_FILE"
fi

chmod 600 "$KEY_FILE"

echo ""
echo "═══════════════════════════════════════════"
echo "Next steps (on Windows host):"
echo "═══════════════════════════════════════════"
echo "1. Open PowerShell or Command Prompt as Administrator"
echo "2. Navigate to: C:\\Users\\<your-username>\\.ssh\\"
echo "3. Append the contents of $PUB_KEY_FILE to authorized_keys:"
echo ""
echo "   cat \"$PUB_KEY_FILE\" >> authorized_keys"
echo ""
echo "OR paste this line into authorized_keys:"
echo ""
echo "   $(cat "$PUB_KEY_FILE")"
echo ""
echo "═══════════════════════════════════════════"
echo ""
echo "After adding the key, test with:"
echo "  ./scripts/ssh-test.sh invoke ssh:connect"
echo ""
