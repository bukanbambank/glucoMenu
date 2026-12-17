"""
nutrisi/service.py — Kalkulasi kebutuhan gizi (FR-04, FR-05).

Semua rumus PERSIS sesuai AGENTS.md Bagian 5 + clinical_constants.py.
TIDAK ada konstanta yang di-hardcode di file ini.
Rujukan: PNPK Tatalaksana DMT2 Dewasa (Kepmenkes HK.01.07/MENKES/302/2026).
"""
import logging
import sqlite3
from datetime import datetime

from fastapi import HTTPException, status
from pydantic import ValidationError

from ..utils.time_utils import get_now

from ...config.clinical_constants import (
    ACTIVITY_FACTOR,
    BBI_THRESHOLD_LAKI,
    BBI_THRESHOLD_PEREMPUAN,
    BB_STATUS_NORMAL_RANGE,
    IMT_KATEGORI,
    MIN_KH_GRAM,
    P_KH, P_P, P_L,
    SERAT_PER_1000_KKAL,
    SLOT_DISTRIBUTION,
    SLOT_ORDER,
    TARGET_SERAT_MAX_GRAM,
    TARGET_SERAT_MIN_GRAM,
)
from .schemas import (
    NutritionNeedsResponse,
    ProfileInput,
    ProfileResponse,
    SlotTarget,
    BmiCalculateRequest,
    BmiCalculateResponse,
)

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Rumus dasar (FR-04)
# ---------------------------------------------------------------------------

def hitung_imt(bb: float, tb_cm: float) -> float:
    """IMT = BB(kg) / TB(m)²"""
    tb_m = tb_cm / 100
    return round(bb / (tb_m ** 2), 2)


def klasifikasi_imt(imt: float) -> str:
    """Klasifikasi IMT Asia dewasa sesuai IMT_KATEGORI dari clinical_constants."""
    for batas, label in IMT_KATEGORI:
        if imt < batas:
            return label
    return IMT_KATEGORI[-1][1]


def hitung_bbi(jenis_kelamin: str, tb_cm: float) -> float:
    """
    BBI Broca modifikasi (FR-04):
    - L & TB ≥ 160 cm → 90% × (TB − 100)
    - P & TB ≥ 150 cm → 90% × (TB − 100)
    - Selain itu       → TB − 100
    """
    threshold = BBI_THRESHOLD_LAKI if jenis_kelamin == "L" else BBI_THRESHOLD_PEREMPUAN
    if tb_cm >= threshold:
        return round(0.9 * (tb_cm - 100), 2)
    return round(tb_cm - 100, 2)


def status_bb_vs_bbi(bb: float, bbi: float) -> str:
    """
    Status BB vs BBI (±10% BBI):
    - BB < BBI × (1 − 0.10) → kurus
    - BB > BBI × (1 + 0.10) → gemuk
    - Selain itu             → normal
    """
    lower = bbi * (1 - BB_STATUS_NORMAL_RANGE)
    upper = bbi * (1 + BB_STATUS_NORMAL_RANGE)
    if bb < lower:
        return "kurus"
    if bb > upper:
        return "gemuk"
    return "normal"


def pilih_bb_untuk_keb(bb_aktual: float, bbi: float, status: str) -> float:
    """
    OQ-3 (FINAL): BB aktual jika status kurus, BBI jika normal/gemuk.
    """
    return bb_aktual if status == "kurus" else bbi


def hitung_keb(jenis_kelamin: str, bb: float, tb_cm: float, usia: int) -> float:
    """
    KEB Harris-Benedict (FR-04 / AGENTS.md Bagian 5):
    - L: 66,5 + (13,8 × BB) + (5 × TB) − (6,8 × U)
    - P: 665  + (9,6 × BB) + (1,8 × TB) − (4,7 × U)
    """
    if jenis_kelamin == "L":
        return round(66.5 + 13.8 * bb + 5 * tb_cm - 6.8 * usia, 2)
    return round(665 + 9.6 * bb + 1.8 * tb_cm - 4.7 * usia, 2)


def hitung_energi_harian(keb: float, aktivitas: str) -> float:
    """Eh = KEB × Faktor Aktivitas."""
    return round(keb * ACTIVITY_FACTOR[aktivitas], 2)


def hitung_target_makro(eh: float) -> dict:
    """
    Target makronutrien (FR-04):
    - KH   = (Eh × P_KH) / 4 ; guard ≥ MIN_KH_GRAM
    - P    = (Eh × P_P)  / 4
    - Lemak = (Eh × P_L)  / 9
    Kembalikan dict + flag kh_adjusted.
    """
    kh_raw = (eh * P_KH) / 4
    kh_adjusted = kh_raw < MIN_KH_GRAM
    kh = MIN_KH_GRAM if kh_adjusted else round(kh_raw, 2)
    if kh_adjusted:
        log.info("KH guard: %.1f g dinaikkan ke %d g", kh_raw, MIN_KH_GRAM)
    return {
        "target_karbohidrat": kh,
        "kh_adjusted": kh_adjusted,
        "target_protein": round((eh * P_P) / 4, 2),
        "target_lemak":   round((eh * P_L) / 9, 2),
    }


def hitung_target_serat(eh: float) -> float:
    """
    Target serat (FR-04): titik acuan 14g/1000kkal, dibatasi [20, 35] g/hari.
    """
    raw = (eh / 1000) * SERAT_PER_1000_KKAL
    return round(max(TARGET_SERAT_MIN_GRAM, min(raw, TARGET_SERAT_MAX_GRAM)), 2)


def hitung_distribusi_slot(eh: float, serat: float) -> list[SlotTarget]:
    """
    FR-05 — Distribusi 5 slot (FIX, OQ-1).
    Kembalikan list SlotTarget sesuai SLOT_ORDER.
    """
    return [
        SlotTarget(
            slot_name=slot,
            persen=pct,
            energi_target=round(eh * pct, 2),
            serat_target=round(serat * pct, 2),
        )
        for slot, pct in ((s, SLOT_DISTRIBUTION[s]) for s in SLOT_ORDER)
    ]


# ---------------------------------------------------------------------------
# Kalkulasi lengkap & simpan ke DB
# ---------------------------------------------------------------------------

def hitung_dan_simpan_gizi(
    db: sqlite3.Connection, user_id: int, profil: ProfileInput
) -> NutritionNeedsResponse:
    """Hitung semua komponen gizi dan simpan ke nutrition_needs (FR-04)."""

    imt       = hitung_imt(profil.berat_badan, profil.tinggi_badan)
    klas_imt  = klasifikasi_imt(imt)
    bbi       = hitung_bbi(profil.jenis_kelamin, profil.tinggi_badan)
    status_bb = status_bb_vs_bbi(profil.berat_badan, bbi)
    bb_keb    = pilih_bb_untuk_keb(profil.berat_badan, bbi, status_bb)
    keb       = hitung_keb(profil.jenis_kelamin, bb_keb, profil.tinggi_badan, profil.usia)
    eh        = hitung_energi_harian(keb, profil.tingkat_aktivitas)
    makro     = hitung_target_makro(eh)
    serat     = hitung_target_serat(eh)
    distribusi = hitung_distribusi_slot(eh, serat)

    cur = db.execute(
        """
        INSERT INTO nutrition_needs (
            user_id, imt, klasifikasi_imt, bbi, status_bb, keb,
            energi_harian, target_karbohidrat, kh_adjusted,
            target_protein, target_lemak, target_serat
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            user_id, imt, klas_imt, bbi, status_bb, keb,
            eh,
            makro["target_karbohidrat"], int(makro["kh_adjusted"]),
            makro["target_protein"], makro["target_lemak"], serat,
        ),
    )
    need_id = cur.lastrowid

    log.info(
        "user=%d need_id=%d IMT=%.2f Eh=%.0f KH=%.0f P=%.0f L=%.0f Serat=%.0f%s",
        user_id, need_id, imt, eh,
        makro["target_karbohidrat"], makro["target_protein"],
        makro["target_lemak"], serat,
        " [KH adjusted]" if makro["kh_adjusted"] else "",
    )

    return NutritionNeedsResponse(
        need_id=need_id,
        imt=imt,
        klasifikasi_imt=klas_imt,
        bbi=bbi,
        status_bb=status_bb,
        keb=keb,
        energi_harian=eh,
        target_karbohidrat=makro["target_karbohidrat"],
        kh_adjusted=makro["kh_adjusted"],
        target_protein=makro["target_protein"],
        target_lemak=makro["target_lemak"],
        target_serat=serat,
        slot_distribution=distribusi,
    )


def get_profil(db: sqlite3.Connection, user_id: int) -> ProfileResponse:
    user_row = db.execute("SELECT nama FROM users WHERE user_id = ?", (user_id,)).fetchone()
    nama = user_row["nama"] if user_row else None

    row = db.execute(
        "SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)
    ).fetchone()
    if row is None:
        return ProfileResponse(
            profile_id=None, usia=None, jenis_kelamin=None,
            berat_badan=None, tinggi_badan=None, tingkat_aktivitas=None,
            is_complete=False, nama_pengguna=nama,
        )
    fields = [row["usia"], row["jenis_kelamin"], row["berat_badan"],
              row["tinggi_badan"], row["tingkat_aktivitas"]]
    
    need_row = db.execute(
        "SELECT imt, klasifikasi_imt FROM nutrition_needs WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
        (user_id,)
    ).fetchone()

    return ProfileResponse(
        profile_id=row["profile_id"],
        usia=row["usia"],
        jenis_kelamin=row["jenis_kelamin"],
        berat_badan=row["berat_badan"],
        tinggi_badan=row["tinggi_badan"],
        tingkat_aktivitas=row["tingkat_aktivitas"],
        is_complete=all(f is not None for f in fields),
        nama_pengguna=nama,
        imt=need_row["imt"] if need_row else None,
        klasifikasi_imt=need_row["klasifikasi_imt"] if need_row else None,
    )


def simpan_profil_dan_hitung(
    db: sqlite3.Connection, user_id: int, profil: ProfileInput
) -> NutritionNeedsResponse:
    """Upsert profil + hitung gizi (FR-03 + FR-04)."""
    now = get_now().strftime("%Y-%m-%d %H:%M:%S")
    db.execute(
        """
        INSERT INTO user_profiles (user_id, usia, jenis_kelamin, berat_badan,
                                   tinggi_badan, tingkat_aktivitas, updated_at)
        VALUES (?,?,?,?,?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET
            usia=excluded.usia,
            jenis_kelamin=excluded.jenis_kelamin,
            berat_badan=excluded.berat_badan,
            tinggi_badan=excluded.tinggi_badan,
            tingkat_aktivitas=excluded.tingkat_aktivitas,
            updated_at=excluded.updated_at
        """,
        (user_id, profil.usia, profil.jenis_kelamin, profil.berat_badan,
         profil.tinggi_badan, profil.tingkat_aktivitas, now),
    )
    return hitung_dan_simpan_gizi(db, user_id, profil)


def get_nutrition_needs_latest(
    db: sqlite3.Connection, user_id: int
) -> NutritionNeedsResponse | None:
    """Ambil nutrition_needs terbaru untuk user."""
    row = db.execute(
        """
        SELECT * FROM nutrition_needs
        WHERE user_id = ?
        ORDER BY created_at DESC LIMIT 1
        """,
        (user_id,),
    ).fetchone()
    if row is None:
        return None

    profil_row = db.execute(
        "SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)
    ).fetchone()
    serat = row["target_serat"] or 25.0
    eh    = row["energi_harian"] or 0.0
    distribusi = hitung_distribusi_slot(eh, serat)

    return NutritionNeedsResponse(
        need_id=row["need_id"],
        imt=row["imt"],
        klasifikasi_imt=row["klasifikasi_imt"],
        bbi=row["bbi"],
        status_bb=row["status_bb"],
        keb=row["keb"],
        energi_harian=eh,
        target_karbohidrat=row["target_karbohidrat"],
        kh_adjusted=bool(row["kh_adjusted"]),
        target_protein=row["target_protein"],
        target_lemak=row["target_lemak"],
        target_serat=serat,
        slot_distribution=distribusi,
    )


# ---------------------------------------------------------------------------
# Kalkulator IMT mandiri (FR-13)
# ---------------------------------------------------------------------------
_PESAN = {
    "Kurang":             "Berat badan Anda di bawah normal. Konsultasikan dengan tenaga kesehatan.",
    "Normal":             "Berat badan Anda normal. Pertahankan pola makan sehat.",
    "Berat badan lebih":  "Berat badan Anda sedikit berlebih. Perhatikan asupan kalori.",
    "Obesitas I":         "Anda mengalami obesitas. Segera konsultasikan dengan tenaga kesehatan.",
    "Obesitas II":        "Anda mengalami obesitas berat. Segera konsultasikan dengan tenaga kesehatan.",
}


def hitung_imt_mandiri(
    db: sqlite3.Connection, user_id: int, req: BmiCalculateRequest
) -> BmiCalculateResponse:
    imt     = hitung_imt(req.berat_badan, req.tinggi_badan)
    kategori = klasifikasi_imt(imt)
    saved   = False
    if req.save_to_profile:
        profil_row = db.execute(
            "SELECT * FROM user_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        if profil_row and profil_row["usia"] and profil_row["jenis_kelamin"] and profil_row["tingkat_aktivitas"]:
            now = get_now().strftime("%Y-%m-%d %H:%M:%S")
            db.execute(
                """UPDATE user_profiles
                   SET berat_badan=?, tinggi_badan=?, updated_at=?
                   WHERE user_id=?""",
                (req.berat_badan, req.tinggi_badan, now, user_id),
            )
            profil_obj = ProfileInput(
                usia=profil_row["usia"],
                jenis_kelamin=profil_row["jenis_kelamin"],
                berat_badan=req.berat_badan,
                tinggi_badan=req.tinggi_badan,
                tingkat_aktivitas=profil_row["tingkat_aktivitas"],
            )
            hitung_dan_simpan_gizi(db, user_id, profil_obj)
            saved = True

    return BmiCalculateResponse(
        berat_badan=req.berat_badan,
        tinggi_badan=req.tinggi_badan,
        imt=imt,
        klasifikasi_imt=kategori,
        pesan_edukatif=_PESAN.get(kategori, ""),
        saved_to_profile=saved,
    )
