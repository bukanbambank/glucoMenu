"""
preprocess_tkpi.py
==================
Script preprocessing TKPI (M1) — dijalankan SEKALI oleh pengembang.

Input:
  backend/data/raw/tkpi_2017.csv    — data gizi TKPI 2017 (sumber kebenaran nilai gizi)
  backend/data/raw/tag_filter.csv   — tag filter yang sudah dikurasi manual

Output:
  backend/data/glucomenu.db         — SQLite database siap pakai
  backend/data/tkpi_labeled.csv     — CSV hasil preprocessing (untuk audit & NFR-06)

Cara pakai:
  cd c:\\github\\glucoMenu
  python backend/data/preprocess_tkpi.py

Atau dengan path kustom:
  python backend/data/preprocess_tkpi.py \\
      --tkpi  backend/data/raw/tkpi_2017.csv \\
      --tags  backend/data/raw/tag_filter.csv \\
      --db    backend/data/glucomenu.db \\
      --out   backend/data/tkpi_labeled.csv

Aturan yang diterapkan (FR-06, FR-07, OQ-1—OQ-8):
  - tag_filter diambil dari tag_filter.csv (join Kode_Bahan), bukan keyword matching
  - buah_tinggi_gula → tidak_dibatasi (OQ-2: belum diaktifkan sebagai hard constraint)
  - Pemisah tag | → , (standarisasi)
  - kategori_menu lama → 5 kategori FR-06 (lihat KATEGORI_MENU_MAP)
  - bumbu / minuman → NULL, is_complete = False
  - porsi_default_gram = 100 untuk semua baris (basis TKPI per 100 g)
  - Nilai gizi TKPI TIDAK dimodifikasi (AC FR-06)
  - Token tag tidak dikenal → log WARNING + diabaikan

Keputusan yang SUDAH FINAL (jangan ubah tanpa konfirmasi pemilik produk):
  Lihat backend/config/clinical_constants.py dan AGENTS.md § 7.
"""

import argparse
import csv
import logging
import sqlite3
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Konfigurasi logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Impor konstanta klinis (NFR-07: satu sumber kebenaran)
# ---------------------------------------------------------------------------
# Tambahkan root project ke sys.path agar impor bekerja dari mana saja
_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT))

from backend.config.clinical_constants import (  # noqa: E402
    VALID_TAGS,
    TAG_REMAP,
    KATEGORI_MENU_MAP,
    PORSI_DEFAULT_GRAM,
)

# ---------------------------------------------------------------------------
# Path default
# ---------------------------------------------------------------------------
_DATA_DIR  = Path(__file__).resolve().parent
_RAW_DIR   = _DATA_DIR / "raw"
DEFAULT_TKPI_PATH = _RAW_DIR  / "tkpi_2017.csv"
DEFAULT_TAGS_PATH = _RAW_DIR  / "tag_filter.csv"
DEFAULT_DB_PATH   = _DATA_DIR / "glucomenu.db"
DEFAULT_OUT_PATH  = _DATA_DIR / "tkpi_labeled.csv"

# ---------------------------------------------------------------------------
# Kolom wajib di tkpi_2017.csv
# ---------------------------------------------------------------------------
TKPI_REQUIRED_COLS = {
    "Kode_Bahan", "Nama_Bahan", "Kelompok_Pangan", "Jenis_Pangan",
    "Energi(Kal)", "Protein(g)", "Lemak(g)", "KH(g)", "Serat(g)", "Natrium(g)",
    "kategori_menu",
}

# ---------------------------------------------------------------------------
# Helper: parse nilai float dengan toleransi kosong
# ---------------------------------------------------------------------------
def _to_float(val: str) -> float | None:
    """Konversi string ke float; kembalikan None jika kosong atau tidak valid."""
    v = val.strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Helper: proses tag_filter_keslan → string koma-separated yang valid
# ---------------------------------------------------------------------------
def _process_tag(raw_tag: str) -> tuple[str, list[str]]:
    """
    Proses nilai tag_filter_keslan dari tag_filter.csv.

    Aturan:
    1. Pisah berdasarkan '|'
    2. Terapkan TAG_REMAP (buah_tinggi_gula → tidak_dibatasi)
    3. Validasi: hanya token dalam VALID_TAGS yang diizinkan; yang lain → WARNING
    4. Jika hasil kosong atau hanya tidak_dibatasi → kembalikan "tidak_dibatasi"
    5. Jika ada tag dibatasi → gabung dengan koma (tidak menyertakan tidak_dibatasi)

    Mengembalikan (tag_string, warnings_list)
    """
    tokens = [t.strip() for t in raw_tag.split("|") if t.strip()]
    warnings: list[str] = []
    processed: list[str] = []

    for token in tokens:
        # Terapkan remap
        remapped = TAG_REMAP.get(token, token)
        if remapped != token:
            log.debug("TAG_REMAP: '%s' → '%s'", token, remapped)

        if remapped not in VALID_TAGS:
            warnings.append(f"Token tag tidak dikenal diabaikan: '{token}'")
            continue
        processed.append(remapped)

    # Hilangkan duplikat sambil pertahankan urutan
    seen: set[str] = set()
    deduped: list[str] = []
    for t in processed:
        if t not in seen:
            seen.add(t)
            deduped.append(t)

    # Jika hanya tidak_dibatasi atau kosong → normalkan
    active = [t for t in deduped if t != "tidak_dibatasi"]
    if not active:
        return "tidak_dibatasi", warnings
    return ",".join(active), warnings


# ---------------------------------------------------------------------------
# Langkah 1: Muat tag_filter.csv → dict Kode_Bahan → tag_string
# ---------------------------------------------------------------------------
def load_tag_map(tags_path: Path) -> dict[str, str]:
    """Muat tag_filter.csv dan kembalikan {Kode_Bahan: tag_string}."""
    tag_map: dict[str, str] = {}
    warning_count = 0

    with tags_path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for i, row in enumerate(reader, start=2):  # baris 1 = header
            kode = row.get("Kode_Bahan", "").strip()
            raw  = row.get("tag_filter_keslan", "").strip()
            if not kode:
                log.warning("Baris %d tag_filter.csv: Kode_Bahan kosong, dilewati", i)
                continue
            tag_str, warns = _process_tag(raw)
            for w in warns:
                log.warning("Kode %s baris %d: %s", kode, i, w)
                warning_count += 1
            tag_map[kode] = tag_str

    log.info("Dimuat %d tag dari %s (%d warning)", len(tag_map), tags_path.name, warning_count)
    return tag_map


# ---------------------------------------------------------------------------
# Langkah 2: Proses tkpi_2017.csv + join tag → daftar baris output
# ---------------------------------------------------------------------------
def process_tkpi(tkpi_path: Path, tag_map: dict[str, str]) -> list[dict]:
    """
    Baca tkpi_2017.csv, join dengan tag_map, terapkan mapping kategori_menu,
    dan kembalikan daftar dict siap dimasukkan ke DB/CSV.
    """
    rows_out: list[dict] = []
    stats = {
        "total": 0,
        "incomplete": 0,
        "kategori_null": 0,
        "no_tag_match": 0,
    }

    with tkpi_path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")

        # Validasi kolom wajib
        missing_cols = TKPI_REQUIRED_COLS - set(reader.fieldnames or [])
        if missing_cols:
            log.error("Kolom wajib tidak ditemukan di %s: %s", tkpi_path.name, missing_cols)
            sys.exit(1)

        for i, row in enumerate(reader, start=2):
            stats["total"] += 1
            kode = row["Kode_Bahan"].strip()

            # --- Nilai gizi (TIDAK dimodifikasi, hanya dikonversi tipe) ---
            energi   = _to_float(row["Energi(Kal)"])
            protein  = _to_float(row["Protein(g)"])
            lemak    = _to_float(row["Lemak(g)"])
            kh       = _to_float(row["KH(g)"])
            serat    = _to_float(row["Serat(g)"])
            # Natrium di TKPI dalam satuan g/100g → konversi ke mg/100g
            natrium_g   = _to_float(row["Natrium(g)"])
            natrium_mg  = round(natrium_g * 1000, 4) if natrium_g is not None else None

            # --- is_complete ---
            # Baris tidak lengkap jika salah satu nilai gizi utama 0 / None
            gizi_utama = [energi, protein, lemak, kh]
            is_complete = all(v is not None and v > 0 for v in gizi_utama)

            # --- kategori_menu: mapping dari nilai lama → 5 kategori FR-06 ---
            kategori_lama = row.get("kategori_menu", "").strip().lower()
            kategori_baru = KATEGORI_MENU_MAP.get(kategori_lama)  # None jika tidak dikenal

            if kategori_lama in ("bumbu", "minuman"):
                # Sengaja dikecualikan dari kandidat menu
                is_complete = False
                stats["kategori_null"] += 1
            elif kategori_baru is None and kategori_lama:
                log.warning(
                    "Kode %s baris %d: kategori_menu '%s' tidak dikenal → NULL",
                    kode, i, kategori_lama,
                )
                is_complete = False
                stats["kategori_null"] += 1
            elif kategori_baru in ("makanan_pokok", "sumber_protein") and "tunggal" in row.get("Jenis_Pangan", "").strip().lower():
                # Kecualikan bahan mentah/tunggal untuk makanan pokok & sumber protein
                is_complete = False
                stats["incomplete"] += 1

            if not is_complete:
                stats["incomplete"] += 1

            # --- tag_filter: dari tag_map (join Kode_Bahan) ---
            tag_str = tag_map.get(kode)
            if tag_str is None:
                log.warning(
                    "Kode %s baris %d: tidak ditemukan di tag_filter.csv → tidak_dibatasi",
                    kode, i,
                )
                tag_str = "tidak_dibatasi"
                stats["no_tag_match"] += 1

            rows_out.append({
                "kode_bahan":        kode,
                "nama_bahan":        row["Nama_Bahan"].strip(),
                "kelompok_pangan":   row["Kelompok_Pangan"].strip(),
                "jenis_pangan":      row["Jenis_Pangan"].strip(),
                "energi_kkal":       energi,
                "protein_g":         protein,
                "lemak_g":           lemak,
                "karbohidrat_g":     kh,
                "serat_g":           serat,
                "natrium_mg":        natrium_mg,
                "kategori_menu":     kategori_baru,
                "porsi_default_gram": PORSI_DEFAULT_GRAM,
                "tag_filter":        tag_str,
                "is_complete":       1 if is_complete else 0,
            })

    log.info(
        "Diproses %d baris | tidak_lengkap=%d | kategori_null=%d | kode_tidak_ada_di_tag=%d",
        stats["total"], stats["incomplete"], stats["kategori_null"], stats["no_tag_match"],
    )
    return rows_out


# ---------------------------------------------------------------------------
# Langkah 3: Ekspor ke SQLite
# ---------------------------------------------------------------------------
def export_to_sqlite(rows: list[dict], db_path: Path, schema_path: Path) -> None:
    """Buat/ganti tabel foods di SQLite menggunakan schema.sql."""
    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # Jalankan schema.sql
    ddl = schema_path.read_text(encoding="utf-8")
    cur.executescript(ddl)

    # Hapus data lama jika ada (idempoten)
    cur.execute("DELETE FROM foods")

    cur.executemany(
        """
        INSERT INTO foods (
            kode_bahan, nama_bahan, kelompok_pangan, jenis_pangan,
            energi_kkal, protein_g, lemak_g, karbohidrat_g, serat_g, natrium_mg,
            kategori_menu, porsi_default_gram, tag_filter, is_complete
        ) VALUES (
            :kode_bahan, :nama_bahan, :kelompok_pangan, :jenis_pangan,
            :energi_kkal, :protein_g, :lemak_g, :karbohidrat_g, :serat_g, :natrium_mg,
            :kategori_menu, :porsi_default_gram, :tag_filter, :is_complete
        )
        """,
        rows,
    )
    con.commit()

    # Log ringkasan
    n_total    = cur.execute("SELECT COUNT(*) FROM foods").fetchone()[0]
    n_complete = cur.execute("SELECT COUNT(*) FROM foods WHERE is_complete=1").fetchone()[0]
    n_per_kat  = cur.execute(
        "SELECT kategori_menu, COUNT(*) FROM foods GROUP BY kategori_menu ORDER BY 2 DESC"
    ).fetchall()
    n_per_tag  = cur.execute(
        "SELECT tag_filter, COUNT(*) FROM foods GROUP BY tag_filter ORDER BY 2 DESC"
    ).fetchall()

    con.close()

    log.info("SQLite: %d baris ditulis ke %s", n_total, db_path)
    log.info("  Lengkap (is_complete=1): %d | Tidak lengkap: %d", n_complete, n_total - n_complete)
    log.info("  Per kategori_menu:")
    for kat, cnt in n_per_kat:
        log.info("    %-20s : %d", str(kat), cnt)
    log.info("  Per tag_filter (top 10):")
    for tag, cnt in n_per_tag[:10]:
        log.info("    %-45s : %d", tag, cnt)


# ---------------------------------------------------------------------------
# Langkah 4: Ekspor ke CSV audit
# ---------------------------------------------------------------------------
def export_to_csv(rows: list[dict], out_path: Path) -> None:
    """Tulis hasil preprocessing ke CSV untuk audit & NFR-06."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else []

    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";")
        writer.writeheader()
        writer.writerows(rows)

    log.info("CSV audit: %d baris ditulis ke %s", len(rows), out_path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Preprocessing TKPI untuk GlucoMenu (M1 — FR-06)"
    )
    parser.add_argument("--tkpi", type=Path, default=DEFAULT_TKPI_PATH,
                        help="Path ke tkpi_2017.csv")
    parser.add_argument("--tags", type=Path, default=DEFAULT_TAGS_PATH,
                        help="Path ke tag_filter.csv")
    parser.add_argument("--db",   type=Path, default=DEFAULT_DB_PATH,
                        help="Path output SQLite (.db)")
    parser.add_argument("--out",  type=Path, default=DEFAULT_OUT_PATH,
                        help="Path output CSV audit")
    parser.add_argument("--schema", type=Path,
                        default=Path(__file__).resolve().parent / "schema.sql",
                        help="Path ke schema.sql")
    args = parser.parse_args()

    # Validasi file input ada
    for label, path in [("TKPI", args.tkpi), ("Tags", args.tags), ("Schema", args.schema)]:
        if not path.exists():
            log.error("%s tidak ditemukan: %s", label, path)
            sys.exit(1)

    log.info("=== GlucoMenu M1 — Preprocessing TKPI (FR-06) ===")
    log.info("Input TKPI  : %s", args.tkpi)
    log.info("Input Tags  : %s", args.tags)
    log.info("Output DB   : %s", args.db)
    log.info("Output CSV  : %s", args.out)

    tag_map = load_tag_map(args.tags)
    rows    = process_tkpi(args.tkpi, tag_map)
    export_to_sqlite(rows, args.db, args.schema)
    export_to_csv(rows, args.out)

    log.info("=== Selesai. Verifikasi dengan: python -m pytest backend/tests/test_preprocess.py -v ===")


if __name__ == "__main__":
    main()
