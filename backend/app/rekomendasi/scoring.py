"""
rekomendasi/scoring.py — Soft Constraint Scoring (FR-09).

Formula:
  Skor Energi  = max(0, 1 − |E_combo − E_slot| / E_slot)
  Skor Serat   = min(serat_combo / target_serat_slot, 1.0)
  Skor Variasi = proporsi item yang belum pernah dipakai
  Skor Total   = W_E * E + W_S * S + W_V * V

Bobot dari clinical_constants (NFR-07). Skor dicatat untuk NFR-06.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ...config.clinical_constants import WEIGHT_ENERGI, WEIGHT_SERAT, WEIGHT_VARIASI

if TYPE_CHECKING:
    from .cbf import FoodItem


@dataclass
class ScoredCombination:
    items: list["FoodItem"]
    energi: float
    karbohidrat: float
    protein: float
    lemak: float
    serat: float
    natrium: float
    skor_energi: float
    skor_serat: float
    skor_variasi: float
    skor_total: float
    log_detail: dict  # NFR-06


def skor_energi(e_combo: float, e_slot: float) -> float:
    """FR-09: Skor Energi."""
    if e_slot <= 0:
        return 0.0
    return max(0.0, 1.0 - abs(e_combo - e_slot) / e_slot)


def skor_serat(serat_combo: float, target_serat_slot: float) -> float:
    """FR-09: Skor Serat."""
    if target_serat_slot <= 0:
        return 1.0
    return min(serat_combo / target_serat_slot, 1.0)


def skor_variasi(items: list["FoodItem"], used_food_ids: set[int]) -> float:
    """FR-09: Skor Variasi = proporsi item yang belum pernah/jarang dipakai."""
    if not items:
        return 0.0
    baru = sum(1 for item in items if item.food_id not in used_food_ids)
    return round(baru / len(items), 4)


def skor_total(se: float, ss: float, sv: float) -> float:
    """FR-09: Skor Total = 0.60×E + 0.25×S + 0.15×V."""
    return round(WEIGHT_ENERGI * se + WEIGHT_SERAT * ss + WEIGHT_VARIASI * sv, 6)


def score_combination(
    items: list["FoodItem"],
    e_slot: float,
    serat_slot: float,
    used_food_ids: set[int],
) -> ScoredCombination:
    """Hitung semua skor untuk satu kombinasi item."""
    from .menu_builder import scale_and_calc_combination  # avoid circular at module level
    gizi, scaled_items = scale_and_calc_combination(items, e_slot)

    se = skor_energi(gizi["energi"], e_slot)
    ss = skor_serat(gizi["serat"], serat_slot)
    sv = skor_variasi(scaled_items, used_food_ids)
    st = skor_total(se, ss, sv)

    return ScoredCombination(
        items=scaled_items,
        energi=gizi["energi"],
        karbohidrat=gizi["karbohidrat"],
        protein=gizi["protein"],
        lemak=gizi["lemak"],
        serat=gizi["serat"],
        natrium=gizi["natrium"],
        skor_energi=se,
        skor_serat=ss,
        skor_variasi=sv,
        skor_total=st,
        log_detail={
            "food_ids": [i.food_id for i in items],
            "nama": [i.nama_bahan for i in items],
            "skor_energi": se,
            "skor_serat": ss,
            "skor_variasi": sv,
            "skor_total": st,
            "e_combo": gizi["energi"],
            "e_slot": e_slot,
        },
    )


def pilih_kombinasi_terbaik(
    kandidat_list: list[list["FoodItem"]],
    e_slot: float,
    serat_slot: float,
    used_food_ids: set[int],
    slot_name: str = "",
) -> tuple[ScoredCombination, list[dict]]:
    """
    Evaluasi semua kandidat kombinasi, pilih yang terbaik.
    Tie-break deterministik: food_id terkecil per kombinasi.
    Kembalikan (kombinasi_terbaik, all_logs) untuk NFR-06.
    """
    scored: list[ScoredCombination] = []
    for combo in kandidat_list:
        sc = score_combination(combo, e_slot, serat_slot, used_food_ids)
        scored.append(sc)

    def _get_pref_score(sc: ScoredCombination) -> int:
        for item in sc.items:
            if item.kategori_menu == "sumber_protein":
                kp = item.kelompok_pangan
                if slot_name == "sarapan":
                    # Di sarapan, biji-bijian (tahu, tempe, kacang) diprioritaskan
                    if kp == "Kacang, Biji, Bean":
                        return 2
                    elif kp in ["Daging, Unggas", "Ikan, Kerang, Udang", "Telur"]:
                        return 1
                else:
                    if kp in ["Daging, Unggas", "Ikan, Kerang, Udang", "Telur"]:
                        return 2
                    elif kp == "Kacang, Biji, Bean":
                        return 0
        return 1

    # Sort: pref_score DESC, lalu skor_total DESC, lalu min food_id ASC
    scored.sort(
        key=lambda sc: (-_get_pref_score(sc), -sc.skor_total, min(i.food_id for i in sc.items))
    )

    all_logs = [sc.log_detail for sc in scored]
    
    # Pilih dari top 3, TAPI pastikan mereka memiliki pref_score yang sama dengan rank 1
    # agar prioritas protein benar-benar terjadi
    if not scored:
        raise ValueError("Tidak ada kandidat untuk di-score.")
        
    best_pref = _get_pref_score(scored[0])
    valid_top_candidates = [sc for sc in scored[:3] if _get_pref_score(sc) == best_pref]
    
    import random
    best_choice = random.choice(valid_top_candidates)
    
    return best_choice, all_logs
