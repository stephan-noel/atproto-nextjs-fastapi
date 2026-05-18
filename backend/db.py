import os
import sqlite3
from contextlib import contextmanager


# Helpers for managing database connection.
# Note that you could use a sqlite ":memory:" database instead. In that case you would want to have a global sqlite connection, instead of re-connecting per connection. This file-based setup is following the Flask docs/tutorial.
def get_session():
    db_path = os.environ.get("DATABASE_URL", "demo.sqlite")
    session = sqlite3.connect(db_path)
    session.row_factory = sqlite3.Row
    return session


@contextmanager
def Session():
    session = get_session()
    try:
        yield session
    finally:
        session.close()


def query_db(session: sqlite3.Connection, query, args=(), one=False):
    cur = session.cursor()
    cur.execute(query, args)
    rv = cur.fetchall()
    session.commit()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def init_db():
    print("initializing database...")
    with open("schema.sql", mode="r", encoding="utf-8") as f, Session() as session:
        session.cursor().executescript(f.read())
        session.commit()
