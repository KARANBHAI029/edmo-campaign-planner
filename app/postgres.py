"""Postgres connection adapter for the same transactional workflow as SQLite."""


class Cursor:
    def __init__(self, cursor, inserted_id=None):
        self.cursor = cursor
        self.lastrowid = inserted_id

    def fetchone(self):
        return self.cursor.fetchone()

    def __iter__(self):
        return iter(self.cursor)


class Connection:
    def __init__(self, url):
        import psycopg
        from psycopg.rows import dict_row
        self.db = psycopg.connect(url, row_factory=dict_row, connect_timeout=15)

    def execute(self, sql, params=()):
        if sql == "BEGIN IMMEDIATE":
            # Serialize workflow mutations across processes, as SQLite does.
            return Cursor(self.db.execute("SELECT pg_advisory_xact_lock(71420319)"))
        sql = sql.replace("?", "%s").replace("audit(plan_id,user,", 'audit(plan_id,"user",')
        is_plan_insert = sql.startswith("INSERT INTO plans(")
        if is_plan_insert:
            sql += " RETURNING id"
        cursor = self.db.execute(sql, params)
        return Cursor(cursor, cursor.fetchone()["id"] if is_plan_insert else None)

    def commit(self):
        self.db.commit()

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return self.db.__exit__(exc_type, exc, traceback)


def init(url):
    with Connection(url) as db:
        for statement in (
            "CREATE TABLE IF NOT EXISTS plans(id BIGSERIAL PRIMARY KEY, brief TEXT NOT NULL, options TEXT NOT NULL, status TEXT NOT NULL, created TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS assets(id BIGSERIAL PRIMARY KEY, plan_id BIGINT NOT NULL REFERENCES plans(id), data TEXT NOT NULL, approved INTEGER NOT NULL DEFAULT 0, revision INTEGER NOT NULL DEFAULT 0)",
            'CREATE TABLE IF NOT EXISTS audit(id BIGSERIAL PRIMARY KEY, plan_id BIGINT REFERENCES plans(id), "user" TEXT NOT NULL, time TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL)',
            "CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, role TEXT NOT NULL, created TEXT NOT NULL, email TEXT NOT NULL DEFAULT '', auth_mode TEXT NOT NULL DEFAULT 'demo')",
        ):
            db.execute(statement)
