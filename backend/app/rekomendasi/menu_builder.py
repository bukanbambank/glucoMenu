"""
rekomendasi/menu_builder.py — Menu Builder (FR-08, FR-08b).

Struktur kombinasi per slot (5 slot — OQ-1, FIX):
  sarapan      : makanan_pokok + sumber_protein + (sayur ATAU buah)
  camilan_pagi : buah ATAU camilan
  makan_siang  : makanan_pokok + sumber_protein + sayur + buah
  camilan_sore : buah ATAU camilan
  makan_malam  : makanan_pokok + sumber_protein + sayur

Fallback FR-08b:
  1. Longgarkan variasi (hapus filter used_ids)
  2. Jika tetap kosong → SlotBuildError
  Hard constraint TIDAK pernah dilonggarkan.
"""
from __future__ import annotations

import itertools
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING

from ...config.clinical_constants import (
    N_KANDIDAT, SLOT_ORDER,
    FIXED_PORTION_SAYUR, FIXED_PORTION_BUAH,
    MIN_PORTION_POKOK, MAX_PORTION_POKOK,
    MIN_PORTION_PROTEIN, MAX_PORTION_PROTEIN,
    MIN_PORTION_CAMILAN, MAX_PORTION_CAMILAN,
    P_KH, P_P, P_L
)

if TYPE_CHECKING:
    from .cbf import CandidatePool, FoodItem

log = logging.getLogger(__name__)


class SlotBuildError(Exception):
    """Raised ketika tidak ada kombinasi valid untuk suatu slot (FR-08b)."""
    def __init__(self, slot_name: str, reason: str):
        self.slot_name = slot_name
        self.reason = reason
        super().__init__(f"[{slot_name}] {reason}")


# ---------------------------------------------------------------------------
# Perhitungan gizi per kombinasi
# ---------------------------------------------------------------------------

def calc_combination_nutrition(items: list["FoodItem"]) -> dict[str, float]:
    """Hitung total gizi dari daftar FoodItem berdasarkan assigned_portion_gram atau porsi_default_gram."""
    tot = {
        "energi": 0.0,
        "protein": 0.0,
        "lemak": 0.0,
        "karbohidrat": 0.0,
        "serat": 0.0,
        "natrium": 0.0,
    }
    for it in items:
        p = getattr(it, "assigned_portion_gram", 0.0) or getattr(it, "porsi_default_gram", 100.0)
        ratio = p / 100.0
        tot["energi"] += (it.energi_kkal or 0.0) * ratio
        tot["protein"] += (it.protein_g or 0.0) * ratio
        tot["lemak"] += (it.lemak_g or 0.0) * ratio
        tot["karbohidrat"] += (it.karbohidrat_g or 0.0) * ratio
        tot["serat"] += (it.serat_g or 0.0) * ratio
        tot["natrium"] += (it.natrium_mg or 0.0) * ratio
    return tot

def scale_and_calc_combination(items: list["FoodItem"], target_energi: float) -> tuple[dict, list["FoodItem"]]:
    import copy
    scaled_items = []
    for it in items:
        # copy object to avoid mutating the global CandidatePool
        scaled_items.append(copy.replace(it) if hasattr(copy, 'replace') else copy.copy(it))
        
    target_carbo = (target_energi * P_KH) / 4.0
    target_protein = (target_energi * P_P) / 4.0
    
    # 1. Sayur & Buah (Fixed Portion)
    for it in scaled_items:
        if it.kategori_menu == "sayur":
            it.assigned_portion_gram = FIXED_PORTION_SAYUR
        elif it.kategori_menu == "buah":
            it.assigned_portion_gram = FIXED_PORTION_BUAH
            
    # Kurangi target dari Sayur & Buah
    for it in scaled_items:
        if it.kategori_menu in ["sayur", "buah"]:
            faktor = it.assigned_portion_gram / 100.0
            target_carbo -= (it.karbohidrat_g * faktor)
            target_protein -= (it.protein_g * faktor)
            target_energi -= (it.energi_kkal * faktor)

    # 2. Protein (Dynamic based on remaining protein target)
    for it in scaled_items:
        if it.kategori_menu == "sumber_protein":
            if target_protein > 0 and it.protein_g > 0:
                calc_gram = (target_protein / it.protein_g) * 100.0
                it.assigned_portion_gram = max(MIN_PORTION_PROTEIN, min(MAX_PORTION_PROTEIN, calc_gram))
            else:
                it.assigned_portion_gram = MIN_PORTION_PROTEIN
            faktor = it.assigned_portion_gram / 100.0
            target_carbo -= (it.karbohidrat_g * faktor)
            target_energi -= (it.energi_kkal * faktor)
            
    # 3. Camilan (Dynamic based on remaining energy)
    for it in scaled_items:
        if it.kategori_menu == "camilan":
            if target_energi > 0 and it.energi_kkal > 0:
                calc_gram = (target_energi / it.energi_kkal) * 100.0
                it.assigned_portion_gram = max(MIN_PORTION_CAMILAN, min(MAX_PORTION_CAMILAN, calc_gram))
            else:
                it.assigned_portion_gram = MIN_PORTION_CAMILAN
            faktor = it.assigned_portion_gram / 100.0
            target_carbo -= (it.karbohidrat_g * faktor)
            target_energi -= (it.energi_kkal * faktor)
            
    # 4. Makanan Pokok (Dynamic based on remaining carbs/energy)
    for it in scaled_items:
        if it.kategori_menu == "makanan_pokok":
            # prioritas sisa karbohidrat
            if target_carbo > 0 and it.karbohidrat_g > 0:
                calc_gram = (target_carbo / it.karbohidrat_g) * 100.0
                it.assigned_portion_gram = max(MIN_PORTION_POKOK, min(MAX_PORTION_POKOK, calc_gram))
            else:
                it.assigned_portion_gram = MIN_PORTION_POKOK

    # 5. Hitung Total Gizi
    total = {"energi": 0.0, "karbohidrat": 0.0, "protein": 0.0,
              "lemak": 0.0, "serat": 0.0, "natrium": 0.0}
    for item in scaled_items:
        faktor = item.assigned_portion_gram / 100.0
        total["energi"]      += item.energi_kkal    * faktor
        total["karbohidrat"] += item.karbohidrat_g  * faktor
        total["protein"]     += item.protein_g       * faktor
        total["lemak"]       += item.lemak_g         * faktor
        total["serat"]       += item.serat_g         * faktor
        total["natrium"]     += item.natrium_mg      * faktor

    return {k: round(v, 4) for k, v in total.items()}, scaled_items


# ---------------------------------------------------------------------------
# Pemilihan kandidat per kategori
# ---------------------------------------------------------------------------

def select_candidates(
    pool: "CandidatePool",
    kategori: str,
    n: int,
    used_food_ids: set[int],
    relax_variasi: bool = False,
    slot_name: str = "",
) -> list["FoodItem"]:
    """
    Ambil n kandidat teratas dari pool[kategori].
    Urutan prioritas (FR-08):
      1. Paling jarang di used_food_ids (belum dipakai → prioritas utama)
      2. Protein hewani (Daging, Ikan, Telur) vs Biji-bijian sesuai aturan slot
      3. Serat lebih tinggi
      4. food_id ascending (deterministik)
    relax_variasi=True → abaikan filter used_food_ids (fallback FR-08b step 1).
    """
    items = pool.get(kategori, [])
    if not items:
        return []

    # Aturan Khusus Slot:
    # 1. Makan Siang: makanan_pokok WAJIB selalu Nasi
    if slot_name == "makan_siang" and kategori == "makanan_pokok":
        nasi_items = [it for it in items if "nasi" in it.nama_bahan.lower() or "beras" in it.nama_bahan.lower()]
        if nasi_items:
            items = nasi_items

    # 2. Makan Siang & Makan Malam: sumber_protein selain biji-bijian (WAJIB hewani)
    #    Hanya Sarapan yang diperbolehkan biji-bijian (nabati/tahu/tempe/kacang)
    if slot_name in ("makan_siang", "makan_malam") and kategori == "sumber_protein":
        non_biji = [it for it in items if it.kelompok_pangan != "Kacang, Biji, Bean"]
        if non_biji:
            items = non_biji

    def sort_key(item: "FoodItem"):
        in_used = 1 if (not relax_variasi and item.food_id in used_food_ids) else 0
        
        animal_protein_boost = 0
        if kategori == "sumber_protein":
            is_animal = item.kelompok_pangan in ["Daging, Unggas", "Ikan, Kerang, Udang", "Telur"]
            is_biji = item.kelompok_pangan == "Kacang, Biji, Bean"
            if slot_name == "sarapan":
                # Di sarapan, biji-bijian (tahu/tempe/kacang) dipersilakan masuk dan diprioritaskan
                animal_protein_boost = 2 if is_biji else 1
            elif slot_name in ("makan_siang", "makan_malam"):
                animal_protein_boost = 2 if is_animal else -1
            else:
                animal_protein_boost = 1 if is_animal else 0
                
        return (in_used, -animal_protein_boost, -item.serat_g, item.food_id)

    return sorted(items, key=sort_key)[:n]


# ---------------------------------------------------------------------------
# Struktur slot — 5 slot FIX (OQ-1)
# ---------------------------------------------------------------------------

# Setiap slot: list of "komponen", dimana satu komponen bisa berupa
# satu kategori (str) atau alternatif (tuple of str).
_SLOT_STRUKTUR: dict[str, list] = {
    "sarapan":      ["makanan_pokok", "sumber_protein", ("sayur", "buah")],
    "camilan_pagi": [("buah", "camilan")],
    "makan_siang":  ["makanan_pokok", "sumber_protein", "sayur", "buah"],
    "camilan_sore": [("buah", "camilan")],
    "makan_malam":  ["makanan_pokok", "sumber_protein", "sayur"],
}


def _expand_alternatives(
    struktur: list,
    pool: "CandidatePool",
    n: int,
    used_food_ids: set[int],
    relax_variasi: bool,
    slot_name: str,
) -> list[list[list["FoodItem"]]]:
    """
    Untuk setiap komponen dalam struktur slot, kembalikan list kandidat.
    Komponen alternatif (tuple) → pilih kategori yang punya lebih banyak kandidat.
    Kembalikan list-of-list: setiap elemen adalah kandidat untuk satu posisi komponen.
    """
    expanded = []
    for komponen in struktur:
        if isinstance(komponen, tuple):
            # Pilih alternatif dengan lebih banyak kandidat
            best_kat = max(
                komponen,
                key=lambda k: len(select_candidates(pool, k, n, used_food_ids, relax_variasi, slot_name)),
            )
            cands = select_candidates(pool, best_kat, n, used_food_ids, relax_variasi, slot_name)
        else:
            cands = select_candidates(pool, komponen, n, used_food_ids, relax_variasi, slot_name)
        expanded.append(cands)
    return expanded


def build_slot(
    slot_name: str,
    pool: "CandidatePool",
    used_food_ids: set[int],
    n: int = N_KANDIDAT,
    excluded_combos: list[frozenset[int]] | None = None,
) -> list[list["FoodItem"]]:
    """
    FR-08 + FR-08b: Bentuk semua kombinasi valid untuk satu slot.

    Fallback:
      Step 1: Coba dengan relax_variasi=True (abaikan used_food_ids).
      Step 2: Jika masih kosong → raise SlotBuildError.
    Hard constraint tidak pernah dilonggarkan.
    """
    struktur = _SLOT_STRUKTUR[slot_name]
    excluded = set(excluded_combos or [])

    for relax in (False, True):
        expanded = _expand_alternatives(struktur, pool, n, used_food_ids, relax_variasi=relax, slot_name=slot_name)

        # Buat semua kombinasi (product)
        combos: list[list["FoodItem"]] = []
        for combo_tuple in itertools.product(*expanded):
            combo = list(combo_tuple)
            combo_ids = frozenset(item.food_id for item in combo)
            # Pastikan tidak ada duplikat food_id dalam satu kombinasi
            if len(combo_ids) < len(combo):
                continue
            # Abaikan kombinasi yang di-exclude (untuk FR-11 regenerate)
            if combo_ids in excluded:
                continue
            combos.append(combo)

        if combos:
            if relax:
                log.warning("[%s] Fallback FR-08b step 1: variasi dilonggarkan", slot_name)
            return combos

    raise SlotBuildError(slot_name, "Tidak ada kandidat tersedia. Periksa data TKPI.")


def build_all_slots(
    pool: "CandidatePool",
    used_food_ids: set[int],
    n: int = N_KANDIDAT,
) -> dict[str, list[list["FoodItem"]]]:
    """Bangun semua kandidat kombinasi untuk 5 slot (FR-08)."""
    result = {}
    for slot_name in SLOT_ORDER:
        try:
            result[slot_name] = build_slot(slot_name, pool, used_food_ids, n)
        except SlotBuildError as e:
            log.error("SlotBuildError: %s", e)
            result[slot_name] = []  # Kosong → service tangani dengan error response
    return result
