# Proje Özeti

Bu dosya projenin ne olduğunu, neden var olduğunu, kapsamını ve mevcut durumunu açıklar.

## Projenin adı

**KuranNuru Video Creator** *(web arayüzü başlığı `Huzur Ayeti`, backend API başlığı `Kuran Nuru API`; uygulama klasörü `kuran-video/`)*.

## Kısa tanım

Kur'an-ı Kerim tilavetlerine senkronize videoları programatik olarak üreten tam yığın (full-stack) web uygulamasıdır. Frontend katmanında Next.js 14 ve Remotion 4 ile video kurgusu, arayüz ve render akışı; backend katmanında FastAPI, PostgreSQL, Redis, `stable-ts` / `faster-whisper`, PyTorch ve `yt-dlp` ile ses çıkarma, kelime/ayet hizalama ve Kur'an veritabanı API'si sağlanır.

## Ana amaç

Mevcut projeyi hatasız ve kararlı biçimde çalışır tutmak, mevcut yapılandırma ve doğrulama sorunlarını gidermek ve yeni özelliklerle geliştirmek.

## Kapsama dahil olanlar

- **Frontend (`kuran-video/frontend/`):** Next.js `14.2.3`, React 18, TypeScript 5, Tailwind CSS, Framer Motion, Remotion `4.0.482`, Wavesurfer.js, Ollama istemcisi, Arapça Uthmânî / PUA font desteği (`kfgqpc-uthmanic-script-hafs-regular`, `src/app/pua-fonts.css`) ve Next.js API route'ları (`/api/video/*`, `/api/segmentation/*`, `/api/serve-audio`).
- **Backend (`kuran-video/backend/`):** FastAPI `0.111.0`, Uvicorn, SQLAlchemy + PostgreSQL (`psycopg2-binary`), `stable-ts`, `faster-whisper`, `yt-dlp`, `g4f`, `ffmpeg`; `/api/surahs`, `/api/ayahs`, `/api/download`, `/api/search`, `/api/extraction`, `/api/ai` uç noktaları ile `scripts/` altındaki veri/doğrulama betikleri.
- **Altyapı (`kuran-video/docker-compose.yml`):** `kuran_video` proje adıyla `frontend` (`3001->3000`), `backend` (`8002->8000`), `db` (PostgreSQL 15, `5434->5432`, `kuran_video_postgres_data` hacmi) ve `redis` (`6381->6379`) servisleri; NVIDIA GPU rezervasyonu.

## Kapsam dışında kalanlar

- Uygulama kodu `kuran-video/` altında tutulur; kök dizindeki `CLAUDE.md`, `AGENTS.md`, `context/` ve `.claude/` / `.agents/` yapıları yalnızca ajan talimatları ve proje hafızası içindir.
- Otomatik AI arka plan/görsel oluşturma özellikleri (projeden kaldırılmıştır).
- Doğrudan yerel ses dosyası yükleme (ses temini hazır kâriler veya harici link / YouTube üzerinden yapılır).

## Mevcut durum

- **Docker, Git ve veritabanı (`2026-12-09`):** `kuran_video` konteynerleri `kuran_video1/kuran-video` yoluna bağlıdır; yerel depo `https://github.com/abdurrahmansf18-max/kuran_video` (`features-and-updates`) ile geçmiş korunarak eşitlenmiştir. `backend` imajı `python:3.10-slim-bookworm` tabanıyla derlenmiştir (`yt-dlp`, `ruff`, `pytest` dahil). `kuran_video_postgres_data` hacmi eksiksizdir (`validate_quran.py`: **11 PASS, 0 WARN, 0 FAIL** — 114 sure, 6.236 ayet).
- **Tamamlanan hata taraması ve kalite altyapısı (`2026-11-25`):**
  - Backend: Path traversal ve yutulan `HTTPException` hataları giderildi (`extraction.py`), `generate_custom_clip` async event-loop bloklaması düzeltildi, deterministik sıralama (`surahs.py`, `search.py`), URL tabanlı ayet ses yönlendirmesi (`ayahs.py`, `download.py`), Pydantic v2 / SQLAlchemy 2 uyumu, `validate_quran.py` Sure 96/107 sabitleri ve `extract_precise_clip.py` komşu uzun ayet hizalama taşması (Bakara 283–284) giderildi. `ruff check` ve `pytest` (7 test) hatasız geçmektedir.
  - Frontend: Next.js 14 uyumlu `.eslintrc.json` kuruldu (`npm run lint` ve `npx tsc --noEmit` 0 hata / 0 uyarı). `ManualSegmentationEditor` React Hook sırası çökmesi, `QuranVideo.tsx` kısa ayet `interpolate()` çökmesi ve `Root.tsx` çözünürlük uyumu (`1080x1920`), API rotalarındaki path traversal ve komut enjeksiyonu riskleri, bölümleme PUA/Uthmânî kelime sayısı uyumsuzluğu, `LanguageContext` RTL kalıcılığı, `TranslationContext` yeniden tetiklenme ve `ThemeToggle` sistem teması hatası giderildi.
  - Yeni özellik hazırlığı: Resmî `remotion-dev/skills` becerileri `.claude/skills/` ve `.agents/skills/` altına eklendi; `context/mimari/c4-modeli.xml` ve `c4-modeli.drawio` mimari belgeleri korundu.
- **Kalan notlar:**
  - Tarayıcı tabanlı E2E (Playwright) testi henüz eklenmemiştir.
  - Sıradaki çalışma: Yeni özellikler ve yeni tasarım geliştirmeleri.

## Önemli konumlar

- `kuran-video/docker-compose.yml`: Güncel servis, port, hacim ve GPU yapılandırması.
- `kuran-video/frontend/src/remotion/`: Remotion video kompozisyonları (`QuranVideo.tsx`, `Root.tsx`, `types.ts`).
- `kuran-video/frontend/src/components/video-creator/`: Video oluşturma, ses kırpma ve manuel segmentasyon arayüzü.
- `kuran-video/backend/app/routers/`: FastAPI uç noktaları (`surahs`, `ayahs`, `download`, `search`, `extraction`, `ai`).
- `kuran-video/backend/scripts/`: Kur'an veritabanı tohumlama, PUA yama, klip çıkarma ve doğrulama (`validate_quran.py`) betikleri.
- `context/`: Proje hafızası ve bağlam haritası (`context/README.md`).
