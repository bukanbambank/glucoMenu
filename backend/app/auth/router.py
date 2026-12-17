"""auth/router.py — Endpoint auth (POST /auth/register, POST /auth/login)."""
import sqlite3
from fastapi import APIRouter, Depends, status

from ..dependencies import get_db
from .schemas import RegisterRequest, LoginRequest, TokenResponse
from . import service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest, db: sqlite3.Connection = Depends(get_db)):
    """FR-01 — Registrasi pengguna baru."""
    return service.register_user(db, req)


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: sqlite3.Connection = Depends(get_db)):
    """FR-02 — Login, kembalikan JWT."""
    return service.login_user(db, req)
