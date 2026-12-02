#!/usr/bin/env bash
set -u

PROJECT_DIR="$HOME/Proj/job-agent"
cd "$PROJECT_DIR"

echo "[AUTO-GIT] Watching project files..."

auto_commit() {
    # Prevent simultaneous commits
    exec 9>"$PROJECT_DIR/.git/auto-commit.lock"
    flock -n 9 || return 0

    git add -A

    if git diff --cached --quiet; then
        return 0
    fi

    MESSAGE="Auto-update: $(date '+%Y-%m-%d %H:%M:%S')"

    echo "[AUTO-GIT] $MESSAGE"

    if git commit -m "$MESSAGE"; then
        if git push origin main; then
            echo "[AUTO-GIT] Push successful."
        else
            echo "[AUTO-GIT] Push failed. Commit remains local."
        fi
    fi
}

EXCLUDE='(^|/)(\.git|\.venv|__pycache__|logs)(/|$)|(^|/)data/|(^|/)\.env($|\.)|\.py[co]$'

while true; do
    echo "[AUTO-GIT] Waiting for file changes..."

    inotifywait -m -r -q \
        -e close_write,create,delete,move \
        --exclude "$EXCLUDE" \
        --format '%w%f' \
        "$PROJECT_DIR" |
    while IFS= read -r changed_file; do
        echo "[AUTO-GIT] Changed: $changed_file"

        # Debounce: wait until 90 seconds of inactivity
        while IFS= read -r -t 90 next_file; do
            echo "[AUTO-GIT] Additional change: $next_file"
        done

        auto_commit
    done

    echo "[AUTO-GIT] Watcher restarting..."
    sleep 5
done
