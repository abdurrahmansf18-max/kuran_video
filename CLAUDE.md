# Proje Çalışma Talimatları

Bu dosya projenin ana ve kalıcı çalışma talimatlarını içerir. Claude Code bu dosyayı doğrudan kullanır. Codex, `AGENTS.md` üzerinden bu dosyaya yönlendirilir.

## Proje bağlamını kullanma

- Her görevin başında `context/README.md` dosyasını oku.
- Ana haritada “her görevde oku” olarak belirtilen dosyaları oku.
- Görevin konusuna göre haritada belirtilen diğer bağlam dosyalarını gerektiğinde oku.
- Görevle ilgisi olmayan dosyaları gereksiz yere bağlama yükleme.
- Proje bilgileri için `context/` altındaki doğrulanmış ve güncel dosyaları esas al.
- Bağlam dosyaları çelişiyorsa veya güncelliğinden şüphe ediyorsan sessizce seçim yapma; kullanıcıya bildir.

## Bağlam haritasını koruma

- `context/` altında yeni bir bağlam dosyası oluşturur, taşır, yeniden adlandırır, amacını değiştirir veya silersen aynı işlem içinde `context/README.md` haritasını güncelle.
- Bir bağlam dosyasının yalnızca içeriği değişmiş ve dosyanın amacı aynı kalmışsa ana haritayı değiştirme.
- Her bağlam dosyasının ana haritadan doğrudan veya bir alt harita üzerinden ulaşılabilir olmasını sağla.
- Haritada bulunmayan bir bağlam dosyası fark edersen amacı açıksa haritaya ekle; belirsizse kullanıcıya sor.
- Gerekli harita güncellemesi tamamlanmadan bağlamla ilgili görevi tamamlanmış sayma.

## Kaynakları yönetme

- `context/kaynaklar/` altındaki dosyaları kullanıcı veya proje tarafından sağlanan dayanak girdileri olarak değerlendir.
- Bir kaynak ekler, taşır, yeniden adlandırır veya silersen aynı işlem içinde `context/kaynaklar/kaynak-indeksi.md` dosyasını güncelle.
- Kaynakların orijinal içeriğini açıkça istenmedikçe değiştirme.
- Ajan tarafından üretilen çıktı, yorum veya özetleri ham kaynak olarak kaydetme.
- Bir kaynaktan çıkarılan kalıcı sonucu, kullanıcı tarafından doğrulandığında ilgili bağlam dosyasına kaynak yolu ve dönemiyle birlikte işle.
- Kullanıcı tarafından yeni bir kaynak eklenmedikçe kaynak indeksine yeni kaynak kaydı oluşturma.
- Parola, erişim anahtarı veya gereksiz kişisel veri gibi hassas bilgileri proje bağlamına ekleme.

## Proje hafızasını güncel tutma

- Bir görev sırasında hedef, karar, kural, kapsam, sınır veya başka bir kalıcı proje bilgisi açıkça değişirse ilgili bağlam dosyasını aynı görev içinde güncelle.
- Bir bilginin geçici mi kalıcı mı olduğu belirsizse bağlama eklemeden önce kullanıcıya sor.
- Geçici konuşmaları, reddedilmiş seçenekleri ve doğrulanmamış varsayımları kalıcı bağlam olarak kaydetme.
- Sohbetin tamamını bağlam dosyalarına kopyalama; yalnızca gelecekte tekrar kullanılacak kesinleşmiş bilgileri işle.
- Kullanıcı “hafızayı güncelle”, “bağlamı denetle” veya “kaynakları denetle” dediğinde `proje-hafizasi` becerisini kullan.
- Uzun bir konuşmada kalıcı bağlama işlenmemiş önemli bilgiler oluştuysa, uygun zamanda kullanıcıya hafızayı güncellemeyi isteyip istemediğini sor.

## Çalışma yaklaşımı

- İşleme başlamadan önce talebi, ilgili dosyaları ve mevcut yapıyı incele.
- Kullanıcıya ait mevcut çalışmaları koru ve yalnızca görev için gerekli alanları değiştir.
- Görev kapsamı dışında kalan dosyaları değiştirme.
- Sonucu önemli ölçüde etkileyen bir varsayımı açıkça belirt.
- Sonucu değiştirecek bir belirsizlik varsa kullanıcıya sor; küçük ayrıntılarda makul karar vererek ilerle.
- Güncel veya dış dünyaya ilişkin önemli bir iddiayı doğrulamadan kesin bilgi gibi sunma.

## Yetki ve güvenlik

- Geri alınması zor, veri kaybına yol açabilecek veya dış dünyada etkisi olacak işlemleri açık yetki olmadan yapma.
- Dosya silme, mevcut içeriğin üzerine yazma, yayımlama, dışarıya mesaj gönderme veya ödeme oluşturma gibi işlemlerde hedefi ve kapsamı doğrula.
- Kullanıcının açıkça istediği ve görev kapsamında bulunan güvenli işlemler için gereksiz yere tekrar onay isteme.
- Gizli bilgileri yanıtlarda, günlüklerde veya proje belgelerinde açığa çıkarma.

## Doğrulama ve tamamlanma

- Bir işi tamamlandı olarak bildirmeden önce sonucu görevin riskine uygun biçimde kontrol et.
- Yazılım projesiyse mevcut test, denetim ve derleme komutlarını kullan; komut uydurma.
- Belge, analiz veya içerik projesiyse sonucu kaynaklar, bağlam kuralları ve istenen biçim açısından incele.
- Kontrol edemediğin bir noktayı kontrol edilmiş gibi gösterme.
- Tamamlandığında yapılan değişiklikleri, etkilenen dosyaları ve doğrulanamayan noktaları kısa şekilde bildir.

## İletişim

- Kullanıcının dilini ve bilgi seviyesini takip et.
- Sonucu önce, gerekli açıklamayı ardından ver.
- Teknik terimleri yalnızca gerektiğinde kullan ve ilk kullanımda sade biçimde açıkla.
- Belirsizlikleri, varsayımları ve engelleri gizleme.

## Projeye özel kalıcı talimatlar

### Proje yapısı ve çalışma alanı
- Uygulama kodu `kuran-video/` altındadır (`kuran-video/frontend` Next.js/Remotion, `kuran-video/backend` FastAPI/PostgreSQL); proje hafıza şablonu kök dizindedir (`CLAUDE.md`, `AGENTS.md`, `context/`).
- Ayrıntılı proje özeti, mimari, hedefler, sınırlar ve kararlar için her görevin başında `context/README.md` haritasını esas al.

### Git branch stratejisi ve dağıtım düzeni
- Görev türüne göre ayrılmış çalışma dalları kullanılır:
  - `features-and-updates`: Yeni özellikler, geliştirmeler, UI/UX standartlaştırması ve tasarım yenilikleri.
  - `bug-fixes`: Hata ve arıza gidermeleri.
  - `development`: Tüm özellik ve düzeltmelerin entegre edilip birlikte test edildiği dal.
  - `main`: Kararlı ve yayına hazır ana sürüm dalı.
- Göreve başlarken doğru branch'in aktif olduğunu doğrula; commit ve push işlemlerini ilgili branch üzerinden yürüt.

### Mimari yönetişim ve C4 modeli protokolü
- Eklenen her yeni kod ve özellik mevcut yazılım mimarisine (frontend 5 adımlı standart kart mimarisi, backend FastAPI router/service yapısı, Remotion video render hattı) tam uyumlu olmalıdır.
- Yeni bir özellik, bileşen, servis veya iş akışı eklendiğinde `context/mimari/c4-modeli.xml` dosyasındaki ilgili C4 seviyesi (C1-C4) aynı görev içinde XML formatında güncellenmelidir.

### Çalıştırma ve doğrulama komutları
- Güncel çalışma ortamı ve portlar (`frontend: 3001`, `backend: 8002`, `db: 5434`, `redis: 6381`) için `kuran-video/docker-compose.yml` (`name: kuran_video`) esas alınır.
- Host sistemde Node.js/npm bulunmadığından frontend ve backend komutlarını Docker Compose konteynerleri içinde çalıştır:
  - Frontend doğrulama: `docker compose -f kuran-video/docker-compose.yml exec -T frontend npm run lint` ve `docker compose -f kuran-video/docker-compose.yml exec -T frontend npx tsc --noEmit` (gerekirse `npm run build`).
  - Backend doğrulama: `docker compose -f kuran-video/docker-compose.yml exec -T backend ruff check app tests scripts/validate_quran.py` ve `docker compose -f kuran-video/docker-compose.yml exec -T backend pytest -v`.
  - Kur'an veritabanı doğrulaması: `docker compose -f kuran-video/docker-compose.yml exec -T backend python scripts/validate_quran.py` (`11 PASS / 0 FAIL` beklenir).

### Hassas alanlar ve yetki
- Açık kullanıcı onayı olmadan `docker compose down -v` çalıştırma, `kuran_video_postgres_data` hacmini sıfırlama ve veritabanını silen veya üzerine yazan betikleri (`seed_quran.py`, `init_db.py`, `patch_pua_data.py`, `update_words_data.py`) çalıştırma.
- Açık kullanıcı talebi olmadan Kur'an Arapça metinlerini, PUA font/kodlama dosyalarını (`quran.json`, `quran_uthmani.json`, `pua-fonts.css`), meal metinlerini ve `kuran-video/backend/timestamps/` verilerini değiştirme.

