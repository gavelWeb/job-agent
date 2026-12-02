from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"

DATABASE = DATA_DIR / "jobs.db"

SEARCH_INTERVAL_MINUTES = 60

JOB_SOURCES = [
    "https://example.com",
]
