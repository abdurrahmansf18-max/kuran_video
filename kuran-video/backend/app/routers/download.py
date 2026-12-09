from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db

router = APIRouter()
APP_DIR = Path(__file__).resolve().parents[1]


@router.get("/ayah/{ayah_id}")
def download_ayah(ayah_id: int, db: Session = Depends(get_db)):
    ayah = db.query(models.Ayah).filter(models.Ayah.id == ayah_id).first()
    if ayah is None:
        raise HTTPException(status_code=404, detail="Ayah not found")

    if not ayah.audio_url:
        raise HTTPException(status_code=404, detail="Audio URL not available")

    if ayah.audio_url.startswith(("http://", "https://")):
        return RedirectResponse(url=ayah.audio_url)

    file_path = (APP_DIR / ayah.audio_url.lstrip("/")).resolve()
    if not file_path.is_relative_to(APP_DIR) or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Audio file not found")

    filename = f"surah_{ayah.surah_id}_ayah_{ayah.ayah_number}.mp3"
    return FileResponse(str(file_path), media_type="audio/mpeg", filename=filename)


@router.get("/surah/{surah_id}")
def download_surah(surah_id: int, db: Session = Depends(get_db)):
    if surah_id < 1 or surah_id > 114:
        raise HTTPException(status_code=404, detail="Surah not found")

    file_path = (APP_DIR / "static" / "audio" / "surahs" / f"{surah_id}.mp3").resolve()
    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Full surah audio not found yet. Please implement merging or external fetch.",
        )

    return FileResponse(str(file_path), media_type="audio/mpeg", filename=f"surah_{surah_id}.mp3")
