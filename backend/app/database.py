"""database.py — SQLite connection helper untuk GlucoMenu backend."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
import os

load_dotenv()

# Path ke file DB — bisa di-override via env var DATABASE_URL
_DEFAULT_DB = Path(__file__).resolve().parents[2] / "backend" / "data" / "glucomenu.db"
DB_PATH = Path(os.getenv("DATABASE_URL", str(_DEFAULT_DB)))

_SCHEMA_PATH = Path(__file__).resolve().parents[2] / "backend" / "data" / "schema.sql"



def _init_db(con: sqlite3.Connection) -> None:
    """Jalankan schema.sql untuk membuat tabel yang belum ada."""
    ddl = _SCHEMA_PATH.read_text(encoding="utf-8")
    con.executescript(ddl)
    con.commit()


def get_connection() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    _init_db(con)
    return con


@contextmanager
def db_session():
    """Context manager: auto-commit pada sukses, rollback pada exception."""
    con = get_connection()
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
