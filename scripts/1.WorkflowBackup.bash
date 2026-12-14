cd ~/Proj/job-agent

mkdir -p data/backups
STAMP=$(date +%Y%m%d_%H%M%S)

cp data/job_agent.sqlite "data/backups/job_agent_${STAMP}.sqlite"
cp data/job_applications.xlsx "data/backups/job_applications_${STAMP}.xlsx"
