cd ~/Proj/job-agent

echo "===== JOB DETAIL SCRAPER ====="
sed -n '1,280p' app/sources/jobs_lu_details.py

echo "===== DETAIL DOM INSPECTOR ====="
sed -n '1,240p' app/sources/inspect_job_detail.py

echo "===== EXISTING DETAIL DATA ====="
sqlite3 data/job_agent.db \
"SELECT COUNT(*) AS total,
 COUNT(description) AS with_description,
 COUNT(requirements) AS with_requirements
 FROM jobs;"
