"""rekomendasi/router.py — Endpoints rekomendasi (FR-10–16)."""
import sqlite3
from fastapi import APIRouter, Depends, Query

from ..dependencies import get_db, get_current_user
from .schemas import RecommendationResponse, RecommendationSlotOut, SaveResponse, RecommendationListResponse
from . import service

router = APIRouter(prefix="/recommendations", tags=["Rekomendasi"])


@router.post("/generate", response_model=RecommendationResponse, status_code=201)
def generate(user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    """FR-10 — Generate rekomendasi menu harian."""
    return service.generate_recommendation(db, user["user_id"])


@router.post("/{rec_id}/slots/{slot_name}/regenerate", response_model=RecommendationSlotOut)
def regenerate_slot(
    rec_id: int, slot_name: str,
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """FR-11 — Ganti menu per slot."""
    return service.regenerate_slot(db, rec_id, slot_name, user["user_id"])


@router.post("/{rec_id}/slots/{slot_name}/generate-image")
def generate_slot_image_on_demand(
    rec_id: int, slot_name: str,
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """Generate gambar slot secara on-demand untuk menghemat kuota AI."""
    return service.generate_image_for_slot(db, rec_id, slot_name, user["user_id"])


@router.post("/{rec_id}/regenerate-all", response_model=RecommendationResponse)
def regenerate_all(
    rec_id: int,
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """FR-12 — Buat ulang seluruh menu."""
    return service.regenerate_all(db, rec_id, user["user_id"])


@router.post("/{rec_id}/save", response_model=SaveResponse)
def save_recommendation(
    rec_id: int,
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """FR-15 — Simpan rekomendasi (draft → saved)."""
    return service.save_recommendation(db, rec_id, user["user_id"])


@router.get("", response_model=RecommendationListResponse)
def list_recommendations(
    page: int = Query(default=1, ge=1),
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """FR-16 — Riwayat rekomendasi (status saved, terbaru di atas)."""
    return service.list_recommendations(db, user["user_id"], page)


@router.get("/{rec_id}", response_model=RecommendationResponse)
def get_detail(
    rec_id: int,
    user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    """FR-16 — Detail rekomendasi."""
    return service.get_recommendation_detail(db, rec_id, user["user_id"])
