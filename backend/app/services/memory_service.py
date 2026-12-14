import sqlite3
import threading

from ..core.config import settings


class MemoryService:
    def __init__(self):
        settings.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(settings.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS messages ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, "
                "role TEXT NOT NULL, content TEXT NOT NULL, "
                "created_at TEXT NOT NULL DEFAULT (datetime('now')))"
            )
            self.conn.execute("CREATE INDEX IF NOT EXISTS idx_session ON messages(session_id, id)")
            self.conn.commit()

    def add(self, session_id: str, role: str, content: str):
        if not settings.store_history:
            return
        with self.lock:
            self.conn.execute("INSERT INTO messages(session_id, role, content) VALUES (?,?,?)",
                              (session_id, role, content))
            self.conn.commit()

    def recent(self, session_id: str, limit: int):
        if not settings.store_history:
            return []
        with self.lock:
            rows = self.conn.execute(
                "SELECT role, content FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?",
                (session_id, limit)).fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    def list(self, session_id=None, q=None, limit=50):
        sql, args = "SELECT id, session_id, role, content, created_at FROM messages", []
        conds = []
        if session_id:
            conds.append("session_id=?")
            args.append(session_id)
        if q:
            conds.append("content LIKE ?")
            args.append(f"%{q}%")
        if conds:
            sql += " WHERE " + " AND ".join(conds)
        sql += " ORDER BY id DESC LIMIT ?"
        args.append(limit)
        with self.lock:
            rows = self.conn.execute(sql, args).fetchall()
        return [dict(r) for r in rows]

    def delete_session(self, session_id: str) -> int:
        with self.lock:
            cur = self.conn.execute("DELETE FROM messages WHERE session_id=?", (session_id,))
            self.conn.commit()
            return cur.rowcount

    def clear(self) -> int:
        with self.lock:
            cur = self.conn.execute("DELETE FROM messages")
            self.conn.commit()
            return cur.rowcount

    def close(self):
        with self.lock:
            if self.conn is not None:
                self.conn.close()
                self.conn = None
