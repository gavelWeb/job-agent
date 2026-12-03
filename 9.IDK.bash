cd ~/Proj/job-agent

echo "===== MAIN ====="
cat app/main.py

echo "===== DATABASE ====="
cat app/database.py

echo "===== JOBS.LU SOURCE ====="
sed -n '1,260p' app/sources/jobs_lu.py

echo "===== GIT STATUS ====="
git status

echo "===== AUTO COMMIT SERVICE ====="
systemctl --user status job-agent-autocommit.service --no-pager
