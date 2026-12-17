"""
test_nutrisi.py — Unit test rumus gizi (FR-04, FR-05).
Memverifikasi bahwa semua rumus sesuai PNPK / AGENTS.md Bagian 5.
"""
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app.nutrisi.service import (
    hitung_imt, klasifikasi_imt, hitung_bbi, status_bb_vs_bbi,
    pilih_bb_untuk_keb, hitung_keb, hitung_energi_harian,
    hitung_target_makro, hitung_target_serat, hitung_distribusi_slot,
)
from backend.config.clinical_constants import MIN_KH_GRAM, SLOT_DISTRIBUTION, SLOT_ORDER


# ---------------------------------------------------------------------------
# IMT
# ---------------------------------------------------------------------------
def test_imt_formula():
    """BB=70, TB=170 → IMT = 70/(1.70²) = 24.22"""
    assert hitung_imt(70, 170) == pytest.approx(24.22, abs=0.01)


def test_imt_klasifikasi_normal():
    assert klasifikasi_imt(22.0) == "Normal"

def test_imt_klasifikasi_batas_bawah_normal():
    assert klasifikasi_imt(18.5) == "Normal"

def test_imt_klasifikasi_kurang():
    assert klasifikasi_imt(18.4) == "Kurang"

def test_imt_klasifikasi_berat_lebih():
    """22.9 → Normal, 23.0 → Berat badan lebih (batas Asia)"""
    assert klasifikasi_imt(22.9) == "Normal"
    assert klasifikasi_imt(23.0) == "Berat badan lebih"

def test_imt_klasifikasi_obesitas_i():
    assert klasifikasi_imt(25.0) == "Obesitas I"

def test_imt_klasifikasi_obesitas_ii():
    assert klasifikasi_imt(30.0) == "Obesitas II"


# ---------------------------------------------------------------------------
# BBI (Broca modifikasi)
# ---------------------------------------------------------------------------
def test_bbi_laki_tinggi():
    """L, TB=170 → 90% × (170-100) = 63"""
    assert hitung_bbi("L", 170) == pytest.approx(63.0, abs=0.01)

def test_bbi_laki_pendek():
    """L, TB=158 (< 160) → TB-100 = 58"""
    assert hitung_bbi("L", 158) == pytest.approx(58.0, abs=0.01)

def test_bbi_laki_tepat_threshold():
    """L, TB=160 → 90% × 60 = 54"""
    assert hitung_bbi("L", 160) == pytest.approx(54.0, abs=0.01)

def test_bbi_perempuan_tinggi():
    """P, TB=155 (≥150) → 90% × (155-100) = 49.5"""
    assert hitung_bbi("P", 155) == pytest.approx(49.5, abs=0.01)

def test_bbi_perempuan_pendek():
    """P, TB=148 (< 150) → TB-100 = 48"""
    assert hitung_bbi("P", 148) == pytest.approx(48.0, abs=0.01)

def test_bbi_perempuan_tepat_threshold():
    """P, TB=150 → 90% × 50 = 45"""
    assert hitung_bbi("P", 150) == pytest.approx(45.0, abs=0.01)


# ---------------------------------------------------------------------------
# Status BB vs BBI
# ---------------------------------------------------------------------------
def test_status_bb_normal():
    """BB = BBI → normal"""
    assert status_bb_vs_bbi(63, 63) == "normal"

def test_status_bb_kurus():
    """BB < 90% BBI → kurus"""
    assert status_bb_vs_bbi(50, 63) == "kurus"

def test_status_bb_gemuk():
    """BB > 110% BBI → gemuk"""
    assert status_bb_vs_bbi(80, 63) == "gemuk"

def test_status_bb_batas_bawah_normal():
    """BB = 90% BBI (batas bawah normal) → normal"""
    bbi = 60.0
    bb  = bbi * 0.90
    assert status_bb_vs_bbi(bb, bbi) == "normal"


# ---------------------------------------------------------------------------
# BB untuk KEB (OQ-3)
# ---------------------------------------------------------------------------
def test_bb_keb_kurus_pakai_aktual():
    """Status kurus → BB aktual dipakai di KEB"""
    assert pilih_bb_untuk_keb(50, 63, "kurus") == 50

def test_bb_keb_normal_pakai_bbi():
    """Status normal → BBI dipakai di KEB"""
    assert pilih_bb_untuk_keb(65, 63, "normal") == 63

def test_bb_keb_gemuk_pakai_bbi():
    """Status gemuk → BBI dipakai di KEB"""
    assert pilih_bb_untuk_keb(80, 63, "gemuk") == 63


# ---------------------------------------------------------------------------
# KEB Harris-Benedict
# ---------------------------------------------------------------------------
def test_keb_laki():
    """L: 66.5 + 13.8×63 + 5×170 − 6.8×45 = 66.5+869.4+850−306 = 1479.9"""
    keb = hitung_keb("L", 63, 170, 45)
    assert keb == pytest.approx(1479.9, abs=0.5)

def test_keb_perempuan():
    """P: 665 + 9.6×49.5 + 1.8×155 − 4.7×40 = 665+475.2+279−188 = 1231.2"""
    keb = hitung_keb("P", 49.5, 155, 40)
    assert keb == pytest.approx(1231.2, abs=0.5)


# ---------------------------------------------------------------------------
# Energi Harian
# ---------------------------------------------------------------------------
def test_energi_harian_ringan():
    keb = 1480.0
    assert hitung_energi_harian(keb, "ringan") == pytest.approx(1480 * 1.3, abs=1.0)

def test_energi_harian_sedang():
    assert hitung_energi_harian(1480, "sedang") == pytest.approx(1480 * 1.5, abs=1.0)

def test_energi_harian_berat():
    assert hitung_energi_harian(1480, "berat") == pytest.approx(1480 * 1.7, abs=1.0)


# ---------------------------------------------------------------------------
# Target Makro
# ---------------------------------------------------------------------------
def test_kh_normal():
    """Eh=2000 → KH = 2000×0.6/4 = 300g"""
    m = hitung_target_makro(2000)
    assert m["target_karbohidrat"] == pytest.approx(300.0, abs=0.5)
    assert not m["kh_adjusted"]

def test_kh_guard_min130():
    """Eh sangat rendah → KH naik ke 130g, kh_adjusted=True"""
    m = hitung_target_makro(500)  # KH = 500×0.6/4 = 75g < 130
    assert m["target_karbohidrat"] == MIN_KH_GRAM
    assert m["kh_adjusted"] is True

def test_target_protein():
    """Eh=2000 → P = 2000×0.15/4 = 75g"""
    m = hitung_target_makro(2000)
    assert m["target_protein"] == pytest.approx(75.0, abs=0.5)

def test_target_lemak():
    """Eh=2000 → L = 2000×0.25/9 = 55.56g"""
    m = hitung_target_makro(2000)
    assert m["target_lemak"] == pytest.approx(55.56, abs=0.5)


# ---------------------------------------------------------------------------
# Target Serat
# ---------------------------------------------------------------------------
def test_target_serat_normal():
    """Eh=2000 → serat = 2000/1000×14 = 28g"""
    assert hitung_target_serat(2000) == pytest.approx(28.0, abs=0.1)

def test_target_serat_min_clamp():
    """Eh=1000 → serat=14g < 20 → clamp ke 20"""
    assert hitung_target_serat(1000) == 20.0

def test_target_serat_max_clamp():
    """Eh=4000 → serat=56g > 35 → clamp ke 35"""
    assert hitung_target_serat(4000) == 35.0


# ---------------------------------------------------------------------------
# Distribusi Slot (FR-05)
# ---------------------------------------------------------------------------
def test_slot_distribution_sum100():
    """Σ persentase 5 slot = 100%"""
    total = sum(SLOT_DISTRIBUTION.values())
    assert abs(total - 1.0) < 1e-9

def test_slot_distribution_5_slots():
    """Harus ada tepat 5 slot"""
    assert len(SLOT_DISTRIBUTION) == 5
    assert set(SLOT_DISTRIBUTION.keys()) == set(SLOT_ORDER)

def test_distribusi_slot_output():
    """hitung_distribusi_slot mengembalikan 5 SlotTarget dengan E_s yang benar"""
    distribusi = hitung_distribusi_slot(2000, 28)
    assert len(distribusi) == 5
    sarapan = next(s for s in distribusi if s.slot_name == "sarapan")
    assert sarapan.energi_target == pytest.approx(2000 * 0.20, abs=1.0)
    makan_siang = next(s for s in distribusi if s.slot_name == "makan_siang")
    assert makan_siang.energi_target == pytest.approx(2000 * 0.30, abs=1.0)
