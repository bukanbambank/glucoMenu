"""
auth/service.py — Auth business logic (FR-01, FR-02).
Password: bcrypt (NFR-05).
Token: JWT via python-jose.
"""
import os
from datetime import datetime, timedelta, timezone

import sqlite3
from fastapi import HTTPException, status
from jose import jwt
import bcrypt
from .schemas import RegisterRequest, LoginRequest, TokenResponse

# ---------------------------------------------------------------------------
# Konfigurasi — baca dari env (NFR-05)
# ---------------------------------------------------------------------------
SECRET_KEY      = os.getenv("JWT_SECRET_KEY", "GANTI_INI_DI_ENV_FILE_SEBELUM_PRODUKSI")
ALGORITHM       = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", "7"))


# ---------------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------------
def hash_password(plain: str) -> str:
    salt = bcrypt.gensalt()
    hashed_bytes = bcrypt.hashpw(plain.encode('utf-8'), salt)
    return hashed_bytes.decode('utf-8')


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode('utf-8'), hashed.encode('utf-8'))


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------
def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


# ---------------------------------------------------------------------------
# Business logic
# ---------------------------------------------------------------------------
def register_user(db: sqlite3.Connection, req: RegisterRequest) -> TokenResponse:
    # Cek email sudah terdaftar
    existing = db.execute(
        "SELECT user_id FROM users WHERE email = ?", (req.email,)
    ).fetchone()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email sudah terdaftar",
        )

    hashed = hash_password(req.password)
    cur = db.execute(
        "INSERT INTO users (nama, email, password_hash) VALUES (?, ?, ?)",
        (req.nama, req.email, hashed),
    )
    db.commit()
    user_id = cur.lastrowid

    # Buat profil kosong (agar GET /profile selalu ada row)
    db.execute(
        "INSERT INTO user_profiles (user_id) VALUES (?)", (user_id,)
    )
    db.commit()

    token = create_access_token(user_id)
    return TokenResponse(access_token=token, user_id=user_id, nama=req.nama)


def login_user(db: sqlite3.Connection, req: LoginRequest) -> TokenResponse:
    row = db.execute(
        "SELECT user_id, nama, password_hash FROM users WHERE email = ?",
        (req.email,),
    ).fetchone()

    if row is None or not verify_password(req.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email atau kata sandi salah",
        )

    token = create_access_token(row["user_id"])
    return TokenResponse(access_token=token, user_id=row["user_id"], nama=row["nama"])
