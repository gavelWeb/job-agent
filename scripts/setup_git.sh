#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="$HOME/Proj/job-agent"
REMOTE="git@github.com:gavelWeb/job-agent.git"

cd "$PROJECT_DIR"

echo "=== JOB AGENT GIT SETUP ==="

# Install Git and inotify tools if necessary
if ! command -v git >/dev/null; then
    sudo apt update
    sudo apt install -y git
fi

if ! command -v inotifywait >/dev/null; then
    sudo apt update
    sudo apt install -y inotify-tools
fi

# Check Git identity
if [[ -z "$(git config user.name || true)" ]]; then
    echo "Configure Git identity first:"
    echo 'git config --global user.name "Igor Gavelyuk"'
    exit 1
fi

if [[ -z "$(git config user.email || true)" ]]; then
    echo "Configure Git email first:"
    echo 'git config --global user.email "YOUR_GITHUB_EMAIL"'
    exit 1
fi

# Protect local files
cat > .gitignore <<'EOF'
.venv/
__pycache__/
*.py[cod]
.env
.env.*
!.env.example
*.log
logs/*
data/*.db
data/*.sqlite*
.pytest_cache/
.mypy_cache/
.coverage
EOF

# Initialize Git without destroying existing history
if [[ ! -d .git ]]; then
    git init
fi

git branch -M main

# Configure remote
if git remote get-url origin >/dev/null 2>&1; then
    git remote set-url origin "$REMOTE"
else
    git remote add origin "$REMOTE"
fi

echo "Remote:"
git remote -v

# Check SSH access and repository availability
echo "Checking GitHub SSH access..."
git ls-remote "$REMOTE" HEAD >/dev/null

echo "[OK] GitHub repository accessible."

# Initial commit
git add -A

if ! git diff --cached --quiet; then
    git commit -m "Initial project setup"
else
    echo "No new files to commit."
fi

# Push without force
git push -u origin main

echo "[OK] Initial push completed."

# Create automatic commit watcher
cat > scripts/auto_commit_watch.sh <<'WATCH'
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
WATCH

chmod +x scripts/auto_commit_watch.sh

# Create systemd user service
mkdir -p "$HOME/.config/systemd/user"

cat > "$HOME/.config/systemd/user/job-agent-autocommit.service" <<'SERVICE'
[Unit]
Description=Job Agent Git Auto Commit and Push
After=network.target

[Service]
Type=simple
WorkingDirectory=%h/Proj/job-agent
ExecStart=%h/Proj/job-agent/scripts/auto_commit_watch.sh
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
SERVICE

# Enable service
systemctl --user daemon-reload
systemctl --user enable --now job-agent-autocommit.service

echo
echo "=================================="
echo " JOB AGENT GIT SETUP COMPLETED"
echo "=================================="

git status --short --branch
systemctl --user status job-agent-autocommit.service --no-pager
