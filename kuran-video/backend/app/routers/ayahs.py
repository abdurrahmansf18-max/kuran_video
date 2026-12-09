from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter()
APP_DIR = Path(__file__).resolve().parents[1]


@router.get("/{ayah_id}", response_model=schemas.Ayah)
def read_ayah(ayah_id: int, db: Session = Depends(get_db)):
    ayah = db.query(models.Ayah).filter(models.Ayah.id == ayah_id).first()
    if ayah is None:
        raise HTTPException(status_code=404, detail="Ayah not found")
    return ayah


@router.get("/{ayah_id}/audio")
def stream_audio(ayah_id: int, db: Session = Depends(get_db)):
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

    return FileResponse(str(file_path), media_type="audio/mpeg")
