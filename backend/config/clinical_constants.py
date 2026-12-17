"""
clinical_constants.py
=====================
Satu-satunya sumber konstanta klinis GlucoMenu (NFR-07).
Semua konstanta bersumber pada PNPK Tatalaksana DMT2 Dewasa
(Kepmenkes HK.01.07/MENKES/302/2026).

JANGAN mengubah nilai tanpa konfirmasi eksplisit dari pemilik produk.
Rujukan: prd.md § 5, FR-04, FR-05, FR-06, FR-08, FR-09.
"""

# ---------------------------------------------------------------------------
# Distribusi Energi per Slot — FR-05 (5 slot, FIX — OQ-1)
# ---------------------------------------------------------------------------
SLOT_DISTRIBUTION: dict[str, float] = {
    "sarapan":      0.20,
    "camilan_pagi": 0.10,
    "makan_siang":  0.30,
    "camilan_sore": 0.15,
    "makan_malam":  0.25,
}
assert abs(sum(SLOT_DISTRIBUTION.values()) - 1.0) < 1e-9, \
    "SLOT_DISTRIBUTION harus berjumlah 1.0"

# Urutan slot untuk tampilan & iterasi konsisten
SLOT_ORDER: list[str] = [
    "sarapan",
    "camilan_pagi",
    "makan_siang",
    "camilan_sore",
    "makan_malam",
]

# ---------------------------------------------------------------------------
# Persentase Makronutrien — FR-04 (OQ-5: 60/15/25 sesuai PNPK)
# ---------------------------------------------------------------------------
P_KH: float = 0.60   # Karbohidrat 60%
P_P:  float = 0.15   # Protein     15%
P_L:  float = 0.25   # Lemak       25%
assert abs(P_KH + P_P + P_L - 1.0) < 1e-9, "P_KH + P_P + P_L harus 1.0"

# ---------------------------------------------------------------------------
# Faktor Aktivitas — FR-04 (PNPK)
# ---------------------------------------------------------------------------
ACTIVITY_FACTOR: dict[str, float] = {
    "ringan": 1.3,
    "sedang": 1.5,
    "berat":  1.7,
}

# ---------------------------------------------------------------------------
# Konstanta BBI (Broca modifikasi) — FR-04
# TB threshold untuk rumus 90% × (TB − 100)
# ---------------------------------------------------------------------------
BBI_THRESHOLD_LAKI: int   = 160   # cm
BBI_THRESHOLD_PEREMPUAN: int = 150  # cm

# ---------------------------------------------------------------------------
# Klasifikasi IMT — FR-04 (kriteria Asia dewasa)
# ---------------------------------------------------------------------------
IMT_KATEGORI: list[tuple[float, str]] = [
    (18.5,  "Kurang"),
    (23.0,  "Normal"),
    (25.0,  "Berat badan lebih"),
    (30.0,  "Obesitas I"),
    (float("inf"), "Obesitas II"),
]
# Batas status BB vs BBI (±10% BBI)
BB_STATUS_NORMAL_RANGE: float = 0.10

# ---------------------------------------------------------------------------
# Guard KH minimum — FR-04
# ---------------------------------------------------------------------------
MIN_KH_GRAM: int = 130  # g/hari

# ---------------------------------------------------------------------------
# Target Serat — FR-04
# ---------------------------------------------------------------------------
TARGET_SERAT_MIN_GRAM: int = 20   # g/hari
TARGET_SERAT_MAX_GRAM: int = 35   # g/hari
SERAT_PER_1000_KKAL:   int = 14   # g/1000 kkal (titik acuan PNPK)

# ---------------------------------------------------------------------------
# Porsi Default — FR-06 (OQ-6)
# Basis TKPI: nilai gizi dihitung per 100 g bahan; porsi_default_gram = 100
# UI mengonversi angka ini ke label kualitatif di M3 (jangan tampilkan gram ke user)
# ---------------------------------------------------------------------------
PORSI_DEFAULT_GRAM: int = 100

# ---------------------------------------------------------------------------
# Struktur Kombinasi per Slot — FR-08
# ---------------------------------------------------------------------------
SLOT_STRUKTUR: dict[str, list[str]] = {
    "sarapan":      ["makanan_pokok", "sumber_protein", "sayur_atau_buah"],
    "camilan_pagi": ["buah_atau_camilan"],
    "makan_siang":  ["makanan_pokok", "sumber_protein", "sayur", "buah"],
    "camilan_sore": ["buah_atau_camilan"],
    "makan_malam":  ["makanan_pokok", "sumber_protein", "sayur"],
}

# ---------------------------------------------------------------------------
# Jumlah kandidat per kategori per slot — FR-08
# ---------------------------------------------------------------------------
N_KANDIDAT: int = 10

# ---------------------------------------------------------------------------
# Bobot Soft Constraint — FR-09 (PNPK / kesepakatan produk)
# ---------------------------------------------------------------------------
WEIGHT_ENERGI:  float = 0.60
WEIGHT_SERAT:   float = 0.25
WEIGHT_VARIASI: float = 0.15
assert abs(WEIGHT_ENERGI + WEIGHT_SERAT + WEIGHT_VARIASI - 1.0) < 1e-9, \
    "Bobot soft constraint harus berjumlah 1.0"

# ---------------------------------------------------------------------------
# Tag filter — FR-06, FR-07
# ---------------------------------------------------------------------------
# 5 tag hard constraint yang wajib dieliminasi (OQ-2)
VALID_TAGS: frozenset[str] = frozenset({
    "tepung_olahan",
    "gula_manis",
    "hewani_olahan",
    "gorengan",
    "bumbu_tinggi_lemak_natrium",
    "tidak_dibatasi",   # nilai default jika tidak masuk kategori manapun
})

# Tag yang harus dieliminasi (semua kecuali tidak_dibatasi)
HARD_CONSTRAINT_TAGS: frozenset[str] = VALID_TAGS - {"tidak_dibatasi"}

# Tag lama dari tag_filter.csv yang diubah ke tidak_dibatasi (OQ-2: buah_tinggi_gula
# belum diaktifkan — baru dipertimbangkan sebagai tag ke-6 setelah testing)
TAG_REMAP: dict[str, str] = {
    "buah_tinggi_gula": "tidak_dibatasi",
}

# ---------------------------------------------------------------------------
# Mapping kategori_menu lama → 5 kategori FR-06
# (kolom kategori_menu di tkpi_2017.csv menggunakan penamaan lama)
# ---------------------------------------------------------------------------
KATEGORI_MENU_MAP: dict[str, str | None] = {
    "makanan_pokok": "makanan_pokok",
    "lauk_hewani":   "sumber_protein",
    "lauk_nabati":   "sumber_protein",
    "sayur":         "sayur",
    "buah":          "buah",
    "camilan":       "camilan",
    "bumbu":         None,   # tidak masuk kandidat menu
    "minuman":       None,   # tidak masuk kandidat menu
}

# Nilai kategori_menu yang valid di DB
VALID_KATEGORI_MENU: frozenset[str] = frozenset({
    "makanan_pokok",
    "sumber_protein",
    "sayur",
    "buah",
})

# ---------------------------------------------------------------------------
# Konstanta Porsi Dinamis (Dynamic Portion Scaling)
# ---------------------------------------------------------------------------
# Porsi baku (fixed) untuk memastikan serat wajar
FIXED_PORTION_SAYUR: float = 150.0  # gram
FIXED_PORTION_BUAH: float = 100.0   # gram

# Batas (min/max) untuk menghindari porsi tak masuk akal (gram)
MIN_PORTION_POKOK: float = 50.0
MAX_PORTION_POKOK: float = 250.0

MIN_PORTION_PROTEIN: float = 40.0
MAX_PORTION_PROTEIN: float = 150.0

MIN_PORTION_CAMILAN: float = 30.0
MAX_PORTION_CAMILAN: float = 150.0
