cd ~/Proj/job-agent

mkdir -p data/backups
STAMP=$(date +%Y%m%d_%H%M%S)

cp data/job_agent.db "data/backups/job_agent_${STAMP}.db"
cp data/job_applications.xlsx "data/backups/job_applications_${STAMP}.xlsx"
