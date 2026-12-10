#!/usr/bin/env bash
# Read-only Job Agent resume diagnostic.
# Writes one report outside the repository. Does not modify source files or DB.
set -Eeuo pipefail

ROOT="${1:-/home/n3/Proj/job-agent}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
REPORT="${2:-/tmp/job-agent-resume-${STAMP}.txt}"

if [[ ! -d "$ROOT/.git" ]]; then
  echo "ERROR: Git repository not found at: $ROOT" >&2
  echo "Usage: $0 [/path/to/job-agent] [/path/to/report.txt]" >&2
  exit 1
fi

cd "$ROOT"
exec > >(tee "$REPORT") 2>&1

section() { printf '\n\n===== %s =====\n' "$1"; }

section "IDENTITY"
printf 'Repository: %s\n' "$ROOT"
printf 'Report: %s\n' "$REPORT"
printf 'Generated UTC: %s\n' "$STAMP"
printf 'Host: %s\n' "$(hostname)"
printf 'Python: '; python3 --version 2>&1 || true
printf 'Git: '; git --version

section "GIT STATUS"
git status --short --branch
printf '\nTracked change summary:\n'
git diff --stat
printf '\nStaged change summary:\n'
git diff --cached --stat
printf '\nUntracked files (names only):\n'
git ls-files --others --exclude-standard

section "RECENT COMMITS"
git log -8 --date=short --pretty=format:'%h %ad %d %s' || true
printf '\n'

section "DIFF VALIDATION"
git diff --check || true
printf '\nChanged tracked paths:\n'
git diff --name-status
printf '\nStaged paths:\n'
git diff --cached --name-status

section "PROJECT FILE INVENTORY"
find app scripts config -maxdepth 4 -type f \
  ! -path '*/__pycache__/*' ! -path '*/.pytest_cache/*' \
  -printf '%p\n' 2>/dev/null | sort || true

section "BENCHMARK SCRIPT: ARGUMENTS AND TOKEN SETTINGS"
if [[ -f scripts/test_model_extraction.py ]]; then
  grep -nE 'def run_test|add_argument|--max-tokens|max_tokens|run_test\(' \
    scripts/test_model_extraction.py || true
  printf '\nCompile check:\n'
  python3 -m py_compile scripts/test_model_extraction.py && echo "PASS" || echo "FAIL"
  printf '\nCLI help check:\n'
  if [[ -x .venv/bin/python ]]; then
    .venv/bin/python scripts/test_model_extraction.py --help 2>&1 | sed -n '1,100p'
  else
    python3 scripts/test_model_extraction.py --help 2>&1 | sed -n '1,100p' || true
  fi
else
  echo "scripts/test_model_extraction.py NOT FOUND"
fi

section "PARSER CONFIGURATION"
if [[ -f app/ai/job_parser.py ]]; then
  grep -nE '^(MODEL_NAME|PARSER_VERSION|MAX_DESCRIPTION_LENGTH|MAX_FACTS|MAX_EVIDENCE_WORDS)|^def (validate_fact|validate_facts|save_facts|process_job|select_jobs|record_run)' \
    app/ai/job_parser.py || true
else
  echo "app/ai/job_parser.py NOT FOUND"
fi
if [[ -f app/ai/llama_client.py ]]; then
  grep -nE '^(MODEL|BASE_URL|API_URL|TIMEOUT)|def chat_json' app/ai/llama_client.py || true
fi

section "DATABASE SUMMARY (READ ONLY)"
DB="data/job_agent.db"
if [[ -f "$DB" ]]; then
  DB_PATH="$DB" python3 - <<'PY'
import os, sqlite3
p = os.environ["DB_PATH"]
con = sqlite3.connect(f"file:{os.path.abspath(p)}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
print("Database:", p)
for table in ("jobs", "job_facts", "parser_runs"):
    try:
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {n} rows")
    except sqlite3.Error as e:
        print(f"{table}: unavailable ({e})")
try:
    cols = [r["name"] for r in con.execute("PRAGMA table_info(parser_runs)")]
    print("parser_runs columns:", ", ".join(cols))
    rows = con.execute("""
        SELECT model, status, COUNT(*) AS runs,
               SUM(COALESCE(facts_count,0)) AS facts,
               MAX(created_at) AS latest
        FROM parser_runs
        GROUP BY model, status
        ORDER BY latest DESC
        LIMIT 20
    """).fetchall()
    print("Recent parser-run groups:")
    for r in rows:
        print(dict(r))
except sqlite3.Error as e:
    print("Parser run details unavailable:", e)
con.close()
PY
else
  echo "Database not found: $DB"
fi

section "MODEL TEST REPORTS"
if [[ -d data/model_tests ]]; then
  find data/model_tests -type f -name '*.json' -printf '%TY-%Tm-%Td %TH:%TM %p\n' | sort
else
  echo "data/model_tests directory not found"
fi

section "RELEVANT TODO MARKERS"
grep -RInE 'TODO|FIXME|XXX|NotImplementedError' app scripts \
  --exclude-dir=__pycache__ 2>/dev/null | head -150 || true

section "SAFETY NOTES"
cat <<'EOF'
- This diagnostic does not run scrapers, LLM inference, migrations, or database writes.
- It does not print environment variables, credentials, or full source diffs.
- The report includes local paths and project metadata; review it before sharing.
- No git reset, checkout, clean, commit, or push was executed.
EOF

section "END"
echo "Report saved to: $REPORT"
