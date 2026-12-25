"""
Applies a SQL migration file after creating a pg_dump backup in /tmp.
Usage (from backend/):
    ./.venv/bin/python ../database/apply_migration.py ../database/migrations/001_blockchain_record_identity.sql
"""
import os
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from sqlalchemy import text
from app.config import settings
from app.database import engine


def main():
    if len(sys.argv) < 2:
        print("Usage: apply_migration.py <path-to-sql-file>")
        sys.exit(1)

    sql_path = os.path.abspath(sys.argv[1])
    with open(sql_path, "r", encoding="utf-8") as f:
        sql_content = f.read()

    # 1. Create pg_dump backup in private directory without printing credentials
    pg_url = settings.database_url.replace("postgresql+psycopg2://", "postgresql://")
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_dir = os.path.expanduser("~/.gridwatch_backups")
    os.makedirs(backup_dir, mode=0o700, exist_ok=True)
    os.chmod(backup_dir, 0o700)
    backup_path = os.path.join(backup_dir, f"gridwatch_backup_{ts}.sql")
    subprocess.run(["pg_dump", pg_url, "-f", backup_path], check=True)
    os.chmod(backup_path, 0o600)
    print(f"Backup created: {backup_path} ({os.path.getsize(backup_path)} bytes)")

    # 2. Apply idempotent migration inside transaction
    with engine.connect() as conn:
        for stmt in sql_content.split(";"):
            stmt = stmt.strip()
            if not stmt or stmt.upper() in ("BEGIN", "COMMIT"):
                continue
            conn.execute(text(stmt))
        conn.commit()
    print(f"Applied migration: {os.path.basename(sql_path)}")


if __name__ == "__main__":
    main()
