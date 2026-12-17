"""rekomendasi/schemas.py — Pydantic models untuk modul Rekomendasi."""
from pydantic import BaseModel


class RecommendationItemOut(BaseModel):
    food_id: int
    nama_bahan: str
    kategori_menu: str
    portion_gram: float
    portion_urt: str = ""
    portion_display: str = ""
    energi: float
    karbohidrat: float
    protein: float
    lemak: float
    serat: float
    natrium: float


class RecommendationSlotOut(BaseModel):
    slot_id: int | None = None
    slot_name: str
    slot_energi: float
    slot_karbohidrat: float
    slot_protein: float
    slot_lemak: float
    slot_serat: float
    slot_natrium: float
    slot_explanation: str
    items: list[RecommendationItemOut]
    slot_image_url: str | None = None


class RecommendationResponse(BaseModel):
    rec_id: int | None = None
    status: str  # draft / saved
    total_energi: float
    total_karbohidrat: float
    total_protein: float
    total_lemak: float
    total_serat: float
    total_natrium: float
    slots: list[RecommendationSlotOut]
    disclaimer: str = (
        "Aplikasi ini bersifat edukatif dan mengacu pada pedoman Kemenkes RI. "
        "Bukan pengganti konsultasi dokter atau ahli gizi."
    )


class SaveResponse(BaseModel):
    rec_id: int
    message: str = "Rekomendasi berhasil disimpan."


class RecommendationListItem(BaseModel):
    rec_id: int
    created_at: str
    saved_at: str | None
    total_energi: float
    total_karbohidrat: float = 0.0
    total_protein: float = 0.0
    total_lemak: float = 0.0
    total_serat: float = 0.0
    recommendation_status: str
    slot_summary: list[dict]


class RecommendationListResponse(BaseModel):
    page: int
    per_page: int
    total: int
    items: list[RecommendationListItem]
