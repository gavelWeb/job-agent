cd ~/Proj/job-agent

mkdir -p logs
LOG="logs/full_analysis_$(date +%Y%m%d_%H%M%S).log"

echo "Starting full AI analysis. Log: $LOG"

python -m app.ai.job_parser --force --limit 500 2>&1 | tee "$LOG"
PARSER_STATUS=${PIPESTATUS[0]}

echo
echo "=== PARSING EXIT STATUS: $PARSER_STATUS ==="

echo
echo "=== PROFILE MATCHING ==="
python -c "from app.job_matcher import run_matching; run_matching()" 2>&1 | tee -a "$LOG"

echo
echo "=== EXCEL EXPORT ==="
python -m app.excel_sync 2>&1 | tee -a "$LOG"

echo
echo "=== WORKFLOW FINISHED ==="
echo "Parser exit status: $PARSER_STATUS"
echo "Full log: $LOG"
