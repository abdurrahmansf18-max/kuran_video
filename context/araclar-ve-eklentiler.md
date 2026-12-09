# Araçlar ve Eklentiler

Bu dosya projede kullanılabilecek **CLI, MCP, Plugin ve Skill** araçlarının envanterini ve yeni araç araştırılırken başvurulacak güvenilir **GitHub ile dış kaynakları** içerir.

## Kullanım ve güvenlik kuralları

- Bu dosyaya kesinlikle API anahtarı, erişim belirteci (token) veya parola yazmayın; kimlik bilgilerini yalnızca ortam değişkenlerinde (`.env` veya sistem değişkenleri) tutun.
- Yalnızca sistemde kurulu olan veya kullanıcı tarafından onaylanmış araçları kaydedin; reddedilen önerileri buraya eklemeyin.
- Yeni bir araç eklendiğinde `Kapsam` alanına `Her projede geçerli` veya `Sadece bu proje` değerlerinden birini yazın.
- Ajan, bir aracın kapsamını veya kurulum durumunu kesin doğrulayamıyorsa tahmin etmez; `doğrulanamadı` olarak belirtir.

## Araç araştırması ve doğrulama kaynakları

`arac-onerisi` becerisi projeye özel CLI, MCP, Plugin veya Skill ararken ve kurulum komutlarını doğrularken aşağıdaki **GitHub** ve **dış kaynakları** esas alır:

### A. GitHub kaynakları

| Kaynak | Bağlantı | Ne için kontrol edilir? |
|---|---|---|
| MCP Resmî Sunucu Deposu | `https://github.com/modelcontextprotocol/servers` | Referans ve topluluk destekli MCP sunucularını bulmak ve doğrulamak |
| Anthropic Resmî Beceriler (Skills) | `https://github.com/anthropics/skills` | Hazır, doğrulanmış skill şablonlarını ve yapısını incelemek |
| Claude Code Resmî Deposu | `https://github.com/anthropics/claude-code` | Claude Code eklenti, MCP ve yapılandırma kurallarını kontrol etmek |
| OpenAI Codex CLI Deposu | `https://github.com/openai/codex` | Codex CLI ve `.agents/skills` uyumluluk standartlarını doğrulamak |
| Aracın Kendi Resmî GitHub Deposu | *(Önerilen araca göre doğrulanır)* | `README.md`, son sürüm (`Releases`), bakım durumu ve lisans kontrolü |

### B. Dış kaynaklar (Resmî dizinler, dokümantasyonlar ve paket kayıtları)

| Kaynak | Bağlantı | Ne için kontrol edilir? |
|---|---|---|
| MCP Resmî Dokümantasyonu | `https://modelcontextprotocol.io` | Protokol standartları ve doğrulanmış entegrasyon rehberleri |
| Anthropic / Claude Dokümantasyonu | `https://docs.anthropic.com` | Resmî kurulum, MCP bağlantı ayarları ve güvenlik belgeleri |
| PyPI (Python Paket Kaydı) | `https://pypi.org` | Python tabanlı CLI ve MCP paketlerinin (`pip` / `uvx`) gerçek adlarını doğrulamak |
| npm (Node.js Paket Kaydı) | `https://www.npmjs.com` | Node.js tabanlı MCP sunucuları ve CLI araçlarının (`npx` / `npm`) güncel sürümlerini doğrulamak |
| Homebrew Formulae | `https://formulae.brew.sh` | macOS ve Linux için CLI araçlarının resmî kurulum adlarını doğrulamak |
| crates.io (Rust Paket Kaydı) | `https://crates.io` | Rust tabanlı CLI araçlarının (`cargo install`) doğruluğunu kontrol etmek |
| Üreticinin Resmî Web Sitesi / API Belgeleri | *(İlgili servise göre doğrulanır)* | Üçüncü taraf servislerin (ör. Notion, GitHub, veri tabanları) resmî entegrasyonlarını teyit etmek |

## Evrensel araç havuzu (Her projede geçerli)

Şablonun `context/kaynaklar/` yapısına uyumlu olarak her projede temel ihtiyaçları karşılayan varsayılan araçlar:

| Araç | Tür | Kullanım alanı | Kapsam | Durum |
|---|---|---|---|---|
| `git` / `gh` | CLI | Sürüm kontrolü, depo ve PR yönetimi | Her projede geçerli | varsayılan |
| `ripgrep` (`rg`) | CLI | Proje ve kaynak dosyalarında hızlı metin tarama | Her projede geçerli | varsayılan |
| `pdftotext` / `pandoc` | CLI | `belgeler/` altındaki PDF ve dokümanları metne veya Markdown'a dönüştürme | Her projede geçerli | varsayılan |
| `jq` / Python `pandas` | CLI / Kütüphane | `veriler/` altındaki JSON ve tablo verilerini işleme | Her projede geçerli | varsayılan |
| `tesseract` | CLI | `gorseller/` altındaki taranmış görsellerden OCR ile metin okuma | Her projede geçerli | varsayılan |
| `ffmpeg` / `whisper` | CLI | `ses-ve-video/` altındaki kayıtları dönüştürme ve yazıya dökme | Her projede geçerli | varsayılan |
| Web Arama / Fetch | MCP | `baglantilar.md` içindeki dış kaynakları ve güncel dokümanları okuma | Her projede geçerli | varsayılan |
| `skill-creator` | Skill | İhtiyaç doğduğunda projeye yeni tekrarlanabilir beceriler ekleme | Her projede geçerli | varsayılan |

## Projeye özel araçlar (Sadece bu proje)

<!--
Bu bölüm başlangıçta boştur. Proje hedefleri ve sınırları belirlendikten sonra
arac-onerisi becerisi tarafından önerilen ve kullanıcı onayıyla kurulan araçlar
buraya eklenir.
-->

| Araç | Tür | Hizmet ettiği hedef | Kapsam | Durum |
|---|---|---|---|---|
| `ruff` (`astral-sh/ruff`) | CLI | Backend Python statik analiz ve lint kontrolü (`kuran-video/backend/requirements-dev.txt`, `pyproject.toml`) | Sadece bu proje | kurulu ve doğrulandı (`2026-11-25`) |
| `pytest` (`pytest-dev/pytest`) | CLI | FastAPI uç nokta ve Kur'an veri bütünlüğü otomatik testleri (`kuran-video/backend/tests/`) | Sadece bu proje | kurulu ve doğrulandı (`2026-11-25`) |
| `remotion-dev/skills` | Skill | Remotion 4 video kompozisyonları, Arapça metin, tipografi ve render geliştirme (`.claude/skills/` ve `.agents/skills/`) | Sadece bu proje | kurulu ve doğrulandı (`2026-11-25`) |
