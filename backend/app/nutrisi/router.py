"""nutrisi/router.py — Endpoints profil & gizi (FR-03, FR-04, FR-05, FR-13)."""
import sqlite3
from fastapi import APIRouter, Depends, HTTPException, status

from ..dependencies import get_db, get_current_user
from .schemas import ProfileInput, ProfileResponse, NutritionNeedsResponse, BmiCalculateRequest, BmiCalculateResponse
from . import service

router = APIRouter(tags=["Nutrisi"])


@router.get("/profile", response_model=ProfileResponse)
def get_profile(
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """FR-03 — Ambil profil kesehatan user saat ini."""
    return service.get_profil(db, user["user_id"])


@router.put("/profile", response_model=NutritionNeedsResponse)
def update_profile(
    profil: ProfileInput,
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """FR-03 + FR-04 — Simpan profil dan hitung ulang kebutuhan gizi."""
    return service.simpan_profil_dan_hitung(db, user["user_id"], profil)


@router.get("/nutrition-needs", response_model=NutritionNeedsResponse)
def get_nutrition_needs(
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """FR-04 + FR-05 — Kebutuhan gizi terkini + distribusi 5 slot."""
    needs = service.get_nutrition_needs_latest(db, user["user_id"])
    if needs is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Profil belum lengkap. Silakan isi profil kesehatan terlebih dahulu.",
        )
    return needs


@router.post("/bmi/calculate", response_model=BmiCalculateResponse)
def calculate_bmi(
    req: BmiCalculateRequest,
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """FR-13 — Kalkulator IMT mandiri; opsional simpan ke profil."""
    return service.hitung_imt_mandiri(db, user["user_id"], req)
