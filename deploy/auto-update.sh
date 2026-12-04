#!/usr/bin/env bash
# Pulls new commits from GitHub and rebuilds the bot if anything changed.
#   auto-update.sh          -> update only when origin has new commits
#   auto-update.sh --force  -> always rebuild with fresh base image + latest yt-dlp
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BRANCH="${BRANCH:-main}"
git_() { git -c safe.directory="$REPO_DIR" -C "$REPO_DIR" "$@"; }
log() { echo "[auto-update] $*"; }

FORCE=0
[[ "${1:-}" == "--force" ]] && FORCE=1

git_ fetch --quiet origin "$BRANCH"
LOCAL="$(git_ rev-parse HEAD)"
REMOTE="$(git_ rev-parse "origin/$BRANCH")"

if [[ "$LOCAL" == "$REMOTE" && "$FORCE" -eq 0 ]]; then
    exit 0
fi

if [[ "$LOCAL" != "$REMOTE" ]]; then
    log "New commits: ${LOCAL:0:7} -> ${REMOTE:0:7}"
    git_ reset --hard --quiet "origin/$BRANCH"
fi

cd "$REPO_DIR"
if [[ "$FORCE" -eq 1 ]]; then
    log "Forced rebuild (fresh base image and latest yt-dlp)"
    docker compose build --pull --no-cache
else
    docker compose build
fi
docker compose up -d
docker image prune -f >/dev/null
log "Bot is running on $(git_ rev-parse --short HEAD)"
