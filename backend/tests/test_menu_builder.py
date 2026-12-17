"""test_menu_builder.py — Unit test FR-08, FR-08b."""
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app.rekomendasi.cbf import FoodItem, CandidatePool
from backend.app.rekomendasi.menu_builder import (
    build_slot, build_all_slots, calc_combination_nutrition,
    select_candidates, SlotBuildError,
)
from backend.config.clinical_constants import SLOT_ORDER, N_KANDIDAT


def _make_food(food_id, kategori, energi=100.0, serat=2.0) -> FoodItem:
    return FoodItem(
        food_id=food_id, kode_bahan=f"T{food_id:03d}",
        nama_bahan=f"Bahan-{food_id}", kelompok_pangan="Test",
        kategori_menu=kategori, porsi_default_gram=100,
        energi_kkal=energi, protein_g=5.0, lemak_g=2.0,
        karbohidrat_g=15.0, serat_g=serat, natrium_mg=10.0,
    )


@pytest.fixture
def full_pool() -> CandidatePool:
    return {
        "makanan_pokok": [_make_food(i, "makanan_pokok") for i in range(1, 8)],
        "sumber_protein": [_make_food(i, "sumber_protein") for i in range(11, 18)],
        "sayur": [_make_food(i, "sayur", serat=3.0) for i in range(21, 28)],
        "buah": [_make_food(i, "buah") for i in range(31, 38)],
        "camilan": [_make_food(i, "camilan") for i in range(41, 48)],
    }


def test_sarapan_structure(full_pool):
    """T-MB1: Sarapan punya makanan_pokok + sumber_protein + (sayur/buah)."""
    combos = build_slot("sarapan", full_pool, set())
    assert len(combos) > 0
    for combo in combos[:5]:
        cats = {item.kategori_menu for item in combo}
        assert "makanan_pokok" in cats
        assert "sumber_protein" in cats
        assert cats & {"sayur", "buah"}, "Harus ada sayur atau buah"


def test_makan_siang_structure(full_pool):
    """T-MB2: Makan siang punya 4 komponen."""
    combos = build_slot("makan_siang", full_pool, set())
    for combo in combos[:3]:
        cats = {item.kategori_menu for item in combo}
        assert "makanan_pokok" in cats
        assert "sumber_protein" in cats
        assert "sayur" in cats
        assert "buah" in cats


def test_camilan_structure(full_pool):
    """T-MB3: Camilan pagi berisi buah atau camilan."""
    combos = build_slot("camilan_pagi", full_pool, set())
    assert len(combos) > 0
    for combo in combos[:5]:
        cats = {item.kategori_menu for item in combo}
        assert cats & {"buah", "camilan"}


def test_makan_malam_structure(full_pool):
    """T-MB4: Makan malam: pokok + protein + sayur (tanpa buah)."""
    combos = build_slot("makan_malam", full_pool, set())
    for combo in combos[:3]:
        cats = {item.kategori_menu for item in combo}
        assert "makanan_pokok" in cats
        assert "sumber_protein" in cats
        assert "sayur" in cats


def test_5_slots_generated(full_pool):
    """T-MB5: build_all_slots menghasilkan semua 5 slot."""
    result = build_all_slots(full_pool, set())
    assert set(result.keys()) == set(SLOT_ORDER)
    for slot_name in SLOT_ORDER:
        assert len(result[slot_name]) > 0, f"Slot {slot_name} kosong"


def test_no_duplicate_food_in_combo(full_pool):
    """T-MB6: Tidak ada food_id duplikat dalam satu kombinasi."""
    combos = build_slot("makan_siang", full_pool, set())
    for combo in combos[:10]:
        ids = [item.food_id for item in combo]
        assert len(ids) == len(set(ids)), "Duplikat food_id dalam kombinasi"


def test_gizi_calculation():
    """T-MB7: calc_combination_nutrition benar untuk 100g per item."""
    item = _make_food(1, "makanan_pokok", energi=180.0)
    item.karbohidrat_g = 39.0
    item.protein_g = 3.0
    item.lemak_g = 0.5
    item.serat_g = 0.5
    item.natrium_mg = 1.0
    gizi = calc_combination_nutrition([item])
    assert gizi["energi"] == pytest.approx(180.0, abs=0.1)
    assert gizi["karbohidrat"] == pytest.approx(39.0, abs=0.1)


def test_fallback_longgar_variasi(full_pool):
    """T-MB8: Fallback step 1 — semua item sudah dipakai → longgarkan variasi."""
    all_ids = {item.food_id for items in full_pool.values() for item in items}
    combos = build_slot("sarapan", full_pool, all_ids)
    assert len(combos) > 0, "Fallback variasi harus berhasil"


def test_fallback_slot_error():
    """T-MB9: Pool kosong → SlotBuildError (bukan melemahkan hard constraint)."""
    empty_pool: CandidatePool = {
        "makanan_pokok": [], "sumber_protein": [],
        "sayur": [], "buah": [], "camilan": [],
    }
    with pytest.raises(SlotBuildError) as exc_info:
        build_slot("sarapan", empty_pool, set())
    assert exc_info.value.slot_name == "sarapan"


def test_select_candidates_urutan(full_pool):
    """T-MB10: Kandidat dengan serat tinggi diprioritaskan."""
    # Buat pool dengan serat bervariasi
    pool = {"sayur": [
        _make_food(1, "sayur", serat=1.0),
        _make_food(2, "sayur", serat=5.0),
        _make_food(3, "sayur", serat=3.0),
    ]}
    cands = select_candidates(pool, "sayur", n=3, used_food_ids=set())
    # food_id=2 (serat=5) harus pertama
    assert cands[0].food_id == 2
