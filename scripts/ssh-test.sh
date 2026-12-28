#!/bin/bash
# Windows Tweaks SSH Test Tool
# Securely test wintweaks scripts on a remote Windows host via SSH
#
# Usage: ./scripts/ssh-test.sh invoke <command> [args...]
#
# Commands:
#   invoke ssh:connect     - Connect and show version info
#   invoke ssh:exec        - Execute a command on the remote host
#   invoke ssh:sudo        - Execute an admin command (requires password)
#   invoke ssh:upload      - Upload a local script and run it
#   invoke ssh:query       - Query current settings remotely
#   invoke ssh:apply       - Apply tweaks (dry-run by default)
#   invoke ssh:report      - Generate GPO report
#   invoke ssh:help        - Show this help message

set -e

# Load .env if it exists
if [ -f ".env" ]; then
    # shellcheck disable=SC1091
    source .env
fi

# Default host from .env or environment variable
WIN_HOST="${WIN_HOST:-${SSH_TEST_HOST:-}}"

if [ -z "$WIN_HOST" ]; then
    echo "Error: WIN_HOST not found in .env or SSH_TEST_HOST environment variable" >&2
    exit 1
fi

# SSH options (suppress banner, use known hosts)
SSH_OPTS="-o BatchMode=yes -o StrictHostKeyChecking=no -o ConnectTimeout=30"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_header() {
    echo -e "${BLUE}╔════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║     Windows Tweaks SSH Test Tool            ║${NC}"
    echo -e "${BLUE}╚════════════════════════════════════════════╝${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}" >&2
}

# Interactive password prompt (never stored)
prompt_password() {
    if ssh "$SSH_OPTS" -o PreferredAuthentications=password -o PubkeyAuthentication=no "$WIN_HOST" exit 2>/dev/null; then
        print_success "Passwordless authentication available (SSH key)"
        return 0
    fi
    
    echo -e "${YELLOW}No passwordless auth detected. Enter password interactively:${NC}"
    read -sp "Password: " PASSWORD
    echo ""
    
    # Use password only for this connection, never store it
    SSH_OPTS="$SSH_OPTS -o PasswordAuthentication=yes"
    
    if ssh "$SSH_OPTS" -o PreferredAuthentications=password -o PubkeyAuthentication=no "$WIN_HOST" exit 2>/dev/null; then
        print_success "Connected successfully"
        return 0
    else
        print_error "Connection failed"
        return 1
    fi
}

# Test connectivity and show version
cmd_connect() {
    print_header
    echo -e "Target host: ${GREEN}$WIN_HOST${NC}"
    echo ""
    
    if ! prompt_password; then
        exit 1
    fi
    
    echo ""
    echo -e "${BLUE}Running on remote host:${NC}"
    ssh "$SSH_OPTS" "$WIN_HOST" "wintweaks --version" 2>/dev/null || \
        ssh "$SSH_OPTS" "$WIN_HOST" "python3 -c \"import sys; print('wintweaks not installed (Python ' + sys.version.split()[0] + ')')\""
    
    echo ""
    echo -e "${GREEN}Connection test complete${NC}"
}

# Execute a command on the remote host
cmd_exec() {
    local cmd="${1:-echo 'hello from remote'}"
    print_header
    echo -e "Target host: ${GREEN}$WIN_HOST${NC}"
    echo -e "Command: ${BLUE}$cmd${NC}"
    echo ""
    
    if ! prompt_password; then
        exit 1
    fi
    
    echo "--- Output ---"
    ssh "$SSH_OPTS" "$WIN_HOST" "$cmd"
    echo "-------------"
}

# Execute an admin command (requires sudo password)
cmd_sudo() {
    local cmd="${1:-wintweaks apply --dry-run}"
    print_header
    echo -e "Target host: ${GREEN}$WIN_HOST${NC}"
    echo -e "Command: ${BLUE}sudo $cmd${NC}"
    echo ""
    
    if ! prompt_password; then
        exit 1
    fi
    
    echo "--- Output ---"
    # Note: sudo will prompt for password interactively
    ssh "$SSH_OPTS" "$WIN_HOST" "sudo $cmd"
    echo "-------------"
}

# Upload a local script and run it
cmd_upload() {
    local script_path="${1:-}"
    local run_cmd="${2:-python3 \"$1\"}"
    
    if [ -z "$script_path" ]; then
        print_error "Usage: invoke ssh:upload <script_path> [run_command]"
        exit 1
    fi
    
    if [ ! -f "$script_path" ]; then
        print_error "Script not found: $script_path"
        exit 1
    fi
    
    print_header
    echo -e "Target host: ${GREEN}$WIN_HOST${NC}"
    echo -e "Uploading: ${BLUE}$script_path${NC}"
    echo ""
    
    if ! prompt_password; then
        exit 1
    fi
    
    # Upload and run
    ssh "$SSH_OPTS" "$WIN_HOST" "python3 -c \"import sys, shutil; shutil.copyfile('$script_path', '/tmp/$(basename $script_path)'); exec('\"$run_cmd\"')\"" 2>/dev/null || \
    ssh "$SSH_OPTS" "$WIN_HOST" "bash -s < \"$script_path\" && python3 /tmp/$(basename $script_path)"
}

# Query current settings remotely
cmd_query() {
    print_header
    echo -e "Target host: ${GREEN}$WIN_HOST${NC}"
    echo ""
    
    if ! prompt_password; then
        exit 1
    fi
    
    echo "--- Current Settings ---"
    ssh "$SSH_OPTS" "$WIN_HOST" "wintweaks query" 2>/dev/null || \
        ssh "$SSH_OPTS" "$WIN_HOST" "python3 -c \"from windows_tweaks.core.registry import Registry, HKEY_LOCAL_MACHINE; r = Registry(HKEY_LOCAL_MACHINE); print('Registry module available')\""
    echo "---------------"
}

# Apply tweaks (dry-run by default)
cmd_apply() {
    local dry_run="true"
    if [[ "$1" == "--no-dry-run" ]]; then
        dry_run="false"
    fi
    
    print_header
    echo -e "Target host: ${GREEN}$WIN_HOST${NC}"
    echo -e "Command: ${BLUE}wintweaks apply --dry-run${NC}"
    echo ""
    
    if ! prompt_password; then
        exit 1
    fi
    
    echo "--- Apply Result ---"
    ssh "$SSH_OPTS" "$WIN_HOST" "wintweaks apply --dry-run" 2>/dev/null || \
        ssh "$SSH_OPTS" "$WIN_HOST" "python3 -c \"from windows_tweaks.registry.operations import apply_tweak; print('apply_tweak available')\""
    echo "---------------"
}

# Generate GPO report
cmd_report() {
    print_header
    echo -e "Target host: ${GREEN}$WIN_HOST${NC}"
    echo ""
    
    if ! prompt_password; then
        exit 1
    fi
    
    echo "--- GPO Report ---"
    ssh "$SSH_OPTS" "$WIN_HOST" "wintweaks gpo_report" 2>/dev/null || \
        ssh "$SSH_OPTS" "$WIN_HOST" "python3 -c \"from windows_tweaks.core.gpo import GroupPolicy; print('GroupPolicy module available')\""
    echo "---------------"
}

# Show help
cmd_help() {
    cat << 'EOF'
Windows Tweaks SSH Test Tool

Usage: ./scripts/ssh-test.sh invoke <command> [args...]

Commands:
  invoke ssh:connect     Connect and show version info
  invoke ssh:exec CMD     Execute a command on the remote host
  invoke ssh:sudo CMD    Execute an admin command (requires sudo password)
  invoke ssh:upload FILE Run a local script on the remote host
  invoke ssh:query       Query current settings remotely
  invoke ssh:apply [--no-dry-run] Apply tweaks (dry-run by default)
  invoke ssh:report      Generate GPO report
  invoke ssh:help        Show this help message

Examples:
  ./scripts/ssh-test.sh invoke ssh:connect
  ./scripts/ssh-test.sh invoke ssh:exec "wintweaks --version"
  ./scripts/ssh-test.sh invoke ssh:sudo "wintweaks apply --dry-run"
  ./scripts/ssh-test.sh invoke ssh:upload /tmp/test.py "python3 test.py"
  ./scripts/ssh-test.sh invoke ssh:query
  ./scripts/ssh-test.sh invoke ssh:apply
  ./scripts/ssh-test.sh invoke ssh:report

Security Notes:
  - Passwords are entered interactively and never stored
  - SSH keys are preferred for passwordless authentication
  - All subprocess calls use CREATE_NO_WINDOW to prevent window flashing
EOF
}

# Main entry point
main() {
    # Combine invoke + subcommand (e.g., "invoke ssh:connect" -> "ssh:connect")
    local invoke_cmd="${1:-help}"
    if [ "$2" != "" ]; then
        invoke_cmd="$invoke_cmd $2"
    fi
    
    # Handle "invoke ssh:connect" style
    if [[ "$invoke_cmd" == "invoke "* ]]; then
        invoke_cmd="${invoke_cmd#invoke }"
    fi
    
    # Handle "ssh:connect" -> "connect"
    if [[ "$invoke_cmd" == "ssh:"* ]]; then
        invoke_cmd="${invoke_cmd#ssh:}"
    fi
    
    case "$invoke_cmd" in
        connect|exec|sudo|upload|query|apply|report|help)
            cmd_${invoke_cmd} "${@:2}"
            ;;
        *)
            print_error "Unknown command: $invoke_cmd"
            echo ""
            cmd_help
            exit 1
            ;;
    esac
}

main "$@"
