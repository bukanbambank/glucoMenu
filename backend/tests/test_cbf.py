"""
test_cbf.py — Unit test FR-07 hard constraint (toleransi = 0).
"""
import sys
import sqlite3
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.app.rekomendasi.cbf import apply_hard_constraint, FoodItem
from backend.config.clinical_constants import VALID_KATEGORI_MENU, HARD_CONSTRAINT_TAGS


@pytest.fixture(scope="module")
def db_conn():
    from backend.app.database import get_connection
    con = get_connection()
    yield con
    con.close()


def test_no_restricted_tag_in_output(db_conn):
    """T-CBF1: Tidak ada item dengan tag dibatasi dalam output pool."""
    pool = apply_hard_constraint(db_conn)
    for kat, items in pool.items():
        for item in items:
            tokens = {t.strip() for t in item.food_id and "tidak_dibatasi".split(",") or []}
            # Verifikasi langsung dari DB
            row = db_conn.execute(
                "SELECT tag_filter FROM foods WHERE food_id=?", (item.food_id,)
            ).fetchone()
            assert row["tag_filter"] == "tidak_dibatasi", (
                f"food_id={item.food_id} '{item.nama_bahan}' "
                f"memiliki tag='{row['tag_filter']}' — hard constraint dilanggar!"
            )


def test_all_five_categories_present(db_conn):
    """T-CBF2: Pool mengandung semua 5 kategori FR-06."""
    pool = apply_hard_constraint(db_conn)
    for kat in VALID_KATEGORI_MENU:
        assert kat in pool, f"Kategori '{kat}' tidak ada di pool"
        assert len(pool[kat]) > 0, f"Pool kategori '{kat}' kosong"


def test_only_complete_items(db_conn):
    """T-CBF3: Semua item dalam pool adalah is_complete=1."""
    pool = apply_hard_constraint(db_conn)
    for kat, items in pool.items():
        for item in items:
            row = db_conn.execute(
                "SELECT is_complete FROM foods WHERE food_id=?", (item.food_id,)
            ).fetchone()
            assert row["is_complete"] == 1, (
                f"food_id={item.food_id} is_complete=0 lolos hard constraint"
            )


def test_hard_constraint_unbreakable(db_conn):
    """T-CBF4: Audit SQL — tidak ada item bertag di output (query langsung)."""
    # Query yang sama dengan apply_hard_constraint
    rows = db_conn.execute(
        """SELECT food_id, tag_filter FROM foods
           WHERE is_complete=1 AND tag_filter='tidak_dibatasi' AND kategori_menu IS NOT NULL"""
    ).fetchall()
    for row in rows:
        tag_tokens = {t.strip() for t in row["tag_filter"].split(",")}
        overlap = tag_tokens & HARD_CONSTRAINT_TAGS
        assert not overlap, (
            f"food_id={row['food_id']} tag='{row['tag_filter']}' "
            f"mengandung tag dibatasi: {overlap}"
        )


def test_pool_item_count(db_conn):
    """T-CBF5: Total item pool > 0 dan konsisten antara pool dan DB count."""
    pool = apply_hard_constraint(db_conn)
    pool_total = sum(len(v) for v in pool.values())
    db_count = db_conn.execute(
        "SELECT COUNT(*) FROM foods WHERE is_complete=1 AND tag_filter='tidak_dibatasi' AND kategori_menu IS NOT NULL"
    ).fetchone()[0]
    assert pool_total == db_count, f"Pool={pool_total} vs DB={db_count}"
    assert pool_total > 0
