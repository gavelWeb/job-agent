cd /home/n3/Proj/job-agent

mkdir -p scripts

cat > scripts/start.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="/home/n3/Proj/job-agent"

cd "$PROJECT_DIR"

echo "=================================="
echo " JOB AGENT"
echo " Linux Job Search Automation"
echo "=================================="

# Activate Python environment
if [[ ! -d ".venv" ]]; then
    echo "ERROR: Python virtual environment not found"
    exit 1
fi

source .venv/bin/activate

# Start automatic Git synchronization
systemctl --user start job-agent-autocommit.service

echo ""
echo "[OK] Python environment activated"
echo "[OK] Git auto-update service started"

echo ""
echo "Starting Job Agent..."

exec python app/main.py
EOF

chmod +x scripts/start.sh
