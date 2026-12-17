"""
main.py — FastAPI application entry point untuk GlucoMenu backend.

Jalankan: uvicorn backend.app.main:app --reload --port 8000
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import os
from dotenv import load_dotenv

# Muat variabel lingkungan dari .env
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from .auth.router import router as auth_router
from .nutrisi.router import router as nutrisi_router
from .rekomendasi.router import router as rekomendasi_router
from .utils.time_utils import set_time_offset

app = FastAPI(
    title="GlucoMenu API",
    description=(
        "REST API untuk sistem rekomendasi menu makanan harian penderita DMT2. "
        "Berbasis pangan lokal Indonesia (TKPI) dan pedoman PNPK Kemenkes RI. "
        "Aplikasi ini bersifat edukatif — bukan pengganti konsultasi dokter/ahli gizi."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — untuk dev Flutter; konfigurasi ketat sebelum produksi
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler → respons JSON terstandar
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "code": "INTERNAL_ERROR"},
    )


# Mount routers
app.include_router(auth_router)
app.include_router(nutrisi_router)
app.include_router(rekomendasi_router)

# Mount media folder
from pathlib import Path
media_path = Path(__file__).resolve().parents[1] / "media"
os.makedirs(media_path / "images", exist_ok=True)
app.mount("/media", StaticFiles(directory=str(media_path)), name="media")


@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "GlucoMenu API",
        "version": "1.0.0-M2",
        "disclaimer": (
            "Aplikasi ini bersifat edukatif dan mengacu pada pedoman Kemenkes RI. "
            "Bukan pengganti konsultasi dokter atau ahli gizi."
        ),
    }

# Daftarkan endpoint khusus development (time travel)
from pydantic import BaseModel

class TimeTravelRequest(BaseModel):
    offset_days: int

@app.post("/dev/time-travel", tags=["Development"])
async def time_travel(req: TimeTravelRequest):
    set_time_offset(req.offset_days)
    from .utils.time_utils import get_now
    return {"message": f"Time offset set to {req.offset_days} days.", "current_time": get_now().strftime("%Y-%m-%d %H:%M:%S")}

@app.get("/server-time", tags=["Development"])
def get_server_time():
    from .utils.time_utils import get_now
    return {"current_time": get_now().isoformat()}
