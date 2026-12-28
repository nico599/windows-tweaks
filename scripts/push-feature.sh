#!/usr/bin/env bash
# windows-tweaks push-feature
# Push feature work to GitHub, open PR, and review for cruft/secrets before push.
#
# Usage: ./scripts/push-feature.sh [branch-name] [pr-title] [pr-body]
#
# If branch/pr args omitted, uses current branch and derives title from commit message.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log() { echo -e "${GREEN}[push-feature]${NC} $*"; }
warn() { echo -e "${YELLOW}[push-feature] WARN: $*"; }
error() { echo -e "${RED}[push-feature] ERROR: $*"; exit 1; }

# --- Step 1: Review changes locally ---
log "Step 1: Reviewing local changes..."

if [ -z "$(git diff --quiet HEAD -- ; echo)" ]; then
    warn "No changes to commit. Nothing to push."
    exit 0
fi

echo ""
echo "=== Git Diff Summary ==="
git diff --stat HEAD

# Check for secrets in staged/unstaged changes
echo ""
log "Checking for potential secrets..."
SECRET_PATTERNS=(
    'AKIA[0-9A-Z]{16}'
    '[a-zA-Z0-9_-]{20,}@[a-zA-Z0-9.-]+'
    'sk-[a-zA-Z0-9]+'
    'ghp_[a-zA-Z0-9]+'
    'pk_live_[a-zA-Z0-9]+'
    'password[=:][^[:space:]]+'
    'secret[=:][^[:space:]]+'
    'api[_-]?key[=:][^[:space:]]+'
)

FOUND_SECRETS=0
for pattern in "${SECRET_PATTERNS[@]}"; do
    matches=$(git diff HEAD -- "*.py" "*.sh" "*.yaml" "*.yml" "*.json" "*.md" 2>/dev/null | grep -iE "$pattern" || true)
    if [ -n "$matches" ]; then
        warn "Possible secret match for pattern: $pattern"
        echo "$matches"
        FOUND_SECRETS=1
    fi
done

if [ "$FOUND_SECRETS" -eq 1 ]; then
    error "Review failed: potential secrets found. Remove them before pushing."
fi

# Check for cruft
echo ""
log "Checking for unnecessary cruft..."
CRUFT_PATTERNS=(
    'print\([^)]*\)'
    'debugger'
    'console\.log'
    'TODO\s*[:#]'
    'FIXME\s*[:#]'
)

FOUND_CRUFT=0
for pattern in "${CRUFT_PATTERNS[@]}"; do
    matches=$(git diff HEAD -- "*.py" "*.sh" | grep -iE "$pattern" || true)
    if [ -n "$matches" ]; then
        warn "Possible cruft match for pattern: $pattern"
        echo "$matches"
        FOUND_CRUFT=1
    fi
done

if [ "$FOUND_CRUFT" -eq 1 ]; then
    warn "Review warning: potential cruft found. Consider removing before push."
fi

# Check for untracked files that shouldn't be committed
echo ""
log "Checking for untracked files..."
UNWANTED=$(git ls-files --others --exclude-standard | grep -vE '(__pycache__|\.pyc|\.bak|\.tmp|\.swp|\.swo)' || true)
if [ -n "$UNWANTED" ]; then
    warn "Untracked files not staged:"
    echo "$UNWANTED"
fi

# --- Step 2: Clean up pycache ---
log "Cleaning up temporary artifacts..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true
find . -type f -name "*.pyo" -delete 2>/dev/null || true

# --- Step 3: Commit changes ---
log "Step 3: Committing changes..."

COMMIT_MSG="${1:-$(git log -1 --pretty=%s 2>/dev/null || echo 'Feature update')}"
if [ "$COMMIT_MSG" = "$(git log -1 --pretty=%s 2>/dev/null)" ]; then
    # Use full commit message if available
    COMMIT_MSG=$(git log -1 --pretty=%B 2>/dev/null | head -5)
fi

git add -A
git commit -m "$COMMIT_MSG" 2>/dev/null || {
    warn "No changes to commit after cleanup."
    exit 0
}

# --- Step 4: Push to dev branch ---
log "Step 4: Pushing to origin/dev..."
BRANCH_NAME=$(git rev-parse --abbrev-ref HEAD)
git push origin "$BRANCH_NAME" 2>/dev/null || error "Push to origin/$BRANCH_NAME failed."

# --- Step 5: Open PR from dev to main ---
log "Step 5: Opening PR from $BRANCH_NAME -> main..."

PR_TITLE="${2:-$(git log -1 --pretty=%s)}"
PR_BODY="${3:-This PR adds new features to the Windows Tweaks tool.}"

# Ask user if they want to open a PR (session may not be complete)
read -rp "Open a PR from $BRANCH_NAME -> main? (y/N): " OPEN_PR
OPEN_PR=$(echo "$OPEN_PR" | tr '[:upper:]' '[:lower:]')

if [ "$OPEN_PR" != "y" ] && [ "$OPEN_PR" != "yes" ]; then
    log "Skipping PR creation. You can create it manually via GitHub."
else
    # Create PR using gh CLI
    PR_URL=$(gh pr create \
        --title "$PR_TITLE" \
        --body "$PR_BODY" \
        --base main \
        --head "$BRANCH_NAME" \
        2>&1 || true)

    if [ -n "$PR_URL" ]; then
        echo ""
        echo "=== PR Created ==="
        echo "$PR_URL"
    else
        warn "Could not auto-create PR. Please create it manually via GitHub."
    fi
fi

log "Done! Feature pushed and PR opened (if applicable)."
