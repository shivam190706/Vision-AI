import sqlite3

DB_PATH = "agent.db"

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            role TEXT,
            content TEXT
        )
    """)
    db.commit()
    db.close()

def get_db():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def save_message(session_id, role, content):
    db = get_db()
    db.execute(
        "INSERT INTO history (session_id, role, content) VALUES (?, ?, ?)",
        (session_id, role, content)
    )
    db.commit()
    db.close()

def load_history(session_id, limit=20):
    db = get_db()
    rows = db.execute(
        "SELECT role, content FROM history WHERE session_id=? ORDER BY id DESC LIMIT ?",
        (session_id, limit)
    ).fetchall()
    db.close()
    return [{"role": r, "content": c} for r, c in reversed(rows)]

def clear_history(session_id):
    db = get_db()
    db.execute("DELETE FROM history WHERE session_id=?", (session_id,))
    db.commit()
    db.close()