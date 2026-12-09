import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.routers import ai, ayahs, download, extraction, search, surahs

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Kuran Nuru API",
    description="Kur'an-ı Kerim veritabanı — Uthmânî metin, Türkçe çeviri, ses dosyaları.",
    version="1.0.0",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
# In production, restrict to your actual domain(s) via env var
_raw_origins = os.getenv("CORS_ORIGINS", "*")
allow_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials="*" not in allow_origins,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# ── Static files ──────────────────────────────────────────────────────────────
APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
(STATIC_DIR / "audio").mkdir(parents=True, exist_ok=True)
(STATIC_DIR / "text").mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(surahs.router, prefix="/api/surahs", tags=["Surahs"])
app.include_router(ayahs.router, prefix="/api/ayahs", tags=["Ayahs"])
app.include_router(download.router, prefix="/api/download", tags=["Download"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])
app.include_router(extraction.router, prefix="/api/extraction", tags=["Extraction"])
app.include_router(ai.router, prefix="/api/ai", tags=["AI"])


@app.get("/", tags=["Root"])
def read_root():
    return {
        "message": "Kuran Nuru API — hoş geldiniz",
        "docs": "/docs",
        "version": "1.0.0",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}
