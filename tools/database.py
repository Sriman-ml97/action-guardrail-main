import sqlite3
import os
import threading

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "dummy.db")

# Use /tmp on AWS Lambda (read-only filesystem workaround)
if "AWS_LAMBDA_FUNCTION_NAME" in os.environ or os.environ.get("APP_ENV") == "production":
    tmp_db_path = "/tmp/dummy.db"
    if not os.path.exists(tmp_db_path):
        try:
            os.makedirs(os.path.dirname(tmp_db_path), exist_ok=True)
            if os.path.exists(DB_PATH):
                import shutil
                shutil.copy2(DB_PATH, tmp_db_path)
        except Exception:
            pass
    DB_PATH = tmp_db_path

_local = threading.local()


def _get_db():
    if not hasattr(_local, "conn") or _local.conn is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        _local.conn = sqlite3.connect(DB_PATH)
        _local.conn.execute(
            "CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, name TEXT)"
        )
        _local.conn.commit()
    return _local.conn


def seed_database(count: int = 1000):
    conn = _get_db()
    cur = conn.execute("SELECT COUNT(*) FROM records")
    existing = cur.fetchone()[0]
    if existing >= count:
        return
    conn.executemany(
        "INSERT INTO records (name) VALUES (?)",
        [(f"record_{i}",) for i in range(existing + 1, count + 1)],
    )
    conn.commit()
    print(f"Seeded database with {count - existing} records (total: {count})")


def database_read(table: str):
    if not table:
        return {"status": "error", "message": "Table name required"}
    conn = _get_db()
    cur = conn.execute(f"SELECT * FROM {table}")
    rows = cur.fetchall()
    return {
        "status": "success",
        "tool": "database.read",
        "data": [dict(zip([d[0] for d in cur.description], r)) for r in rows],
    }


def database_delete(count: int):
    if count <= 0:
        return {"status": "error", "message": "Invalid delete count"}
    conn = _get_db()
    cur = conn.execute("SELECT COUNT(*) FROM records")
    existing = cur.fetchone()[0]
    actual = min(count, existing)
    conn.execute(f"DELETE FROM records WHERE id IN (SELECT id FROM records LIMIT {actual})")
    conn.commit()
    return {
        "status": "success",
        "tool": "database.delete",
        "message": f"Deleted {actual} records",
        "remaining": existing - actual,
    }
