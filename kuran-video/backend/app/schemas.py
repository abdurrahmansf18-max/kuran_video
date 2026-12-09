from typing import Any

from pydantic import BaseModel, ConfigDict


class AyahBase(BaseModel):
    ayah_number: int
    text_arabic: str
    text_turkish: str
    audio_url: str
    juz_number: int
    page_number: int | None = None
    sajdah: bool
    words: Any | None = None


class Ayah(AyahBase):
    id: int
    surah_id: int
    model_config = ConfigDict(from_attributes=True)


class SurahBase(BaseModel):
    name_arabic: str
    name_turkish: str
    name_transliteration: str
    type: str
    total_ayahs: int


class Surah(SurahBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class SurahWithAyahs(Surah):
    ayahs: list[Ayah] = []
    model_config = ConfigDict(from_attributes=True)
