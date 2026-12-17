"""nutrisi/schemas.py — Pydantic models untuk modul Nutrisi (FR-03, FR-04, FR-05)."""
from typing import Literal
from pydantic import BaseModel, Field, model_validator


class ProfileInput(BaseModel):
    usia: int = Field(..., ge=18, le=100, description="Usia dalam tahun")
    jenis_kelamin: Literal["L", "P"]
    berat_badan: float = Field(..., ge=30, le=200, description="Berat badan dalam kg")
    tinggi_badan: float = Field(..., ge=120, le=220, description="Tinggi badan dalam cm")
    tingkat_aktivitas: Literal["ringan", "sedang", "berat"]


class ProfileResponse(BaseModel):
    profile_id: int | None
    usia: int | None
    jenis_kelamin: str | None
    berat_badan: float | None
    tinggi_badan: float | None
    tingkat_aktivitas: str | None
    is_complete: bool
    nama_pengguna: str | None = None
    imt: float | None = None
    klasifikasi_imt: str | None = None


class SlotTarget(BaseModel):
    slot_name: str
    persen: float
    energi_target: float   # kkal
    serat_target: float    # g


class NutritionNeedsResponse(BaseModel):
    need_id: int
    imt: float
    klasifikasi_imt: str
    bbi: float
    status_bb: str
    keb: float
    energi_harian: float
    target_karbohidrat: float
    kh_adjusted: bool
    target_protein: float
    target_lemak: float
    target_serat: float
    slot_distribution: list[SlotTarget]


class BmiCalculateRequest(BaseModel):
    berat_badan: float = Field(..., ge=30, le=200)
    tinggi_badan: float = Field(..., ge=120, le=220)
    save_to_profile: bool = False


class BmiCalculateResponse(BaseModel):
    berat_badan: float
    tinggi_badan: float
    imt: float
    klasifikasi_imt: str
    pesan_edukatif: str
    saved_to_profile: bool = False
