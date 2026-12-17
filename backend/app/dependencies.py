"""
dependencies.py — FastAPI reusable dependencies.
  get_db()           → yield sqlite3.Connection per request
  get_current_user() → decode JWT, return user_id (int)
"""
import os
from typing import Generator

import sqlite3
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

from .database import get_connection

# ---------------------------------------------------------------------------
# JWT config — baca dari env (jangan hardcode di kode)
# ---------------------------------------------------------------------------
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "GANTI_INI_DI_ENV_FILE_SEBELUM_PRODUKSI")
ALGORITHM  = "HS256"

security = HTTPBearer()


# ---------------------------------------------------------------------------
# Dependency: database connection (satu per request)
# ---------------------------------------------------------------------------
def get_db() -> Generator[sqlite3.Connection, None, None]:
    con = get_connection()
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Dependency: JWT authentication
# ---------------------------------------------------------------------------
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Decode JWT dan kembalikan dict {user_id, email, nama}."""
    token = credentials.credentials
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token tidak valid atau sudah kedaluwarsa",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int | None = payload.get("sub")
        if user_id is None:
            raise credentials_exc
        user_id = int(user_id)
    except (JWTError, ValueError):
        raise credentials_exc

    row = db.execute(
        "SELECT user_id, email, nama FROM users WHERE user_id = ?", (user_id,)
    ).fetchone()
    if row is None:
        raise credentials_exc
    return dict(row)
