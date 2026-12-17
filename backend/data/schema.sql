-- schema.sql
-- Skema SQLite untuk GlucoMenu (purwarupa)
-- Acuan utama: Tabel 16–22 PRD (OQ-4); ERD mengikuti tabel ini jika ada konflik.
-- Rujukan PNPK: Kepmenkes HK.01.07/MENKES/302/2026
--
-- Jalankan sekali saat inisialisasi DB atau diimpor oleh preprocess_tkpi.py.
-- ============================================================================

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ============================================================================
-- Tabel: foods
-- Sumber data: TKPI 2017 + preprocessing M1
-- Nilai gizi adalah per 100 g bahan (basis standar TKPI).
-- ============================================================================
CREATE TABLE IF NOT EXISTS foods (
    food_id             INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Identitas bahan (dari TKPI, TIDAK dimodifikasi — AC FR-06)
    kode_bahan          TEXT UNIQUE,                -- mis. "AP001"
    nama_bahan          TEXT NOT NULL,              -- mis. "Nasi"
    kelompok_pangan     TEXT,                       -- mis. "Serealia"
    jenis_pangan        TEXT,                       -- mis. "Olahan/Produk"

    -- Nilai gizi per 100 g (dari TKPI, TIDAK dimodifikasi — AC FR-06)
    energi_kkal         REAL,                       -- kkal / 100 g
    protein_g           REAL,                       -- g    / 100 g
    lemak_g             REAL,                       -- g    / 100 g
    karbohidrat_g       REAL,                       -- g    / 100 g
    serat_g             REAL,                       -- g    / 100 g
    natrium_mg          REAL,                       -- mg   / 100 g (konversi dari g × 1000)

    -- Kolom tambahan preprocessing (FR-06)
    kategori_menu       TEXT CHECK(
                            kategori_menu IS NULL OR
                            kategori_menu IN (
                                'makanan_pokok',
                                'sumber_protein',
                                'sayur',
                                'buah',
                                'camilan'
                            )
                        ),
    -- porsi_default_gram: basis TKPI = 100 g; UI mapping ke label kualitatif di M3
    porsi_default_gram  INTEGER NOT NULL DEFAULT 100,

    -- tag_filter: string koma-separated dari 5 tag resmi (FR-07)
    -- Token valid: tepung_olahan | gula_manis | hewani_olahan |
    --              gorengan | bumbu_tinggi_lemak_natrium | tidak_dibatasi
    -- buah_tinggi_gula diubah ke tidak_dibatasi (OQ-2, belum diaktifkan)
    tag_filter          TEXT NOT NULL DEFAULT 'tidak_dibatasi',

    -- Kelengkapan data (energi/KH/protein/lemak tidak boleh 0/NULL)
    is_complete         INTEGER NOT NULL DEFAULT 1
                            CHECK(is_complete IN (0, 1))
);

-- Indeks untuk query filtering rekomendasi (FR-07)
CREATE INDEX IF NOT EXISTS idx_foods_kategori_menu ON foods(kategori_menu);
CREATE INDEX IF NOT EXISTS idx_foods_tag_filter    ON foods(tag_filter);
CREATE INDEX IF NOT EXISTS idx_foods_is_complete   ON foods(is_complete);
CREATE INDEX IF NOT EXISTS idx_foods_kode_bahan    ON foods(kode_bahan);

-- ============================================================================
-- Tabel: users (FR-01, FR-02)
-- ============================================================================
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    nama          TEXT    NOT NULL,
    email         TEXT    UNIQUE NOT NULL,
    password_hash TEXT    NOT NULL,   -- bcrypt hash (NFR-05)
    created_at    TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- ============================================================================
-- Tabel: user_profiles (1-1 dengan users, FR-03)
-- ============================================================================
CREATE TABLE IF NOT EXISTS user_profiles (
    profile_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL UNIQUE REFERENCES users(user_id) ON DELETE CASCADE,
    usia              INTEGER CHECK(usia BETWEEN 18 AND 100),
    jenis_kelamin     TEXT    CHECK(jenis_kelamin IN ('L','P')),
    berat_badan       REAL    CHECK(berat_badan BETWEEN 30 AND 200),
    tinggi_badan      REAL    CHECK(tinggi_badan BETWEEN 120 AND 220),
    tingkat_aktivitas TEXT    CHECK(tingkat_aktivitas IN ('ringan','sedang','berat')),
    updated_at        TEXT
);

-- ============================================================================
-- Tabel: nutrition_needs (1-N users; acuan Tabel 18 PRD — OQ-4)
-- Dibuat ulang setiap PUT /profile (FR-04)
-- ============================================================================
CREATE TABLE IF NOT EXISTS nutrition_needs (
    need_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id              INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    imt                  REAL,
    klasifikasi_imt      TEXT,
    bbi                  REAL,
    status_bb            TEXT    CHECK(status_bb IN ('kurus','normal','gemuk')),
    keb                  REAL,           -- kkal/hari (Harris-Benedict)
    energi_harian        REAL,           -- kkal/hari (Eh = KEB × FA)
    target_karbohidrat   REAL,           -- g/hari (setelah guard ≥130)
    kh_adjusted          INTEGER NOT NULL DEFAULT 0 CHECK(kh_adjusted IN (0,1)),
                                         -- 1 jika dinaikkan ke 130g
    target_protein       REAL,           -- g/hari
    target_lemak         REAL,           -- g/hari
    target_serat         REAL,           -- g/hari (20–35)
    created_at           TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_nutrition_needs_user ON nutrition_needs(user_id, created_at DESC);

-- ============================================================================
-- Tabel: recommendations (FR-10, FR-15)
-- ============================================================================
CREATE TABLE IF NOT EXISTS recommendations (
    rec_id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id                 INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    need_id                 INTEGER NOT NULL REFERENCES nutrition_needs(need_id),
    total_energi            REAL,
    total_karbohidrat       REAL,
    total_protein           REAL,
    total_lemak             REAL,
    total_serat             REAL,
    total_natrium           REAL,
    ai_explanation          TEXT,   -- NULL sampai M4; template teks di M2
    recommendation_status   TEXT    NOT NULL DEFAULT 'draft'
                                    CHECK(recommendation_status IN ('draft','saved')),
    created_at              TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
    saved_at                TEXT
);
CREATE INDEX IF NOT EXISTS idx_rec_user_status ON recommendations(user_id, recommendation_status, created_at DESC);

-- ============================================================================
-- Tabel: recommendation_slots (5 slot per recommendation — OQ-1 FIX)
-- ============================================================================
CREATE TABLE IF NOT EXISTS recommendation_slots (
    slot_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    rec_id           INTEGER NOT NULL REFERENCES recommendations(rec_id) ON DELETE CASCADE,
    slot_name        TEXT    NOT NULL
                             CHECK(slot_name IN ('sarapan','camilan_pagi','makan_siang',
                                                 'camilan_sore','makan_malam')),
    slot_energi      REAL,
    slot_karbohidrat REAL,
    slot_protein     REAL,
    slot_lemak       REAL,
    slot_serat       REAL,
    slot_natrium     REAL,
    slot_explanation TEXT,   -- template FR-14 fallback; diganti LLM di M4
    image_prompt     TEXT,
    slot_image_url   TEXT    -- NULL sampai M4
);
CREATE INDEX IF NOT EXISTS idx_slots_rec ON recommendation_slots(rec_id, slot_name);

-- ============================================================================
-- Tabel: recommendation_items (komponen per slot, FR-10)
-- ============================================================================
CREATE TABLE IF NOT EXISTS recommendation_items (
    item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_id      INTEGER NOT NULL REFERENCES recommendation_slots(slot_id) ON DELETE CASCADE,
    food_id      INTEGER NOT NULL REFERENCES foods(food_id),
    portion_gram REAL    NOT NULL DEFAULT 100,  -- basis TKPI per 100g (OQ-6)
    energi       REAL,
    karbohidrat  REAL,
    protein      REAL,
    lemak        REAL,
    serat        REAL,
    natrium      REAL
);
CREATE INDEX IF NOT EXISTS idx_items_slot ON recommendation_items(slot_id);
CREATE INDEX IF NOT EXISTS idx_items_food ON recommendation_items(food_id);

-- ============================================================================
-- Tabel: recommendation_logs — NFR-06 ketertelusuran keputusan
-- ============================================================================
CREATE TABLE IF NOT EXISTS recommendation_logs (
    log_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    rec_id        INTEGER NOT NULL REFERENCES recommendations(rec_id) ON DELETE CASCADE,
    slot_name     TEXT,
    candidate_log TEXT,   -- JSON: skor tiap kandidat + constraint yang diterapkan
    created_at    TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_logs_rec ON recommendation_logs(rec_id);
