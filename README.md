# GlucoMenu

Purwarupa aplikasi mobile Android untuk rekomendasi menu makanan harian bagi penderita **Diabetes Melitus Tipe 2 (DMT2)** dewasa, berbasis pangan lokal Indonesia (**TKPI 2017**) dan pedoman resmi **PNPK Kemenkes RI**.

> **Disclaimer Edukatif:** Aplikasi ini bersifat edukatif dan mengacu pada pedoman Kemenkes RI. Bukan pengganti konsultasi dokter atau ahli gizi.

---

## Fitur Utama

- **Autentikasi & Profil Kesehatan:** Registrasi/login berbasis JWT, pencatatan data antropometri (jenis kelamin, usia, tinggi badan, berat badan, tingkat aktivitas).
- **Kalkulasi Kebutuhan Gizi Otomatis (PNPK Kemenkes):** Perhitungan IMT, BBI (Broca modifikasi), KEB (Harris-Benedict), energi harian, target makronutrien (60% KH / 15% Protein / 25% Lemak, guard KH min. 130 g/hari), target serat (20–35 g/hari), serta distribusi 5 slot waktu makan (Sarapan 20%, Camilan Pagi 10%, Makan Siang 30%, Camilan Sore 15%, Makan Malam 25%).
- **Rekomendasi Menu Harian:** Penyaringan ketat (*hard constraint*) terhadap 5 kategori pangan yang dibatasi Kemenkes, penyusunan kombinasi menu berbasis *Content-Based Filtering* (CBF) + *Menu Builder* dengan penyesuaian porsi & konversi ke Ukuran Rumah Tangga (URT).
- **Penjelasan & Ilustrasi AI (Fail-Safe):** Adapter Generative AI terpisah (`genai_adapter`) menggunakan Gemini API (penjelasan edukatif dengan guardrail) dan Replicate API / Flux 2 Pro (ilustrasi hidangan), lengkap dengan fallback otomatis berbasis aturan bila layanan AI tidak tersedia.
- **Riwayat & Kalkulator IMT:** Simpan riwayat rekomendasi harian, ganti menu per slot atau buat ulang semua, serta kalkulator IMT mandiri.

---

## Arsitektur & Tech Stack

| Komponen | Teknologi |
|---|---|
| Mobile App | Flutter (Dart) — Android |
| Backend API | Python 3.10+ & FastAPI |
| Database | SQLite (dibangun dari dataset TKPI) |
| Autentikasi | JWT (`python-jose`) + `bcrypt` |
| Generative AI | Gemini API (teks) & Replicate Flux 2 Pro (gambar) — opsional |

---

## Struktur Proyek

```text
glucoMenu/
├── backend/
│   ├── app/
│   │   ├── auth/            # Registrasi, login, JWT
│   │   ├── nutrisi/         # Profil kesehatan & kalkulasi gizi PNPK
│   │   ├── rekomendasi/     # CBF, menu builder, scoring, URT, riwayat
│   │   ├── genai_adapter/   # Adapter Gemini (teks) & Replicate (gambar)
│   │   └── utils/           # Utilitas waktu
│   ├── config/              # Konstanta klinis terpusat (PNPK)
│   ├── data/
│   │   ├── raw/             # Dataset mentah TKPI 2017 & tag filter Kemenkes
│   │   ├── schema.sql       # Skema SQLite
│   │   └── preprocess_tkpi.py
│   ├── tests/               # Unit test backend (pytest)
│   ├── .env.example         # Template variabel lingkungan
│   └── requirements.txt
├── mobile/                  # Aplikasi Flutter (Android)
│   ├── android/             # Konfigurasi proyek Android
│   ├── lib/                 # Kode sumber UI, provider & tema
│   └── test/                # Widget & accessibility tests
└── README.md
```

---

## Cara Menjalankan

### 1. Persiapan Backend

```bash
# 1. Buat & aktifkan virtual environment (disarankan)
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1

# 2. Pasang dependensi Python
pip install -r backend/requirements.txt

# 3. Salin file konfigurasi lingkungan dan isi nilainya
cp backend/.env.example backend/.env

# 4. Bangun database SQLite dari data mentah TKPI
python backend/data/preprocess_tkpi.py

# 5. Jalankan server FastAPI dari root proyek
uvicorn backend.app.main:app --port 8000 --reload
```

Dokumentasi interaktif API tersedia di `http://127.0.0.1:8000/docs`.

> **Catatan:** Jika `GEMINI_API_KEY` atau `REPLICATE_API_TOKEN` tidak diisi di `backend/.env`, sistem tetap berjalan normal menggunakan penjelasan template berbasis aturan dan tampilan fallback tanpa gambar AI.

### 2. Persiapan Mobile (Flutter Android)

```bash
# Jika menggunakan emulator Android / perangkat fisik via USB, teruskan port backend:
adb reverse tcp:8000 tcp:8000

# Masuk ke folder mobile dan jalankan aplikasi
cd mobile
flutter pub get
flutter run
```

---

## Pengujian

### Backend (`pytest`)

```bash
python -m pytest backend/tests -v
```

### Mobile (`flutter test` & `flutter analyze`)

```bash
cd mobile
flutter analyze
flutter test
```
