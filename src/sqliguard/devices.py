"""Local, single-use pairing and revocable read access."""
from contextlib import closing, contextmanager
from hashlib import sha256
import secrets
import sqlite3
import time


def digest(value):
    return sha256(value.encode()).hexdigest()


class Devices:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connection() as db:
            db.execute("CREATE TABLE IF NOT EXISTS pairing(code TEXT, expires INTEGER)")
            db.execute("""CREATE TABLE IF NOT EXISTS devices(
                id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT UNIQUE, created INTEGER)""")

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            yield db

    def issue(self):
        code = secrets.token_urlsafe(12)
        with self.connection() as db:
            db.execute("DELETE FROM pairing")
            db.execute("INSERT INTO pairing VALUES (?,?)", (digest(code), int(time.time()) + 300))
        return code

    def pair(self, code):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            now = int(time.time())
            if not db.execute("DELETE FROM pairing WHERE code=? AND expires>?",
                              (digest(code), now)).rowcount:
                return None
            token = secrets.token_urlsafe(32)
            row = db.execute("INSERT INTO devices(token,created) VALUES (?,?)", (digest(token), now))
            return {"id": row.lastrowid, "token": token}

    def valid(self, token):
        with self.connection() as db:
            return bool(db.execute("SELECT 1 FROM devices WHERE token=?", (digest(token),)).fetchone())

    def listing(self):
        with self.connection() as db:
            return [{"id": i, "created": t} for i, t in db.execute("SELECT id,created FROM devices")]

    def revoke(self, device):
        with self.connection() as db:
            db.execute("DELETE FROM devices WHERE id=?", (device,))
