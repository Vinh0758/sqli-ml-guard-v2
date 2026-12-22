"""PostgreSQL telemetry shared by the ASGI middleware and proxy."""
from contextlib import contextmanager
from uuid import uuid4

import psycopg2
from psycopg2.extras import Json, RealDictCursor


class Events:
    def __init__(self, settings, source):
        if settings.db_backend != "postgres":
            raise ValueError("Event reporting requires PostgreSQL")
        self.settings = settings
        self.source = source

    @contextmanager
    def cursor(self):
        s = self.settings
        conn = psycopg2.connect(host=s.pg_host, port=s.pg_port, dbname=s.pg_db,
                                user=s.pg_user, password=s.pg_password, connect_timeout=2,
                                options="-c statement_timeout=2000")
        try:
            with conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
                yield cursor
        finally:
            conn.close()

    def record(self, method, event):
        info = {"source": self.source, "mode": event["mode"], "reason": event.get("reason")}
        with self.cursor() as c:
            c.execute("""INSERT INTO guard_events
                (event_code, method, location, score, attack_type, stage, action, reasons,
                 latency_ms, model_version)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                ("EV-" + uuid4().hex, method, event.get("location"), event.get("score"),
                 event.get("attack_type"), {"lr": 1, "cnn": 2}.get(event.get("stage")),
                 event["action"], Json(info), event["latency_ms"], "kaggle-cascade-v1"))

    def snapshot(self):
        with self.cursor() as c:
            c.execute("""SELECT action, count(*) AS n FROM guard_events
                         WHERE ts >= now() - interval '24 hours' GROUP BY action""")
            counts = {row["action"]: row["n"] for row in c.fetchall()}
            c.execute("""SELECT id, ts, method, location, score, action, latency_ms, stage,
                         reasons->>'source' AS source, reasons->>'mode' AS mode,
                         reasons->>'reason' AS reason FROM guard_events
                         WHERE ts >= now() - interval '24 hours' AND action <> 'pass'
                         ORDER BY ts DESC, id DESC LIMIT 30""")
            return {"counts": counts, "recent": c.fetchall()}
