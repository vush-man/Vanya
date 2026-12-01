import sqlite3

class FakeMetrics:
    """Local ledger for simulated charges. Never stores prompt text or audio."""
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS calls (
            user_id TEXT, session TEXT, day TEXT, port TEXT, method TEXT,
            latency_ms REAL, input_tokens INTEGER, output_tokens INTEGER,
            audio_seconds REAL, cost REAL, status TEXT)""")

    async def record(self, call):
        values = {**call, **call["usage"]}
        with self.db:
            self.db.execute("""INSERT INTO calls VALUES (:user_id,:session,:day,:port,:method,
                :latency_ms,:input_tokens,:output_tokens,:audio_seconds,:cost,:status)""", values)

    async def totals(self, user_id, session, day):
        row = self.db.execute("""SELECT coalesce(sum(CASE WHEN session=? THEN cost END),0),
            coalesce(sum(CASE WHEN day=? THEN cost END),0) FROM calls WHERE user_id=?""",
            (session, day, user_id)).fetchone()
        return list(row)
