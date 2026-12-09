# Kurallar ve Sınırlar

Bu dosya projede her zaman dikkate alınması gereken kalıcı kuralları, sınırları ve yasakları içerir.

## Zorunlu kurallar

- Kur'an ayet metinleri (Uthmânî mushaf, PUA fontları) ve Tanzil standartlarına tam sadakat korunur; harf, hareke veya kelime değişiklikleri kesinlikle doğrulanmadan yapılmaz.
- Video ve önizleme ekranlarında Türkçe meal yazı boyutu ile Arapça ayet yazı boyutu tipografik olarak dengeli tutulur.
- Şablon hafıza dosyaları (`CLAUDE.md`, `AGENTS.md`, `context/`) proje kök dizininde kalır; uygulama kodları `kuran-video/` klasöründe tutulur.
- Çalışma ortamı ve port referansı olarak `kuran-video/docker-compose.yml` (`name: kuran_video`; `frontend: 3001`, `backend: 8002`, `db: 5434`, `redis: 6381`) esas alınır.
- Host ortamında `node`/`npm` bulunmadığı için frontend ve backend komutları ilgili Docker konteynerleri içinde çalıştırılır.
- Kod veya veri değişikliği sonrası doğrulanmış kontroller (`frontend`: `npm run lint`, `npx tsc --noEmit`; `backend`: `ruff check`, `pytest`, veri değişikliğinde `scripts/validate_quran.py`) çalıştırılır.
- **C4 Modeli ve Hafıza Senkronizasyonu (XML):** Yeni bir özellik, servis, bileşen veya iş akışı eklendiğinde `context/mimari/c4-modeli.xml` dosyasındaki C4 mimari modeli (C1-C4) ilgili seviyeye göre XML formatında güncellenir.
- **Kod ve Mimari Tasarım Uyumu:** Yeni kod parçaları ve özellikler mevcut yazılım mimarisine (frontend 5 adımlı kart tasarım standartları, backend FastAPI yapısı ve Remotion hattı) tam uyumlu geliştirilir.
- **Git Branch ve Dağıtım Düzeni:** Yeni özellik/geliştirmeler `features-and-updates`, hata düzeltmeleri `bug-fixes`, entegrasyon `development`, kararlı sürüm `main` dalında yürütülür.

## Yapılmaması gerekenler

- Açık kullanıcı onayı olmadan `docker compose down -v` çalıştırılmaz ve `kuran_video_postgres_data` hacmi silinmez.
- Açık kullanıcı talebi olmadan Kur'an Arapça metinleri, tecvid/durak işaretleri, PUA font/kodlama dosyaları (`quran.json`, `quran_uthmani.json`, `pua-fonts.css`), meal metinleri ve `kuran-video/backend/timestamps/` verileri değiştirilmez.
- Açık kullanıcı onayı olmadan veritabanını silen veya üzerine yazan veri betikleri (`seed_quran.py`, `init_db.py`, `patch_pua_data.py`, `update_words_data.py`) çalıştırılmaz.
- Doğrulanmamış veya test edilmemiş komutlar çalışma talimatlarına eklenmez.

## Bütçe, süre ve kaynak sınırları

- Kullanıcı tarafından belirlenmiş ek bir bütçe, süre veya harici servis sınırı bulunmamaktadır.
- Kaynak sınırı: Remotion video render ve Whisper ses çıkarma işlemleri NVIDIA GPU ve yüksek bellek tüketir; `kuran-video/docker-compose.yml` içindeki bellek/paylaşılan bellek sınırları (`shm_size: 2gb`, `8 CPU / 8G RAM`) gözetilir.

## Hukuki, güvenlik ve gizlilik sınırları

- API anahtarları, erişim belirteçleri (ör. `HUGGINGFACE_TOKEN`) ve parolalar kaynak koduna veya `context/` dosyalarına yazılmaz; yalnızca ortam değişkenleri (`.env`) üzerinden yönetilir.
- Kur'an mushaf fontları ve lisansları (KFGQPC vb.) kullanım şartlarına uygun şekilde korunur.

## Kullanıcı onayı gerektiren işlemler

- Docker hacimlerini veya PostgreSQL veritabanını sıfırlayan işlemler (`docker compose down -v` vb.).
- Veritabanına toplu yazma veya güncelleme yapan betiklerin çalıştırılması.
- Kur'an Arapça metni, PUA font/kodlama dosyaları, meal ve `timestamps/` dosyalarında kalıcı değişiklik/silme yapılması.
- Yeni CLI, MCP, plugin veya skill kurulumu.
