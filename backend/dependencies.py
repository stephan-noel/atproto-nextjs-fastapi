import sqlite3

from fastapi import Cookie, Depends, HTTPException
from typing import Annotated
from db import Session


def get_db_session():
    with Session() as session:
        yield session


SessionDep = Annotated[sqlite3.Connection, Depends(get_db_session)]


def get_current_user(
    session: SessionDep,
    user_did: str | None = Cookie(default=None),
    session_id: str | None = Cookie(default=None),
) -> sqlite3.Row:
    if user_did is None or session_id is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    user = session.execute(
        "SELECT * FROM oauth_session WHERE did = ? AND session_id = ?",
        (user_did, session_id),
    ).fetchone()

    if user is None:
        raise HTTPException(status_code=401, detail="Invalid session")

    return user


CurrentUserDep = Annotated[sqlite3.Row, Depends(get_current_user)]
