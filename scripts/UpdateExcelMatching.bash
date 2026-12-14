cd ~/Proj/job-agent

echo "=== 1. Recalculate matching ==="
python -c "from app.job_matcher import run_matching; run_matching()"

echo "=== 2. Export to Excel ==="
python -m app.excel_sync
