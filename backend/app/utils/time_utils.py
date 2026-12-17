import os
import json
from datetime import datetime, timedelta

OFFSET_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "time_offset.json")

def get_now() -> datetime:
    """
    Mengambil waktu saat ini dengan tambahan offset hari (untuk keperluan testing).
    """
    offset_days = 0
    if os.path.exists(OFFSET_FILE):
        try:
            with open(OFFSET_FILE, "r") as f:
                data = json.load(f)
                offset_days = data.get("offset_days", 0)
        except Exception:
            pass
    return datetime.now() + timedelta(days=offset_days)

def set_time_offset(days: int):
    """
    Menyimpan offset waktu untuk testing time-travel.
    """
    with open(OFFSET_FILE, "w") as f:
        json.dump({"offset_days": days}, f)
