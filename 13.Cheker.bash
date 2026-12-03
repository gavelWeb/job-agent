echo "===== MIGRATION SCRIPT ====="
sed -n '1,260p' 12.migration_database.bash

echo
echo "===== DATABASE SCHEMA ====="
sqlite3 data/job_agent.db ".schema jobs"

echo
echo "===== OLLAMA MODELS ====="
ollama list

echo
echo "===== OLLAMA STATUS ====="
curl -s http://127.0.0.1:11434/api/tags | python -m json.tool
