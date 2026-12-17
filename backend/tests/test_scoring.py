"""test_scoring.py — Unit test FR-09 soft constraint scoring."""
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app.rekomendasi.scoring import (
    skor_energi, skor_serat, skor_variasi, skor_total, pilih_kombinasi_terbaik,
)
from backend.app.rekomendasi.cbf import FoodItem
from backend.config.clinical_constants import WEIGHT_ENERGI, WEIGHT_SERAT, WEIGHT_VARIASI


def _make_food(food_id, energi=200.0, serat=2.0) -> FoodItem:
    return FoodItem(
        food_id=food_id, kode_bahan=f"T{food_id:03d}",
        nama_bahan=f"Bahan-{food_id}", kelompok_pangan="Test",
        kategori_menu="sayur", porsi_default_gram=100,
        energi_kkal=energi, protein_g=5.0, lemak_g=2.0,
        karbohidrat_g=15.0, serat_g=serat, natrium_mg=10.0,
    )


def test_skor_energi_perfect():
    """E_combo = E_slot → skor = 1.0"""
    assert skor_energi(500, 500) == pytest.approx(1.0)


def test_skor_energi_zero():
    """E_combo sangat melebihi E_slot → skor = 0.0"""
    assert skor_energi(1500, 500) == 0.0


def test_skor_energi_partial():
    """|E - E_s| / E_s = 0.2 → skor = 0.8"""
    assert skor_energi(400, 500) == pytest.approx(0.8, abs=0.01)


def test_skor_serat_capped():
    """serat_combo > target → skor = 1.0"""
    assert skor_serat(10, 5) == 1.0


def test_skor_serat_zero_target():
    """target = 0 → skor = 1.0 (edge case)"""
    assert skor_serat(5, 0) == 1.0


def test_skor_serat_partial():
    """serat_combo = 3, target = 6 → skor = 0.5"""
    assert skor_serat(3, 6) == pytest.approx(0.5)


def test_skor_variasi_all_new():
    """Semua item baru → skor = 1.0"""
    items = [_make_food(i) for i in range(1, 4)]
    assert skor_variasi(items, used_food_ids=set()) == 1.0


def test_skor_variasi_all_used():
    """Semua item pernah dipakai → skor = 0.0"""
    items = [_make_food(i) for i in range(1, 4)]
    used = {1, 2, 3}
    assert skor_variasi(items, used) == 0.0


def test_skor_variasi_partial():
    """2 dari 3 item baru → skor ≈ 0.667"""
    items = [_make_food(i) for i in range(1, 4)]
    used = {1}
    assert skor_variasi(items, used) == pytest.approx(2/3, abs=0.001)


def test_skor_total_weights():
    """Bobot: 0.60+0.25+0.15 = 1.0"""
    assert abs(WEIGHT_ENERGI + WEIGHT_SERAT + WEIGHT_VARIASI - 1.0) < 1e-9


def test_skor_total_formula():
    """Skor total = 0.6×0.8 + 0.25×0.6 + 0.15×1.0 = 0.48+0.15+0.15 = 0.78"""
    hasil = skor_total(0.8, 0.6, 1.0)
    expected = 0.60*0.8 + 0.25*0.6 + 0.15*1.0
    assert hasil == pytest.approx(expected, abs=0.001)


def test_tiebreak_deterministik(monkeypatch):
    """Dua kombinasi skor sama → food_id terkecil menang."""
    import random
    monkeypatch.setattr(random, "choice", lambda x: x[0])
    combo_a = [_make_food(10), _make_food(20)]  # min food_id = 10
    combo_b = [_make_food(5),  _make_food(30)]  # min food_id = 5 → harus menang

    # Buat keduanya punya gizi yang sama (seimbang) dengan mod pool
    # Karena kita hanya test tie-break, kita bisa langsung test dengan
    # kombinasi yang menghasilkan skor sama
    best, logs = pilih_kombinasi_terbaik(
        [combo_a, combo_b],
        e_slot=400.0,   # sama jauh dari keduanya → skor_energi sama
        serat_slot=4.0,
        used_food_ids=set(),
    )
    # combo_b punya min food_id=5 lebih kecil dari combo_a (min=10)
    min_id_best = min(i.food_id for i in best.items)
    min_id_a = min(i.food_id for i in combo_a)
    min_id_b = min(i.food_id for i in combo_b)
    # Yang menang adalah yang skor totalnya lebih tinggi OR food_id lebih kecil jika skor sama
    assert min_id_best == min(min_id_a, min_id_b)


def test_pilih_kombinasi_mengembalikan_logs():
    """pilih_kombinasi_terbaik mengembalikan log untuk NFR-06."""
    combos = [[_make_food(1), _make_food(2)], [_make_food(3), _make_food(4)]]
    best, logs = pilih_kombinasi_terbaik(combos, 400, 4, set())
    assert isinstance(logs, list)
    assert len(logs) == 2  # satu log per kandidat
    assert "skor_total" in logs[0]
