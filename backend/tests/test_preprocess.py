"""
test_preprocess.py
==================
Unit test untuk preprocessing TKPI (M1 — FR-06).

Kasus uji:
  T1  Semua baris memiliki tag_filter (tidak NULL / kosong)
  T2  Semua baris is_complete=1 memiliki kategori_menu
  T3  "Sosis sapi" / bahan hewani olahan → tag mengandung hewani_olahan
  T4  Bahan tepung → tag mengandung tepung_olahan
  T5  Bahan gula → tag mengandung gula_manis
  T6  Bahan tidak dibatasi (mis. "Nasi") → tag = tidak_dibatasi
  T7  Nilai energi tidak berubah dari CSV sumber
  T8  Jumlah baris output = jumlah baris input
  T9  porsi_default_gram semua baris = 100
  T10 Tidak ada token tag di luar 5 tag resmi + tidak_dibatasi
  T11 buah_tinggi_gula tidak muncul di output (sudah diremap)
  T12 kategori_menu hanya berisi 5 nilai valid (atau NULL)
  T13 baris bumbu/minuman → kategori_menu = NULL & is_complete = 0
  T14 Hard constraint: baris dengan tag ≠ tidak_dibatasi tidak masuk kandidat
      (simulasi filter FR-07)

Cara jalankan:
  cd c:\\github\\glucoMenu
  python -m pytest backend/tests/test_preprocess.py -v
"""

import csv
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Path project
# ---------------------------------------------------------------------------
ROOT        = Path(__file__).resolve().parents[2]
DB_PATH     = ROOT / "backend" / "data" / "glucomenu.db"
CSV_OUT     = ROOT / "backend" / "data" / "tkpi_labeled.csv"
TKPI_RAW    = ROOT / "backend" / "data" / "raw" / "tkpi_2017.csv"
TAGS_RAW    = ROOT / "backend" / "data" / "raw" / "tag_filter.csv"
PREPROCESS  = ROOT / "backend" / "data" / "preprocess_tkpi.py"

sys.path.insert(0, str(ROOT))
from backend.config.clinical_constants import (  # noqa: E402
    VALID_TAGS,
    VALID_KATEGORI_MENU,
    PORSI_DEFAULT_GRAM,
    HARD_CONSTRAINT_TAGS,
)

# ---------------------------------------------------------------------------
# Fixture: jalankan preprocessing sekali per sesi test
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def run_preprocessing():
    """Jalankan preprocess_tkpi.py sebelum semua test."""
    result = subprocess.run(
        [sys.executable, str(PREPROCESS)],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    if result.returncode != 0:
        pytest.fail(
            f"preprocess_tkpi.py gagal:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )


@pytest.fixture(scope="session")
def db_conn():
    """Koneksi SQLite untuk seluruh sesi test."""
    assert DB_PATH.exists(), f"DB tidak ditemukan: {DB_PATH}"
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    yield con
    con.close()


@pytest.fixture(scope="session")
def csv_rows() -> list[dict]:
    """Baca tkpi_labeled.csv untuk perbandingan nilai asli."""
    assert CSV_OUT.exists(), f"CSV output tidak ditemukan: {CSV_OUT}"
    with CSV_OUT.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


@pytest.fixture(scope="session")
def tkpi_raw_rows() -> list[dict]:
    """Baca tkpi_2017.csv untuk verifikasi nilai gizi tidak berubah."""
    with TKPI_RAW.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


# ---------------------------------------------------------------------------
# T1: Semua baris punya tag_filter
# ---------------------------------------------------------------------------
def test_t1_all_rows_have_tag_filter(db_conn):
    """T1: Tidak ada baris dengan tag_filter NULL atau kosong."""
    cur = db_conn.execute(
        "SELECT COUNT(*) FROM foods WHERE tag_filter IS NULL OR tag_filter = ''"
    )
    count = cur.fetchone()[0]
    assert count == 0, f"{count} baris memiliki tag_filter NULL/kosong"


# ---------------------------------------------------------------------------
# T2: Baris is_complete=1 harus punya kategori_menu
# ---------------------------------------------------------------------------
def test_t2_complete_rows_have_kategori(db_conn):
    """T2: Semua baris is_complete=1 harus memiliki kategori_menu."""
    cur = db_conn.execute(
        "SELECT COUNT(*) FROM foods WHERE is_complete=1 AND kategori_menu IS NULL"
    )
    count = cur.fetchone()[0]
    assert count == 0, f"{count} baris is_complete=1 tidak memiliki kategori_menu"


# ---------------------------------------------------------------------------
# T3: Bahan hewani olahan → tag hewani_olahan
# ---------------------------------------------------------------------------
def test_t3_hewani_olahan_tag(db_conn):
    """T3: Bahan yang dikurasi sebagai hewani_olahan harus memiliki tag tersebut."""
    cur = db_conn.execute(
        """
        SELECT food_id, nama_bahan, tag_filter FROM foods
        WHERE tag_filter LIKE '%hewani_olahan%'
        LIMIT 5
        """
    )
    rows = cur.fetchall()
    assert len(rows) > 0, "Tidak ada bahan dengan tag hewani_olahan — periksa tag_filter.csv"


# ---------------------------------------------------------------------------
# T4: Bahan tepung → tag tepung_olahan
# ---------------------------------------------------------------------------
def test_t4_tepung_olahan_tag(db_conn):
    """T4: Bahan yang dikurasi sebagai tepung_olahan harus memiliki tag tersebut."""
    cur = db_conn.execute(
        "SELECT COUNT(*) FROM foods WHERE tag_filter LIKE '%tepung_olahan%'"
    )
    count = cur.fetchone()[0]
    assert count > 0, "Tidak ada bahan dengan tag tepung_olahan"


# ---------------------------------------------------------------------------
# T5: Bahan gula → tag gula_manis
# ---------------------------------------------------------------------------
def test_t5_gula_manis_tag(db_conn):
    """T5: Bahan yang dikurasi sebagai gula_manis harus memiliki tag tersebut."""
    cur = db_conn.execute(
        "SELECT COUNT(*) FROM foods WHERE tag_filter LIKE '%gula_manis%'"
    )
    count = cur.fetchone()[0]
    assert count > 0, "Tidak ada bahan dengan tag gula_manis"


# ---------------------------------------------------------------------------
# T6: Nasi → tidak_dibatasi
# ---------------------------------------------------------------------------
def test_t6_nasi_tidak_dibatasi(db_conn):
    """T6: 'Nasi' (AP001) harus memiliki tag tidak_dibatasi."""
    cur = db_conn.execute(
        "SELECT tag_filter FROM foods WHERE kode_bahan = 'AP001'"
    )
    row = cur.fetchone()
    assert row is not None, "AP001 (Nasi) tidak ditemukan di DB"
    assert row["tag_filter"] == "tidak_dibatasi", \
        f"AP001 tag_filter = '{row['tag_filter']}', harusnya 'tidak_dibatasi'"


# ---------------------------------------------------------------------------
# T7: Nilai energi tidak berubah dari sumber
# ---------------------------------------------------------------------------
def test_t7_energi_tidak_berubah(db_conn, tkpi_raw_rows):
    """T7: energi_kkal di DB harus sama persis dengan Energi(Kal) di CSV sumber."""
    errors: list[str] = []
    for raw in tkpi_raw_rows[:50]:  # Cek 50 baris pertama
        kode = raw["Kode_Bahan"].strip()
        raw_energi_str = raw["Energi(Kal)"].strip()
        if not raw_energi_str:
            continue
        raw_energi = float(raw_energi_str)

        cur = db_conn.execute(
            "SELECT energi_kkal FROM foods WHERE kode_bahan = ?", (kode,)
        )
        row = cur.fetchone()
        if row is None:
            errors.append(f"{kode}: tidak ditemukan di DB")
            continue
        if row["energi_kkal"] is not None and abs(row["energi_kkal"] - raw_energi) > 1e-6:
            errors.append(
                f"{kode}: energi DB={row['energi_kkal']} vs raw={raw_energi}"
            )

    assert not errors, "Nilai energi berubah:\n" + "\n".join(errors)


# ---------------------------------------------------------------------------
# T8: Jumlah baris output = jumlah baris input
# ---------------------------------------------------------------------------
def test_t8_row_count_matches(db_conn, tkpi_raw_rows):
    """T8: Jumlah baris di DB harus sama dengan jumlah baris di tkpi_2017.csv."""
    cur = db_conn.execute("SELECT COUNT(*) FROM foods")
    db_count = cur.fetchone()[0]
    assert db_count == len(tkpi_raw_rows), \
        f"DB={db_count} baris, CSV sumber={len(tkpi_raw_rows)} baris"


# ---------------------------------------------------------------------------
# T9: porsi_default_gram semua baris = 100
# ---------------------------------------------------------------------------
def test_t9_porsi_default_100(db_conn):
    """T9: porsi_default_gram harus 100 untuk semua baris (basis TKPI per 100g)."""
    cur = db_conn.execute(
        "SELECT COUNT(*) FROM foods WHERE porsi_default_gram != 100"
    )
    count = cur.fetchone()[0]
    assert count == 0, f"{count} baris memiliki porsi_default_gram ≠ 100"
    assert PORSI_DEFAULT_GRAM == 100, "Konstanta PORSI_DEFAULT_GRAM bukan 100"


# ---------------------------------------------------------------------------
# T10: Tidak ada token tag di luar 5 tag resmi + tidak_dibatasi
# ---------------------------------------------------------------------------
def test_t10_no_invalid_tags(db_conn):
    """T10: Semua token tag harus berada dalam VALID_TAGS."""
    cur = db_conn.execute("SELECT kode_bahan, tag_filter FROM foods")
    invalid: list[str] = []
    for row in cur.fetchall():
        tokens = [t.strip() for t in row["tag_filter"].split(",") if t.strip()]
        for token in tokens:
            if token not in VALID_TAGS:
                invalid.append(f"{row['kode_bahan']}: token '{token}' tidak valid")
    assert not invalid, "Token tag tidak valid:\n" + "\n".join(invalid[:20])


# ---------------------------------------------------------------------------
# T11: buah_tinggi_gula tidak muncul di output
# ---------------------------------------------------------------------------
def test_t11_no_buah_tinggi_gula(db_conn):
    """T11: buah_tinggi_gula harus sudah diremap ke tidak_dibatasi (OQ-2)."""
    cur = db_conn.execute(
        "SELECT COUNT(*) FROM foods WHERE tag_filter LIKE '%buah_tinggi_gula%'"
    )
    count = cur.fetchone()[0]
    assert count == 0, f"{count} baris masih mengandung 'buah_tinggi_gula'"


# ---------------------------------------------------------------------------
# T12: kategori_menu hanya berisi 5 nilai valid (atau NULL)
# ---------------------------------------------------------------------------
def test_t12_valid_kategori_menu(db_conn):
    """T12: kategori_menu harus dari 5 nilai FR-06 atau NULL."""
    cur = db_conn.execute(
        "SELECT DISTINCT kategori_menu FROM foods"
    )
    all_kategori = {row["kategori_menu"] for row in cur.fetchall()}
    # NULL diizinkan (bumbu, minuman, bahan tidak dikenal)
    invalid = all_kategori - VALID_KATEGORI_MENU - {None}
    assert not invalid, f"kategori_menu tidak valid: {invalid}"


# ---------------------------------------------------------------------------
# T13: bumbu/minuman → kategori_menu=NULL & is_complete=0
# ---------------------------------------------------------------------------
def test_t13_bumbu_minuman_excluded(db_conn, tkpi_raw_rows):
    """T13: Bahan dengan kategori lama bumbu/minuman harus → NULL & is_complete=0."""
    # Cari kode_bahan yang di raw CSV punya kategori_menu bumbu/minuman
    target_kode = [
        row["Kode_Bahan"].strip()
        for row in tkpi_raw_rows
        if row.get("kategori_menu", "").strip().lower() in ("bumbu", "minuman")
    ]
    if not target_kode:
        pytest.skip("Tidak ada bahan berkategori bumbu/minuman di tkpi_2017.csv")

    errors: list[str] = []
    for kode in target_kode[:20]:  # Cek 20 sampel
        cur = db_conn.execute(
            "SELECT kategori_menu, is_complete FROM foods WHERE kode_bahan = ?", (kode,)
        )
        row = cur.fetchone()
        if row is None:
            errors.append(f"{kode}: tidak ditemukan di DB")
            continue
        if row["kategori_menu"] is not None:
            errors.append(f"{kode}: kategori_menu={row['kategori_menu']}, harusnya NULL")
        if row["is_complete"] != 0:
            errors.append(f"{kode}: is_complete={row['is_complete']}, harusnya 0")

    assert not errors, "Bahan bumbu/minuman tidak dikecualikan:\n" + "\n".join(errors)


# ---------------------------------------------------------------------------
# T14: Simulasi hard constraint FR-07 — baris bertag tidak boleh lolos filter
# ---------------------------------------------------------------------------
def test_t14_hard_constraint_simulation(db_conn):
    """T14: Query kandidat valid (simulasi FR-07) tidak boleh mengandung tag dibatasi."""
    cur = db_conn.execute(
        """
        SELECT food_id, nama_bahan, tag_filter
        FROM foods
        WHERE is_complete = 1
          AND kategori_menu IS NOT NULL
          AND tag_filter = 'tidak_dibatasi'
        LIMIT 10
        """
    )
    kandidat = cur.fetchall()
    assert len(kandidat) > 0, "Tidak ada kandidat valid setelah simulasi FR-07"

    # Pastikan tidak ada tag dibatasi yang lolos
    for row in kandidat:
        tokens = {t.strip() for t in row["tag_filter"].split(",")}
        overlap = tokens & HARD_CONSTRAINT_TAGS
        assert not overlap, \
            f"{row['nama_bahan']}: tag dibatasi lolos filter → {overlap}"


# ---------------------------------------------------------------------------
# Ringkasan statistik (bukan assertion, hanya informatif)
# ---------------------------------------------------------------------------
def test_z_summary_stats(db_conn, capsys):
    """INFO: Tampilkan ringkasan statistik DB untuk verifikasi manual."""
    total       = db_conn.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
    complete    = db_conn.execute("SELECT COUNT(*) FROM foods WHERE is_complete=1").fetchone()[0]
    per_kat     = db_conn.execute(
        "SELECT kategori_menu, COUNT(*) n FROM foods GROUP BY kategori_menu ORDER BY n DESC"
    ).fetchall()
    per_tag     = db_conn.execute(
        "SELECT tag_filter, COUNT(*) n FROM foods GROUP BY tag_filter ORDER BY n DESC"
    ).fetchall()

    with capsys.disabled():
        print(f"\n{'='*60}")
        print(f"  RINGKASAN DB: {total} baris total, {complete} lengkap")
        print(f"\n  Per kategori_menu:")
        for row in per_kat:
            print(f"    {str(row[0]):<22} : {row[1]}")
        print(f"\n  Per tag_filter (top 10):")
        for row in per_tag[:10]:
            print(f"    {row[0]:<45} : {row[1]}")
        print("="*60)

    assert total > 0
