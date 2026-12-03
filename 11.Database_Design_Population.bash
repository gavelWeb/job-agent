source .venv/bin/activate

python - <<'PY'
import sqlite3

conn = sqlite3.connect("data/job_agent.db")
conn.row_factory = sqlite3.Row

jobs = conn.execute("""
    SELECT external_id, title, company, description
    FROM jobs
    WHERE source = 'jobs.lu'
      AND (
          title LIKE '%DevOps%'
          OR title LIKE '%System Engineer%'
          OR title LIKE '%Security%'
      )
    ORDER BY title
    LIMIT 5
""").fetchall()

for job in jobs:
    print("\\n" + "=" * 90)
    print(f"ID: {job['external_id']}")
    print(f"TITLE: {job['title']}")
    print(f"COMPANY: {job['company']}")
    print("-" * 90)
    print((job['description'] or '')[:6000])

conn.close()
PY
