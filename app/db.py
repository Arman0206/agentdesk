"""SQLite persistence (stdlib only). Parameterised SQL everywhere; the file is created lazily on first use."""
from __future__ import annotations
import json, sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL DEFAULT '',
  role TEXT NOT NULL CHECK (role IN ('agent','admin')), tenant TEXT NOT NULL,
  password_hash TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tickets (
  id TEXT PRIMARY KEY, tenant TEXT NOT NULL, created_by TEXT NOT NULL, customer_id TEXT, ticket TEXT NOT NULL,
  run_id TEXT NOT NULL, outcome TEXT NOT NULL, intent TEXT, status TEXT NOT NULL,
  draft_reply TEXT NOT NULL DEFAULT '', final_reply TEXT NOT NULL DEFAULT '',
  reasons TEXT NOT NULL DEFAULT '[]', citations TEXT NOT NULL DEFAULT '[]', metrics TEXT NOT NULL DEFAULT '{}', spans TEXT NOT NULL DEFAULT '[]',
  reviewed_by TEXT, reviewed_at TEXT, review_action TEXT, review_note TEXT, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_tickets_tenant_status ON tickets (tenant, status, created_at);
"""
JSON_COLS = ("reasons", "citations", "metrics", "spans")
now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: str, on_init=None):
        self.path, self._on_init, self._ready = path, on_init, False

    @contextmanager
    def conn(self):
        if not self._ready:
            self._ready = True
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
            with self._raw() as c:
                c.execute("PRAGMA journal_mode=WAL"); c.executescript(SCHEMA)
            if self._on_init:
                self._on_init(self)
        with self._raw() as c:
            yield c

    @contextmanager
    def _raw(self):
        c = sqlite3.connect(self.path, timeout=10)
        c.row_factory = sqlite3.Row
        try:
            yield c; c.commit()
        except Exception:
            c.rollback(); raise
        finally:
            c.close()

    # ---- users ----
    def create_user(self, email, password_hash, role="agent", tenant="default", name=""):
        with self.conn() as c:
            cur = c.execute("INSERT INTO users (email,name,role,tenant,password_hash,created_at) VALUES (?,?,?,?,?,?)",
                            (email.lower().strip(), name, role, tenant, password_hash, now()))
            return cur.lastrowid

    def user_by_email(self, email):
        with self.conn() as c:
            return c.execute("SELECT * FROM users WHERE email=?", (email.lower().strip(),)).fetchone()

    def user_by_id(self, uid):
        with self.conn() as c:
            return c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()

    def list_users(self, tenant):
        with self.conn() as c:
            return c.execute("SELECT id,email,name,role,tenant,created_at FROM users WHERE tenant=? ORDER BY id", (tenant,)).fetchall()

    def count_users(self):
        with self._raw() as c:      # bypasses on_init: used by the bootstrap itself
            return c.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    # ---- tickets ----
    def insert_ticket(self, t: dict):
        cols = list(t) + ["created_at"]
        vals = [json.dumps(t[k]) if k in JSON_COLS else t[k] for k in t] + [now()]
        with self.conn() as c:
            c.execute(f"INSERT INTO tickets ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", vals)

    @staticmethod
    def _ticket(row, full=True):
        d = dict(row)
        for k in JSON_COLS:
            d[k] = json.loads(d[k])
        if not full:
            d.pop("spans", None)
        return d

    def get_ticket(self, tid, tenant):
        with self.conn() as c:
            r = c.execute("SELECT * FROM tickets WHERE id=? AND tenant=?", (tid, tenant)).fetchone()
        return self._ticket(r) if r else None

    def list_tickets(self, tenant, status=None, limit=50):
        q, args = "SELECT * FROM tickets WHERE tenant=?", [tenant]
        if status:
            q += " AND status=?"; args.append(status)
        with self.conn() as c:
            rows = c.execute(q + " ORDER BY created_at DESC, rowid DESC LIMIT ?", args + [limit]).fetchall()
        return [self._ticket(r, full=False) for r in rows]

    def review_ticket(self, tid, tenant, allowed_from, new_status, final_reply, reviewer, action, note):
        """One atomic UPDATE guarded by the current status, so two reviewers can never both win (returns False if they lose)."""
        marks = ",".join("?" * len(allowed_from))
        with self.conn() as c:
            cur = c.execute(f"UPDATE tickets SET status=?, final_reply=?, reviewed_by=?, reviewed_at=?, review_action=?, review_note=? "
                            f"WHERE id=? AND tenant=? AND status IN ({marks})",
                            [new_status, final_reply, reviewer, now(), action, note, tid, tenant, *allowed_from])
            return cur.rowcount == 1

    def recent_for_metrics(self, tenant, limit=500):
        with self.conn() as c:
            return c.execute("SELECT outcome,status,metrics FROM tickets WHERE tenant=? ORDER BY created_at DESC, rowid DESC LIMIT ?", (tenant, limit)).fetchall()
