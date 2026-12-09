# Hedefler

Bu dosya projenin aktif hedeflerini, önceliklerini ve başarı ölçütlerini içerir.

## Aktif hedefler

1. **Yeni özelliklerle geliştirme:** Mevcut çalışan video üretim ve senkronizasyon akışını bozmadan projeye yeni özellikler ekleyerek yeteneklerini genişletmek.
2. **Yeni tasarım iyileştirmesi:** Uygulama arayüzünü (5 adımlı kart mimarisi) ve video tasarım deneyimini modernize etmek.
3. **Kalite güvencesi ve mimari senkronizasyon:** Her yeni özellik ve tasarım değişikliğinde frontend (`npm run lint`, `tsc`), backend (`ruff`, `pytest`), veri doğrulama (`validate_quran.py`) ve `context/mimari/c4-modeli.xml` güncellemelerini eksiksiz yürütmek.

## Öncelik sırası

1. Yeni tasarım ve ek özellik kapsamının netleştirilmesi.
2. Mevcut kararlı temel, C4 mimari modeli ve testleri bozmadan özellik ve tasarım geliştirmelerinin uygulanması.

## Başarı ölçütleri

- `frontend` (`http://localhost:3001`), `backend` (`http://localhost:8002/health`), PostgreSQL (`5434`) ve Redis (`6381`) servislerinin sağlıklı çalışması.
- Veritabanında 114 sure ve 6.236 ayetin eksiksiz korunması (`validate_quran.py`: `11 PASS / 0 FAIL`).
- Her yeni özelliğin ve tasarım değişikliğinin `lint`, `tsc`, `ruff` ve `pytest` kontrollerinden hatasız geçmesi.

## Zaman sınırları

- Kullanıcı tarafından belirlenmiş bir son tarih veya dönem sınırı bulunmamaktadır.

## Tamamlanan veya geçerliliğini yitiren hedefler

- `2026-11-09`: Uygulama dosyalarının `kuran-video/` klasörüne toplanması, kök hafıza şablonunun ayrıştırılması ve frontend Docker imajının `http://localhost:3001` portunda ayağa kaldırılması tamamlandı.
- `2026-11-10`: AI arka plan görsel üretimi kaldırıldı; bağlantı (YouTube vb.) üzerinden ses alma (`yt-dlp`), mouse ile sürüklenebilir `AudioTrimmer`, genişletilmiş kari listesi ve Türkçe meal boyut dengelemesi (42px) tamamlandı.
- `2026-11-12`: Arka plan videosu desteği (FFmpeg pre-loop ve isteğe bağlı ortam sesi), çoklu Arapça/Türkçe font ve boyut seçimi, Whisper VAD senkronizasyonu, harici link ön-kırpma izolasyonu, yerel `quran_uthmani.json` entegrasyonu ve XML/Draw.io C4 mimari modeli tamamlandı.
- `2026-11-25`: Taşınan klasör sonrası Docker konteynerlerinin `kuran_video_postgres_data` hacmi korunarak yeniden bağlanması, `backend/Dockerfile` Bookworm geçişi, ESLint/Ruff/`pytest`/`remotion-dev/skills` kurulumu, güvenlik/çökme düzeltmeleri, `validate_quran.py` Sure 96/107 düzeltmesi, Bakara 283–284 komşu ayet hizalama taşması ve bölümleme PUA/Uthmânî kelime sayısı düzeltmesi tamamlandı.
- `2026-12-09`: Yerel `kuran_video1` çalışma alanının GitHub `abdurrahmansf18-max/kuran_video` (`features-and-updates`) dalıyla geçmiş korunarak eşitlenmesi tamamlandı.
