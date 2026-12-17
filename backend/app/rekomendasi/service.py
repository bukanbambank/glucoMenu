"""
rekomendasi/service.py — Orkestrator rekomendasi (FR-10, FR-11, FR-12, FR-15, FR-16).

Alur generate:
  1. Ambil nutrition_needs terbaru
  2. apply_hard_constraint()     → CandidatePool
  3. build_all_slots()           → kandidat kombinasi
  4. pilih_kombinasi_terbaik()   → 1 kombinasi per slot
  5. Hitung total harian
  6. Buat template penjelasan    (FR-14 fallback — M4 ganti ke LLM)
  7. Simpan ke DB                → draft
  8. Log kandidat                → NFR-06
"""
import sqlite3
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from ..utils.time_utils import get_now

from fastapi import HTTPException, status
from pydantic import ValidationError

from .schemas import (
    RecommendationResponse,
    RecommendationSlotOut,
    RecommendationItemOut,
    RecommendationListItem,
    RecommendationListResponse,
    SaveResponse,
)
from .cbf import apply_hard_constraint
from .menu_builder import build_all_slots, build_slot, SlotBuildError, scale_and_calc_combination
from .scoring import pilih_kombinasi_terbaik
from .urt_converter import to_urt
from ..genai_adapter.text import generate_slot_explanation
from ..genai_adapter.image import generate_slot_image
from ...config.clinical_constants import SLOT_ORDER, SLOT_DISTRIBUTION, N_KANDIDAT

log = logging.getLogger(__name__)

PER_PAGE = 10  # paginasi default FR-16

# ---------------------------------------------------------------------------
# Template penjelasan slot (FR-14 fallback — dipakai sampai M4)
# ---------------------------------------------------------------------------

def _buat_penjelasan_template(
    slot_name: str,
    items_nama: list[str],
    energi: float,
    e_slot_target: float,
    serat: float,
) -> str:
    """Template penjelasan berbasis aturan — NFR-04 fallback jika AI gagal."""
    persen_energi = round((energi / e_slot_target) * 100) if e_slot_target else 0
    komponen = ", ".join(items_nama)
    slot_label = {
        "sarapan": "Sarapan",
        "camilan_pagi": "Camilan Pagi",
        "makan_siang": "Makan Siang",
        "camilan_sore": "Camilan Sore",
        "makan_malam": "Makan Malam",
    }.get(slot_name, slot_name)
    return (
        f"Menu {slot_label}: {komponen}. "
        f"Energi {energi:.0f} kkal ({persen_energi}% target). "
        f"Serat {serat:.1f} g. "
        f"Lolos filter pangan Kemenkes RI (PNPK DMT2 2026)."
    )


def _buat_image_prompt(slot_name: str, items_nama: list[str]) -> str:
    komponen = " dan ".join(items_nama)
    return f"Foto makanan Indonesia: {komponen}, piring putih bersih, pencahayaan natural."


# ---------------------------------------------------------------------------
# Helper: ambil used_food_ids dari N rekomendasi terakhir
# ---------------------------------------------------------------------------

def _get_used_food_ids(db: sqlite3.Connection, user_id: int, limit: int = 3) -> set[int]:
    rows = db.execute(
        """
        SELECT ri.food_id FROM recommendation_items ri
        JOIN recommendation_slots rs ON ri.slot_id = rs.slot_id
        JOIN recommendations r ON rs.rec_id = r.rec_id
        WHERE r.user_id = ?
        ORDER BY r.created_at DESC
        LIMIT ?
        """,
        (user_id, limit * 5 * 5),  # estimasi maks item
    ).fetchall()
    return {r["food_id"] for r in rows}


# ---------------------------------------------------------------------------
# Generate rekomendasi (FR-10)
# ---------------------------------------------------------------------------

def generate_recommendation(db: sqlite3.Connection, user_id: int, current_used: set[int] = None) -> RecommendationResponse:
    # 1. Ambil data kebutuhan gizi terakhir
    need_row = db.execute(
        "SELECT * FROM nutrition_needs WHERE user_id=? ORDER BY created_at DESC LIMIT 1",
        (user_id,),
    ).fetchone()
    if not need_row:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profil belum lengkap. Silakan isi profil kesehatan terlebih dahulu.",
        )

    eh     = need_row["energi_harian"]
    serat  = need_row["target_serat"]
    need_id = need_row["need_id"]

    # 2. Hard constraint filtering (FR-07)
    pool = apply_hard_constraint(db)

    # 3. Kandidat variasi
    used_ids = _get_used_food_ids(db, user_id)
    if current_used:
        used_ids = used_ids.union(current_used)

    # 4. Build all slots
    all_candidates = build_all_slots(pool, used_ids, N_KANDIDAT)

    # 5. Pilih kombinasi terbaik per slot + log
    slots_out: list[RecommendationSlotOut] = []
    all_log_entries: list[dict] = []
    totals = {"energi": 0.0, "karbohidrat": 0.0, "protein": 0.0,
               "lemak": 0.0, "serat": 0.0, "natrium": 0.0}

    for slot_name in SLOT_ORDER:
        pct       = SLOT_DISTRIBUTION[slot_name]
        e_slot    = round(eh * pct, 2)
        serat_slot = round(serat * pct, 2)
        kandidat  = all_candidates.get(slot_name, [])

        if not kandidat:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Slot {slot_name}: tidak ada kandidat tersedia.",
            )

        best, logs = pilih_kombinasi_terbaik(kandidat, e_slot, serat_slot, used_ids, slot_name=slot_name)
        all_log_entries.append({"slot_name": slot_name, "candidates": logs})

        # Update used_ids secara dinamis agar slot berikutnya tidak menggunakan bahan yang sama (Opsi 1)
        for item in best.items:
            used_ids.add(item.food_id)

        gizi = {"energi": best.energi, "karbohidrat": best.karbohidrat,
                "protein": best.protein, "lemak": best.lemak,
                "serat": best.serat, "natrium": best.natrium}

        for k in totals:
            totals[k] += gizi[k]

        items_nama = [i.nama_bahan for i in best.items]
        penjelasan = _buat_penjelasan_template(slot_name, items_nama, best.energi, e_slot, best.serat)
        img_prompt = _buat_image_prompt(slot_name, items_nama)

        item_outs = []
        for item in best.items:
            urt, display = to_urt(item.nama_bahan, item.kategori_menu, item.assigned_portion_gram)
            item_outs.append(
                RecommendationItemOut(
                    food_id=item.food_id,
                    nama_bahan=item.nama_bahan,
                    kategori_menu=item.kategori_menu,
                    portion_gram=float(item.assigned_portion_gram),
                    portion_urt=urt,
                    portion_display=display,
                    energi=round(item.energi_kkal * item.assigned_portion_gram / 100, 2),
                    karbohidrat=round(item.karbohidrat_g * item.assigned_portion_gram / 100, 2),
                    protein=round(item.protein_g * item.assigned_portion_gram / 100, 2),
                    lemak=round(item.lemak_g * item.assigned_portion_gram / 100, 2),
                    serat=round(item.serat_g * item.assigned_portion_gram / 100, 2),
                    natrium=round(item.natrium_mg * item.assigned_portion_gram / 100, 2),
                )
            )

        slots_out.append(RecommendationSlotOut(
            slot_name=slot_name,
            slot_energi=round(best.energi, 2),
            slot_karbohidrat=round(best.karbohidrat, 2),
            slot_protein=round(best.protein, 2),
            slot_lemak=round(best.lemak, 2),
            slot_serat=round(best.serat, 2),
            slot_natrium=round(best.natrium, 2),
            slot_explanation="", # Placeholder for now
            items=item_outs,
        ))

    # GenAI: Eksekusi M4 secara paralel untuk 5 slot
    def process_genai_for_slot(idx, slot_out, e_slot):
        items_detail = [f"{it.nama_bahan} (Kategori: {it.kategori_menu.replace('_', ' ')})" for it in slot_out.items]
        # Text & Prompt
        penjelasan, image_prompt = generate_slot_explanation(
            slot_out.slot_name, items_detail, slot_out.slot_energi, e_slot, slot_out.slot_serat
        )
        # Image: Tidak generate otomatis di slot manapun (hanya saat pengguna tap on-demand)
        img_url = None
        
        return idx, penjelasan, img_url, image_prompt

    generated_prompts = {}

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = []
        for i, slot_out in enumerate(slots_out):
            pct = SLOT_DISTRIBUTION[slot_out.slot_name]
            e_slot = round(eh * pct, 2)
            futures.append(executor.submit(process_genai_for_slot, i, slot_out, e_slot))
            
        for future in futures:
            idx, penjelasan, img_url, image_prompt = future.result()
            generated_prompts[idx] = image_prompt
            # Update object
            slots_out[idx] = slots_out[idx].model_copy(update={
                "slot_explanation": penjelasan,
                "slot_image_url": img_url
            })

    # 6. Simpan recommendations
    now = get_now().strftime("%Y-%m-%d %H:%M:%S")
    cur = db.execute(
        """
        INSERT INTO recommendations
            (user_id, need_id, total_energi, total_karbohidrat, total_protein,
             total_lemak, total_serat, total_natrium, recommendation_status, created_at)
        VALUES (?,?,?,?,?,?,?,?,'draft',?)
        """,
        (user_id, need_id,
         round(totals["energi"], 2), round(totals["karbohidrat"], 2),
         round(totals["protein"], 2), round(totals["lemak"], 2),
         round(totals["serat"], 2), round(totals["natrium"], 2),
         now),
    )
    rec_id = cur.lastrowid

    # 7. Simpan slots & items
    for i, slot_out in enumerate(slots_out):
        slot_name = SLOT_ORDER[i]
        best_items = all_candidates[slot_name]
        slot_cur = db.execute(
            """
            INSERT INTO recommendation_slots
                (rec_id, slot_name, slot_energi, slot_karbohidrat, slot_protein,
                 slot_lemak, slot_serat, slot_natrium, slot_explanation, image_prompt, slot_image_url)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """,
            (rec_id, slot_name,
             slot_out.slot_energi, slot_out.slot_karbohidrat,
             slot_out.slot_protein, slot_out.slot_lemak,
             slot_out.slot_serat, slot_out.slot_natrium,
             slot_out.slot_explanation,
             generated_prompts.get(i, ""),
             getattr(slot_out, 'slot_image_url', None)),
        )
        slot_id = slot_cur.lastrowid
        slots_out[i] = slots_out[i].model_copy(update={"slot_id": slot_id})

        for item_out in slot_out.items:
            db.execute(
                """
                INSERT INTO recommendation_items
                    (slot_id, food_id, portion_gram, energi, karbohidrat,
                     protein, lemak, serat, natrium)
                VALUES (?,?,?,?,?,?,?,?,?)
                """,
                (slot_id, item_out.food_id, item_out.portion_gram,
                 item_out.energi, item_out.karbohidrat,
                 item_out.protein, item_out.lemak,
                 item_out.serat, item_out.natrium),
            )

    # 8. Simpan log NFR-06
    for log_entry in all_log_entries:
        db.execute(
            "INSERT INTO recommendation_logs (rec_id, slot_name, candidate_log) VALUES (?,?,?)",
            (rec_id, log_entry["slot_name"], json.dumps(log_entry["candidates"], ensure_ascii=False)),
        )

    log.info("Rekomendasi user=%d rec_id=%d total_energi=%.0f kkal", user_id, rec_id, totals["energi"])

    return RecommendationResponse(
        rec_id=rec_id,
        status="draft",
        total_energi=round(totals["energi"], 2),
        total_karbohidrat=round(totals["karbohidrat"], 2),
        total_protein=round(totals["protein"], 2),
        total_lemak=round(totals["lemak"], 2),
        total_serat=round(totals["serat"], 2),
        total_natrium=round(totals["natrium"], 2),
        slots=slots_out,
    )


# ---------------------------------------------------------------------------
# Regenerate satu slot (FR-11)
# ---------------------------------------------------------------------------

def regenerate_slot(
    db: sqlite3.Connection, rec_id: int, slot_name: str, user_id: int
) -> RecommendationSlotOut:
    _verify_ownership(db, rec_id, user_id)

    # Ambil kombinasi lama (excluded)
    slot_row = db.execute(
        "SELECT slot_id FROM recommendation_slots WHERE rec_id=? AND slot_name=?",
        (rec_id, slot_name),
    ).fetchone()
    if not slot_row:
        raise HTTPException(status_code=404, detail="Slot tidak ditemukan")

    old_food_ids = {
        r["food_id"] for r in db.execute(
            "SELECT food_id FROM recommendation_items WHERE slot_id=?",
            (slot_row["slot_id"],),
        ).fetchall()
    }
    excluded_combos = [frozenset(old_food_ids)]

    pool     = apply_hard_constraint(db)
    used_ids = _get_used_food_ids(db, user_id)

    need_row = db.execute(
        "SELECT * FROM nutrition_needs WHERE user_id=? ORDER BY created_at DESC LIMIT 1",
        (user_id,),
    ).fetchone()
    eh    = need_row["energi_harian"]
    serat = need_row["target_serat"]
    pct   = SLOT_DISTRIBUTION[slot_name]
    e_slot = round(eh * pct, 2)
    serat_slot = round(serat * pct, 2)

    new_combos = build_slot(slot_name, pool, used_ids, N_KANDIDAT, excluded_combos)
    best, logs = pilih_kombinasi_terbaik(new_combos, e_slot, serat_slot, used_ids, slot_name=slot_name)

    # Update DB
    db.execute("DELETE FROM recommendation_items WHERE slot_id=?", (slot_row["slot_id"],))
    items_detail = [f"{i.nama_bahan} (Kategori: {i.kategori_menu.replace('_', ' ')})" for i in best.items]
    
    # GenAI: Eksekusi M4 secara sinkron (karena hanya 1 slot)
    penjelasan, img_prompt = generate_slot_explanation(slot_name, items_detail, best.energi, e_slot, best.serat)
    img_url = None
    
    db.execute(
        """UPDATE recommendation_slots SET
           slot_energi=?, slot_karbohidrat=?, slot_protein=?, slot_lemak=?,
           slot_serat=?, slot_natrium=?, slot_explanation=?, slot_image_url=?, image_prompt=?
           WHERE slot_id=?""",
        (round(best.energi,2), round(best.karbohidrat,2), round(best.protein,2),
         round(best.lemak,2), round(best.serat,2), round(best.natrium,2),
         penjelasan, img_url, img_prompt, slot_row["slot_id"]),
    )
    for item in best.items:
        db.execute(
            """INSERT INTO recommendation_items
               (slot_id, food_id, portion_gram, energi, karbohidrat, protein, lemak, serat, natrium)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (slot_row["slot_id"], item.food_id, item.assigned_portion_gram,
             round(item.energi_kkal*item.assigned_portion_gram/100, 2),
             round(item.karbohidrat_g*item.assigned_portion_gram/100, 2),
             round(item.protein_g*item.assigned_portion_gram/100, 2),
             round(item.lemak_g*item.assigned_portion_gram/100, 2),
             round(item.serat_g*item.assigned_portion_gram/100, 2),
             round(item.natrium_mg*item.assigned_portion_gram/100, 2)),
        )

    # Update total recommendation
    _recalculate_totals(db, rec_id)

    # Log NFR-06
    db.execute(
        "INSERT INTO recommendation_logs (rec_id, slot_name, candidate_log) VALUES (?,?,?)",
        (rec_id, slot_name, json.dumps(logs, ensure_ascii=False)),
    )

    item_outs = []
    for item in best.items:
        urt, display = to_urt(item.nama_bahan, item.kategori_menu, item.assigned_portion_gram)
        item_outs.append(
            RecommendationItemOut(
                food_id=item.food_id,
                nama_bahan=item.nama_bahan,
                kategori_menu=item.kategori_menu,
                portion_gram=float(item.assigned_portion_gram),
                portion_urt=urt,
                portion_display=display,
                energi=round(item.energi_kkal * item.assigned_portion_gram / 100, 2),
                karbohidrat=round(item.karbohidrat_g * item.assigned_portion_gram / 100, 2),
                protein=round(item.protein_g * item.assigned_portion_gram / 100, 2),
                lemak=round(item.lemak_g * item.assigned_portion_gram / 100, 2),
                serat=round(item.serat_g * item.assigned_portion_gram / 100, 2),
                natrium=round(item.natrium_mg * item.assigned_portion_gram / 100, 2),
            )
        )
    return RecommendationSlotOut(
        slot_id=slot_row["slot_id"], slot_name=slot_name,
        slot_energi=round(best.energi,2), slot_karbohidrat=round(best.karbohidrat,2),
        slot_protein=round(best.protein,2), slot_lemak=round(best.lemak,2),
        slot_serat=round(best.serat,2), slot_natrium=round(best.natrium,2),
        slot_explanation=penjelasan, slot_image_url=img_url, items=item_outs,
    )


# ---------------------------------------------------------------------------
# Regenerate semua slot (FR-12)
# ---------------------------------------------------------------------------

def regenerate_all(db: sqlite3.Connection, rec_id: int, user_id: int) -> RecommendationResponse:
    _verify_ownership(db, rec_id, user_id)
    # Simpan used_ids dari rekomendasi SAAT INI agar skor variasi membedakan
    cur_slot_rows = db.execute(
        """SELECT ri.food_id FROM recommendation_items ri
           JOIN recommendation_slots rs ON ri.slot_id=rs.slot_id
           WHERE rs.rec_id=?""", (rec_id,),
    ).fetchall()
    current_used = {r["food_id"] for r in cur_slot_rows}

    # Hanya hapus draft lama (jika statusnya masih draft). 
    # JANGAN hapus jika statusnya saved, agar tidak jadi zombie di riwayat.
    db.execute("DELETE FROM recommendations WHERE rec_id=? AND recommendation_status='draft'", (rec_id,))
    
    return generate_recommendation(db, user_id, current_used)


# ---------------------------------------------------------------------------
# Simpan rekomendasi (FR-15)
# ---------------------------------------------------------------------------

def save_recommendation(db: sqlite3.Connection, rec_id: int, user_id: int) -> SaveResponse:
    _verify_ownership(db, rec_id, user_id)
    now = get_now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Ambil tanggal created_at dari rekomendasi ini
    row = db.execute("SELECT created_at FROM recommendations WHERE rec_id=?", (rec_id,)).fetchone()
    if row:
        created_date = row["created_at"].split(" ")[0]  # format YYYY-MM-DD
        
        # Hapus rekomendasi berstatus 'saved' milik user ini pada tanggal yang sama, selain rec_id ini
        db.execute(
            """DELETE FROM recommendations 
               WHERE user_id=? AND recommendation_status='saved' 
               AND date(created_at) = date(?) AND rec_id != ?""",
            (user_id, created_date, rec_id)
        )
        
    db.execute(
        "UPDATE recommendations SET recommendation_status='saved', saved_at=? WHERE rec_id=?",
        (now, rec_id),
    )
    return SaveResponse(rec_id=rec_id)


# ---------------------------------------------------------------------------
# Riwayat rekomendasi (FR-16)
# ---------------------------------------------------------------------------

def list_recommendations(
    db: sqlite3.Connection, user_id: int, page: int = 1
) -> RecommendationListResponse:
    offset = (page - 1) * PER_PAGE
    total = db.execute(
        "SELECT COUNT(*) FROM recommendations WHERE user_id=? AND recommendation_status='saved'",
        (user_id,),
    ).fetchone()[0]
    rows = db.execute(
        """SELECT rec_id, created_at, saved_at, total_energi, 
                  total_karbohidrat, total_protein, total_lemak, total_serat,
                  recommendation_status
           FROM recommendations
           WHERE user_id=? AND recommendation_status='saved'
           ORDER BY created_at DESC LIMIT ? OFFSET ?""",
        (user_id, PER_PAGE, offset),
    ).fetchall()

    items = []
    for row in rows:
        slots = db.execute(
            "SELECT slot_name, slot_explanation FROM recommendation_slots WHERE rec_id=?",
            (row["rec_id"],),
        ).fetchall()
        items.append(RecommendationListItem(
            rec_id=row["rec_id"],
            created_at=row["created_at"],
            saved_at=row["saved_at"],
            total_energi=row["total_energi"],
            total_karbohidrat=row["total_karbohidrat"],
            total_protein=row["total_protein"],
            total_lemak=row["total_lemak"],
            total_serat=row["total_serat"],
            recommendation_status=row["recommendation_status"],
            slot_summary=[{"slot_name": s["slot_name"], "penjelasan_singkat": s["slot_explanation"][:60]} for s in slots],
        ))
    return RecommendationListResponse(page=page, per_page=PER_PAGE, total=total, items=items)


def get_recommendation_detail(
    db: sqlite3.Connection, rec_id: int, user_id: int
) -> RecommendationResponse:
    _verify_ownership(db, rec_id, user_id)
    rec_row = db.execute("SELECT * FROM recommendations WHERE rec_id=?", (rec_id,)).fetchone()
    slots_rows = db.execute(
        "SELECT * FROM recommendation_slots WHERE rec_id=? ORDER BY slot_id", (rec_id,)
    ).fetchall()
    slots_out = []
    for sr in slots_rows:
        items_rows = db.execute(
            """SELECT ri.*, f.nama_bahan, f.kategori_menu
               FROM recommendation_items ri JOIN foods f ON ri.food_id=f.food_id
               WHERE ri.slot_id=?""", (sr["slot_id"],)
        ).fetchall()
        item_outs = []
        for r in items_rows:
            urt, display = to_urt(r["nama_bahan"], r["kategori_menu"], r["portion_gram"])
            item_outs.append(
                RecommendationItemOut(
                    food_id=r["food_id"],
                    nama_bahan=r["nama_bahan"],
                    kategori_menu=r["kategori_menu"],
                    portion_gram=r["portion_gram"],
                    portion_urt=urt,
                    portion_display=display,
                    energi=r["energi"],
                    karbohidrat=r["karbohidrat"],
                    protein=r["protein"],
                    lemak=r["lemak"],
                    serat=r["serat"],
                    natrium=r["natrium"],
                )
            )
        slots_out.append(RecommendationSlotOut(
            slot_id=sr["slot_id"], slot_name=sr["slot_name"],
            slot_energi=sr["slot_energi"], slot_karbohidrat=sr["slot_karbohidrat"],
            slot_protein=sr["slot_protein"], slot_lemak=sr["slot_lemak"],
            slot_serat=sr["slot_serat"], slot_natrium=sr["slot_natrium"],
            slot_explanation=sr["slot_explanation"] or "",
            slot_image_url=sr["slot_image_url"],
            items=item_outs,
        ))
    return RecommendationResponse(
        rec_id=rec_id, status=rec_row["recommendation_status"],
        total_energi=rec_row["total_energi"], total_karbohidrat=rec_row["total_karbohidrat"],
        total_protein=rec_row["total_protein"], total_lemak=rec_row["total_lemak"],
        total_serat=rec_row["total_serat"], total_natrium=rec_row["total_natrium"],
        slots=slots_out,
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _verify_ownership(db: sqlite3.Connection, rec_id: int, user_id: int) -> None:
    row = db.execute(
        "SELECT rec_id FROM recommendations WHERE rec_id=? AND user_id=?",
        (rec_id, user_id),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Rekomendasi tidak ditemukan")


def _recalculate_totals(db: sqlite3.Connection, rec_id: int) -> None:
    rows = db.execute(
        """SELECT slot_energi, slot_karbohidrat, slot_protein, slot_lemak, slot_serat, slot_natrium
           FROM recommendation_slots WHERE rec_id=?""", (rec_id,)
    ).fetchall()
    totals = {k: sum(r[k] or 0 for r in rows)
              for k in ("slot_energi","slot_karbohidrat","slot_protein","slot_lemak","slot_serat","slot_natrium")}
    db.execute(
        """UPDATE recommendations SET total_energi=?, total_karbohidrat=?, total_protein=?,
           total_lemak=?, total_serat=?, total_natrium=? WHERE rec_id=?""",
        (totals["slot_energi"], totals["slot_karbohidrat"], totals["slot_protein"],
         totals["slot_lemak"], totals["slot_serat"], totals["slot_natrium"], rec_id),
    )


def generate_image_for_slot(
    db: sqlite3.Connection, rec_id: int, slot_name: str, user_id: int
) -> dict:
    """Generate image on-demand (e.g. user tapped the placeholder)."""
    _verify_ownership(db, rec_id, user_id)
    
    slot_row = db.execute(
        "SELECT slot_id, slot_energi, slot_serat FROM recommendation_slots WHERE rec_id=? AND slot_name=?",
        (rec_id, slot_name)
    ).fetchone()
    
    if not slot_row:
        raise HTTPException(status_code=404, detail="Slot tidak ditemukan")
        
    # Ambil bahan-bahan saat ini untuk membuat prompt single-plate terbaru
    items = db.execute(
        """SELECT f.nama_bahan, f.kategori_menu 
           FROM recommendation_items ri
           JOIN foods f ON ri.food_id = f.food_id
           WHERE ri.slot_id = ?""",
        (slot_row["slot_id"],)
    ).fetchall()

    items_detail = [f"{it['nama_bahan']} (Kategori: {it['kategori_menu'].replace('_', ' ')})" for it in items]
    
    # Ambil energi harian untuk hitung target slot
    need_row = db.execute(
        "SELECT energi_harian FROM nutrition_needs WHERE user_id=? ORDER BY created_at DESC LIMIT 1",
        (user_id,)
    ).fetchone()
    eh = need_row["energi_harian"] if need_row else 2000.0
    pct = SLOT_DISTRIBUTION.get(slot_name, 0.25)
    e_slot = round(eh * pct, 2)
    
    # Generate fresh prompt dengan sistem prompt terbaru (single plate)
    penjelasan, image_prompt = generate_slot_explanation(
        slot_name, items_detail, slot_row["slot_energi"], e_slot, slot_row["slot_serat"]
    )
    
    img_url = generate_slot_image(slot_name, image_prompt)
    
    if img_url:
        db.execute(
            """UPDATE recommendation_slots 
               SET slot_image_url=?, image_prompt=?, slot_explanation=? 
               WHERE rec_id=? AND slot_name=?""",
            (img_url, image_prompt, penjelasan, rec_id, slot_name)
        )
        return {"slot_image_url": img_url}
    else:
        raise HTTPException(status_code=500, detail="Gagal meng-generate gambar")
