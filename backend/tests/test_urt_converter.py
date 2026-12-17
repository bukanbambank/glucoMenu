"""Unit tests for URT converter (Ukuran Rumah Tangga)."""
import pytest
from backend.app.rekomendasi.urt_converter import to_urt


def test_urt_makanan_pokok():
    urt, display = to_urt("Nasi", "makanan_pokok", 100.0)
    assert urt == "1 centong"
    assert display == "1 centong (~100g)"

    urt, display = to_urt("Nasi beras merah", "makanan_pokok", 140.0)
    assert urt == "1½ centong"
    assert display == "1½ centong (~140g)"

    urt, display = to_urt("Kentang", "makanan_pokok", 105.0)
    assert "biji sedang" in urt
    assert "(~105g)" in display

    urt, display = to_urt("Roti tawar gandum", "makanan_pokok", 70.0)
    assert urt == "2 lembar"
    assert display == "2 lembar (~70g)"

    urt, display = to_urt("Bihun", "makanan_pokok", 100.0)
    assert "mangkuk kecil" in urt


def test_urt_sumber_protein():
    urt, display = to_urt("Telur ayam dadar", "sumber_protein", 55.0)
    assert urt == "1 butir"
    assert display == "1 butir (~55g)"

    urt, display = to_urt("Tempe kedelai murni", "sumber_protein", 50.0)
    assert urt == "2 potong sedang"
    assert display == "2 potong sedang (~50g)"

    urt, display = to_urt("Tahu putih", "sumber_protein", 50.0)
    assert urt == "1 potong sedang"
    assert display == "1 potong sedang (~50g)"

    urt, display = to_urt("Ikan kembung bakar", "sumber_protein", 50.0)
    assert "potong sedang" in urt

    urt, display = to_urt("Kacang hijau rebus", "sumber_protein", 30.0)
    assert "sdm" in urt


def test_urt_sayur():
    urt, display = to_urt("Sayur bayam bening", "sayur", 150.0)
    assert urt == "1½ mangkuk"
    assert display == "1½ mangkuk (~150g)"


def test_urt_buah():
    urt, display = to_urt("Pepaya", "buah", 100.0)
    assert "potong sedang" in urt
    assert "(~100g)" in display

    urt, display = to_urt("Pisang ambon", "buah", 100.0)
    assert "buah sedang" in urt
    assert "(~100g)" in display


def test_urt_camilan():
    urt, display = to_urt("Biskuit gandum", "camilan", 40.0)
    assert "keping" in urt

