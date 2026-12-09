---
name: arac-onerisi
description: Proje özeti, hedefler ve sınırlar belirlendikten sonra veya kullanıcı “araç öner” dediğinde projeye özel CLI, MCP, plugin ve skill araçlarını GitHub ve dış kaynaklardan araştırır, doğrular ve kullanıcı onayına sunar.
---

# Araç Önerisi

Bu beceri, mevcut `proje-hafizasi` kurallarını bozmadan ve değiştirmeden yalnızca projenin somut hedeflerine uygun ek araçları tespit etmek için çalışır.

## Tetiklenme koşulları

1. `ILK-PROMPT.txt` adımlarıyla `context/proje-ozeti.md`, `context/hedefler.md` ve `context/kurallar-ve-sinirlar.md` doldurulduktan hemen sonra.
2. Kullanıcı açıkça araç, eklenti, MCP, CLI veya skill önerisi istediğinde (örneğin “araç öner”, “bu proje için hangi eklentileri kuralım?”).

## Ortak ilkeler

- Önce proje kökündeki `CLAUDE.md`, `context/README.md` ve `context/araclar-ve-eklentiler.md` dosyalarını oku.
- Her öneriyi `context/hedefler.md` içindeki somut bir hedefe veya iş akışına dayandır; hedefle bağlantısı olmayan genel araçları önerme.
- `context/kurallar-ve-sinirlar.md` içindeki bütçe, gizlilik, platform veya teknoloji yasaklarıyla çelişen hiçbir aracı önerme.
- `context/araclar-ve-eklentiler.md` içindeki evrensel havuzda zaten bulunan veya sistemde kurulu olan araçları tekrar önerme.
- Kullanıcı açıkça onay vermeden hiçbir kurulum komutu çalıştırma ve ayar dosyalarını değiştirme.
- Reddedilen önerileri hafızaya veya herhangi bir dosyaya kaydetme.
- API anahtarı, token veya parolaları kesinlikle dosyalara yazma.

## Çalışma adımları

1. **Bağlamı incele:**
   - `context/proje-ozeti.md`, `context/hedefler.md`, `context/kurallar-ve-sinirlar.md` ve `context/araclar-ve-eklentiler.md` dosyalarını oku.
   - Bağlam dosyaları henüz boşsa öneri üretme; önce eksik proje bilgilerinin doldurulmasını iste.

2. **GitHub ve dış kaynaklardan araştır ve doğrula (Sıfır halüsinasyon):**
   - `context/araclar-ve-eklentiler.md` dosyasındaki **Araç araştırması ve doğrulama kaynakları** bölümünde yer alan hem **GitHub kaynaklarını** (resmî MCP/skill depoları ve aracın kendi GitHub deposu) hem de **dış kaynakları** (resmî dokümantasyonlar ve PyPI, npm, Homebrew, crates.io gibi paket kayıtları) tarayarak uygun seçenekleri belirle.
   - Önereceğin her aracın gerçekten var olduğunu, geliştiricisini/kaynağını, aktif bakım durumunu ve güncel kurulum komutunu bu kaynaklardan doğrula.
   - Varlığından veya kurulum komutundan emin olmadığın hiçbir aracı önerme. Doğrulama yapılamıyorsa açıkça `doğrulanamadı` olarak belirt.

3. **Önerileri sun (En fazla 5 öneri):**
   Her öneri için şu bilgileri kısa ve net biçimde paylaş:
   - **Araç adı ve türü:** (`CLI`, `MCP`, `Plugin` veya `Skill`)
   - **Doğrulandığı kaynak:** (GitHub deposu ve/veya resmî dış kaynak bağlantısı)
   - **Hizmet ettiği hedef:** (`hedefler.md` içindeki ilgili hedef)
   - **Maliyet ve gereksinimler:** (Ücretsiz/ücretli durumu, hesap veya API anahtarı gereksinimi)
   - **İstediği izinler / erişim:** (Dosya sistemi, ağ, harici hesap vb.)
   - **Alternatifi ve güven düzeyi:** (Varsa alternatifi + doğrulama durumu)

4. **Onay al ve kaydet:**
   - Kullanıcı hangi araçların kurulmasını istediğini onaylayana kadar bekle.
   - Onaylanan araçları kur ve çalıştığını doğrula.
   - Yalnızca onaylanıp kurulan araçları `context/araclar-ve-eklentiler.md` dosyasının **Projeye özel araçlar (Sadece bu proje)** tablosuna `Sadece bu proje` kapsamıyla kaydet.
