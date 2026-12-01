import sqlite3

class FakeMetrics:
    """Local ledger for simulated charges. Never stores prompt text or audio."""
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS calls (
            user_id TEXT, session TEXT, day TEXT, port TEXT, method TEXT,
            latency_ms REAL, input_tokens INTEGER, output_tokens INTEGER,
            audio_seconds REAL, cost REAL, status TEXT)""")

        columns = {row[1] for row in self.db.execute("PRAGMA table_info(calls)")}
        for name, declaration in (("model", "TEXT"), ("cached_tokens", "INTEGER DEFAULT 0")):
            if name not in columns:
                self.db.execute(f"ALTER TABLE calls ADD COLUMN {name} {declaration}")
        self.db.execute("""CREATE TABLE IF NOT EXISTS reservations (
            ticket TEXT PRIMARY KEY, user_id TEXT, day TEXT, amount REAL)""")

    def _record(self, call):
        values = {"model": None, "cached_tokens": 0, **call, **call["usage"]}
        self.db.execute("""INSERT INTO calls (user_id,session,day,port,method,latency_ms,
            input_tokens,output_tokens,audio_seconds,cost,status,model,cached_tokens)
            VALUES (:user_id,:session,:day,:port,:method,:latency_ms,:input_tokens,
            :output_tokens,:audio_seconds,:cost,:status,:model,:cached_tokens)""", values)

    async def record(self, call):
        with self.db:
            self._record(call)

    async def reserve(self, ticket, user_id, day, amount, cap):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            args = (user_id, day)
            spent, = self.db.execute("SELECT coalesce(sum(cost),0) FROM calls WHERE user_id=? AND day=?", args).fetchone()
            held, = self.db.execute("SELECT coalesce(sum(amount),0) FROM reservations WHERE user_id=? AND day=?", args).fetchone()
            if spent + held + amount > cap or spent >= cap:
                return False
            self.db.execute("INSERT INTO reservations VALUES (?,?,?,?)", (ticket,user_id,day,amount))
        return True

    async def settle(self, ticket, call):
        with self.db:
            self._record(call)
            self.db.execute("DELETE FROM reservations WHERE ticket=?", (ticket,))

    async def totals(self, user_id, session, day):
        row = self.db.execute("""SELECT coalesce(sum(CASE WHEN session=? THEN cost END),0),
            coalesce(sum(CASE WHEN day=? THEN cost END),0) FROM calls WHERE user_id=?""",
            (session, day, user_id)).fetchone()
        return list(row)
