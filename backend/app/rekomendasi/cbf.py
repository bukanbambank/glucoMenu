"""
rekomendasi/cbf.py — Constraint-Based Filtering (FR-07).

Hard constraint: TOLERANSI PELANGGARAN = 0.
Implementasi sebagai satu kondisi SQL tunggal — tidak ada bypass atau override.
Sumber: AGENTS.md § 3 Aturan Wajib No.1.
"""
import sqlite3
from dataclasses import dataclass, field


@dataclass
class FoodItem:
    food_id: int
    kode_bahan: str
    nama_bahan: str
    kelompok_pangan: str
    kategori_menu: str
    porsi_default_gram: int
    energi_kkal: float
    protein_g: float
    lemak_g: float
    karbohidrat_g: float
    serat_g: float
    natrium_mg: float
    assigned_portion_gram: float = 0.0


# CandidatePool: dict kategori → list FoodItem (semua sudah lolos hard constraint)
CandidatePool = dict[str, list[FoodItem]]


def apply_hard_constraint(db: sqlite3.Connection) -> CandidatePool:
    """
    FR-07 — Hard Constraint Filtering.

    Eliminasi PERMANEN:
      1. Baris is_complete = 0  (energi/gizi utama tidak lengkap)
      2. tag_filter != 'tidak_dibatasi'  (kategori larangan Kemenkes)
      3. kategori_menu IS NULL  (bumbu, minuman, kategori tidak dikenal)

    Tidak ada parameter yang dapat melemahkan ketiga kondisi ini.
    """
    rows = db.execute(
        """
        SELECT
            food_id, kode_bahan, nama_bahan, kelompok_pangan,
            kategori_menu, porsi_default_gram,
            energi_kkal, protein_g, lemak_g, karbohidrat_g, serat_g, natrium_mg
        FROM foods
        WHERE is_complete = 1
          AND tag_filter  = 'tidak_dibatasi'
          AND kategori_menu IS NOT NULL
        ORDER BY food_id ASC
        """
    ).fetchall()

    pool: CandidatePool = {
        "makanan_pokok": [],
        "sumber_protein": [],
        "sayur": [],
        "buah": [],
        "camilan": [],
    }

    for r in rows:
        item = FoodItem(
            food_id=r["food_id"],
            kode_bahan=r["kode_bahan"] or "",
            nama_bahan=r["nama_bahan"],
            kelompok_pangan=r["kelompok_pangan"] or "",
            kategori_menu=r["kategori_menu"],
            porsi_default_gram=r["porsi_default_gram"] or 100,
            energi_kkal=r["energi_kkal"] or 0.0,
            protein_g=r["protein_g"] or 0.0,
            lemak_g=r["lemak_g"] or 0.0,
            karbohidrat_g=r["karbohidrat_g"] or 0.0,
            serat_g=r["serat_g"] or 0.0,
            natrium_mg=r["natrium_mg"] or 0.0,
        )
        if item.kategori_menu in pool:
            pool[item.kategori_menu].append(item)

    return pool
