"""rekomendasi/urt_converter.py
==============================
Modul konversi berat makanan (gram) ke Ukuran Rumah Tangga (URT) ramah pasien.

Rujukan Ilmiah & Regulasi Baku:
1. Daftar Bahan Makanan Penukar (DBMP) — Ditjen Bina Gizi Masyarakat, Kemenkes RI & PERSAGI.
2. Buku Foto Makanan untuk Survei Konsumsi Gizi Individu — Badan Litbangkes Kemenkes RI (2014).
3. Pedoman Pelayanan Gizi Pada Diabetes Melitus — Kemenkes RI.

Format Output:
- portion_urt: Satuan visual URT (mis. '1 centong', '1½ mangkuk', '1 potong sedang', '1 butir').
- portion_display: Gabungan URT dengan keterangan gram (mis. '1 centong (~100g)').
"""

import math
from typing import Tuple


def to_urt(nama_bahan: str, kategori_menu: str | None, gram: float) -> Tuple[str, str]:
    """Mengonversi gramasi bahan ke URT resmi Kemenkes dan format tampilan.

    Parameters
    ----------
    nama_bahan : str
        Nama bahan makanan (mis. "Nasi beras merah", "Telur ayam dadar").
    kategori_menu : str | None
        Kategori menu ("makanan_pokok", "sumber_protein", "sayur", "buah", "camilan").
    gram : float
        Porsi terhitung dalam satuan gram.

    Returns
    -------
    Tuple[str, str]
        (portion_urt, portion_display)
        Contoh: ("1 centong", "1 centong (~100g)")
    """
    nama_lower = (nama_bahan or "").lower()
    kat = (kategori_menu or "").lower()
    g = float(gram) if gram else 100.0

    urt_text = _hitung_urt(nama_lower, kat, g)
    gram_bulat = int(round(g))
    display_text = f"{urt_text} (~{gram_bulat}g)"

    return urt_text, display_text


def _hitung_urt(nama: str, kat: str, g: float) -> str:
    # -------------------------------------------------------------------------
    # 1. MAKANAN POKOK (DBMP Golongan I)
    # -------------------------------------------------------------------------
    if kat == "makanan_pokok":
        # Nasi (putih, merah, tim, jagung, dll.) — Basis 100g = 1 centong rice cooker
        if "nasi" in nama:
            ratio = g / 100.0
            return _format_centong(ratio)

        # Kentang — Basis 105g = 1 biji sedang (DBMP 210g = 2 biji)
        if "kentang" in nama:
            ratio = g / 105.0
            if ratio <= 1.25:
                return "1 biji sedang"
            return f"{_round_fraction(ratio)} biji sedang"

        # Singkong / Ubi jalar — Basis 120g = 1 potong sedang
        if any(w in nama for w in ("singkong", "ubi", "ketela")):
            ratio = g / 120.0
            if ratio < 0.65:
                return "½ potong sedang"
            if ratio <= 1.25:
                return "1 potong sedang"
            return f"{_round_fraction(ratio)} potong sedang"

        # Roti tawar / gandum — Basis 35g = 1 lembar (DBMP 70g = 2 iris)
        if "roti" in nama:
            lembar = max(1, int(round(g / 35.0)))
            return f"{lembar} lembar"

        # Mie, bihun, makaroni, misoa, spaghetti — Basis 100g matang = 1 mangkuk kecil
        if any(w in nama for w in ("bihun", "mie", "mi ", "makaroni", "misoa", "spaghetti")):
            ratio = g / 100.0
            if ratio <= 1.25:
                return "1 mangkuk kecil"
            return f"{_round_fraction(ratio)} mangkuk kecil"

        # Jagung rebus / pipil — Basis 100g = 1 buah sedang
        if "jagung" in nama:
            return "1 buah sedang"

        # Default Makanan Pokok
        ratio = g / 100.0
        if ratio <= 1.25:
            return "1 porsi sedang"
        return f"{_round_fraction(ratio)} porsi"

    # -------------------------------------------------------------------------
    # 2. SUMBER PROTEIN (DBMP Golongan II Hewani & Golongan III Nabati)
    # -------------------------------------------------------------------------
    if kat == "sumber_protein":
        # Telur ayam / bebek — Basis 55g = 1 butir
        if "telur" in nama:
            butir = max(1, int(round(g / 55.0)))
            return f"{butir} butir"

        # Tempe kedelai — Basis 25g = 1 potong sedang (DBMP 50g = 2 potong)
        if "tempe" in nama:
            ptg = max(1, int(round(g / 25.0)))
            return f"{ptg} potong sedang"

        # Tahu — Basis 50g = 1 potong sedang (DBMP 100g = 2 potong sedang)
        if "tahu" in nama:
            ptg = max(1, int(round(g / 50.0)))
            return f"{ptg} potong sedang"

        # Kacang-kacangan rebus — Basis 15g = 1 sendok makan (sdm)
        if "kacang" in nama:
            sdm = max(1, int(round(g / 15.0)))
            return f"{sdm} sdm"

        # Udang — Basis 35g = 5 ekor sedang
        if "udang" in nama:
            ekor = max(3, int(round(g / 7.0)))
            return f"{ekor} ekor sedang"

        # Ikan (kembung, lele, bandeng, mas, patin, tongkol, dll.)
        if any(w in nama for w in ("ikan", "kembung", "lele", "bandeng", "mujair", "patin", "tongkol", "teri")):
            ratio = g / 50.0
            if ratio <= 1.25:
                return "1 potong sedang"
            return f"{_round_fraction(ratio)} potong sedang"

        # Daging ayam / unggas
        if "ayam" in nama:
            ratio = g / 50.0
            if ratio <= 1.25:
                return "1 potong sedang"
            return f"{_round_fraction(ratio)} potong sedang"

        # Daging sapi / olahan daging (rendang, rawon, semur, sop daging)
        if any(w in nama for w in ("daging", "sapi", "rendang", "rawon", "sop", "soto", "kalio", "empal")):
            ratio = g / 50.0
            if ratio <= 1.25:
                return "1 potong sedang"
            return f"{_round_fraction(ratio)} potong sedang"

        # Default Protein
        return "1 potong sedang"

    # -------------------------------------------------------------------------
    # 3. SAYURAN (DBMP Golongan IV)
    # Standar GlucoMenu = 150g (1.5x DBMP 100g) agar target serat Kemenkes tercapai
    # -------------------------------------------------------------------------
    if kat == "sayur":
        ratio = g / 100.0
        if ratio < 0.75:
            return "½ mangkuk"
        if ratio <= 1.25:
            return "1 mangkuk"
        if ratio <= 1.75:
            return "1½ mangkuk"
        return f"{_round_fraction(ratio)} mangkuk"

    # -------------------------------------------------------------------------
    # 4. BUAH-BUAHAN (DBMP Golongan V)
    # Standar GlucoMenu = 100g
    # -------------------------------------------------------------------------
    if kat == "buah":
        # Buah potong besar (pepaya, semangka, melon)
        if any(w in nama for w in ("pepaya", "semangka", "melon")):
            return "1 potong sedang"

        # Buah satuan bulat (pisang, apel, jeruk, belimbing, jambu, alpukat, naga, salak, pir)
        ratio = g / 100.0
        if ratio <= 1.3:
            return "1 buah sedang"
        return f"{_round_fraction(ratio)} buah sedang"

    # -------------------------------------------------------------------------
    # 5. CAMILAN
    # -------------------------------------------------------------------------
    if kat == "camilan":
        if any(w in nama for w in ("biskuit", "krekers")):
            keping = max(1, int(round(g / 10.0)))
            return f"{keping} keping"
        if any(w in nama for w in ("keripik", "rempeyek", "kerupuk")):
            keping = max(2, int(round(g / 10.0)))
            return f"{keping} keping"
        if any(w in nama for w in ("getuk", "pastel", "pempek", "bakwan")):
            return "1 buah"
        return "1 porsi sedang"

    # Fallback umum
    return "1 porsi"


def _format_centong(ratio: float) -> str:
    """Format kelipatan centong rice cooker."""
    if ratio < 0.65:
        return "½ centong"
    if ratio <= 1.25:
        return "1 centong"
    if ratio <= 1.75:
        return "1½ centong"
    if ratio <= 2.25:
        return "2 centong"
    return f"{_round_fraction(ratio)} centong"


def _round_fraction(val: float) -> str:
    """Membulatkan nilai desimal ke fraksi manusia (mis. 1, 1½, 2, 2½)."""
    half_units = int(round(val * 2))
    whole = half_units // 2
    rem = half_units % 2

    if rem == 0:
        return str(max(1, whole))
    if whole == 0:
        return "½"
    return f"{whole}½"

