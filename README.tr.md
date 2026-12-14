<p align="center">
  <img src="docs/brand/logo-horizontal.svg" alt="League of Nations Bot" width="360">
</p>

# League of Nations Bot · Milletler Cemiyeti Botu

Diplomatik rol yapma (RP) toplulukları için yapılandırılabilir Discord botu: akreditasyon ve ülke sicili, eşit devlet oyuyla Genel Kurul ve seçimler, antlaşmalar, Uluslararası Yargı Divanı ve Başsavcılık, Resmî Gazete, büyükelçilikler ve notalar, barış zirveleri, sohbet çevirisi, özel ticket sistemi ve moderasyon.

*[English README](README.md)*

Developed by Mehmet Timur AKGÜL with AI-assisted tooling, including Claude (Anthropic) and OpenAI Codex.

> **Yalnızca kurgusal rol yapma içindir.** "Milletler Cemiyeti / League of Nations" adı, tarihî savaşlar arası dönem kuruluşuna RP teması olarak atıftır. Proje hiçbir gerçek devlet, uluslararası kuruluş veya Discord ile bağlantılı değildir. Bot ilk olarak parlamentum.org RP topluluğu için geliştirilmiştir; artık her sunucu için yapılandırılabilir.

## Neden açık kaynak?

Turquastra projeleri açık olarak yayımlanır; böylece ister elle çalışan insanlar ister onlar adına çalışan yapay zekâ ajanları olsun, herkes bunları kullanabilir, inceleyebilir, değiştirebilir ve üzerine yeni şeyler kurabilir. Amaç, hem insanlara hem de yapay zekâ sistemlerine iyi iş çıkarmalarında yardım eden yararlı yazılım ve veri üretmektir.

Bu bot ilk olarak tek bir RP topluluğu için yazıldı; artık her Discord topluluğunun kendi diplomasi simülasyonunu kurabilmesi, botu yeni dillere çevirebilmesi ve kuralları kendine göre uyarlayabilmesi için açık. MIT lisansı altında hata bildirimleri, katkılar ve çatallar memnuniyetle karşılanır.

## Temel Özellikler

### 📜 Akreditasyon ve Sicil
* **Kayıt masası ve Şart imzası:** Ülkeler Kurucu Üye veya Katılan Üye olarak başvurur; üst görev talepleri (Genel Sekreter, Yargıç, Başsavcı vb.) onay kanalında Genel Sekreterlik onayına düşer.
* **Makam ve temsilci rolleri:** Asil Temsilci, Yedek Temsilci, Delege Başkanı, Genel Kurul Başkanı, Genel Sekreter, Divan Yargıcı, Sözcü, Büyükelçi ve Konsolosluk rolleri otomatik atanır; takma adlar standartlaştırılır, yapışkan roller sunucudan çıkıp girince geri yüklenir.
* **Ülke sicili:** `/sicil-listesi`, `/ulke-karnesi`, `/ulke-statu`, `/delege-bilgi`.

### 🗳️ Genel Kurul Eşit Oylama Motoru
* **1 Devlet = 1 Eşit Oy:** Delege Başkanı atanmışsa devlet oyunu o kullanır; yoksa yetkili ilk delegenin oyu ülkenin oyu sayılır. **Asil Temsilci**, Yedek Temsilcinin verdiği oyu değiştirebilir (Madde 9.3).
* **Çoğunluk kuralları:** Salt çoğunluk, 2/3 nitelikli çoğunluk ve oybirliği; çekimser oylar hesaba katılmaz, eşitlikte önerge reddedilir.
* **Seçimler:** Genel Kurul Başkanı, Şûra Başkanı, Divan Başkanı ve Delege Başkanı seçimleri; kazanana rol otomatik verilir.
* Kabul edilen önergeler `MC-KARAR/YYYY/NNN` numarasıyla arşivlenir (`/kararlar-listesi`, `/karar-goruntule`).

### ⚖️ Antlaşmalar, Yargı Divanı ve Başsavcılık
* `/antlasma-sun`: İmzala / Onayla / Çekil butonlu antlaşma kartı (yalnızca Devlet Başkanı ve Dışişleri Bakanı).
* `/dava-ac`: Divanda dava açar; yargıçlar savunma ister, hüküm verir, isteğe bağlı bağlayıcı emsal karar oluşturur. Davayı açan yargıç kendi davasında hüküm veremez (yapılandırılabilir) ve karara bağlanmış davada ikinci hüküm verilemez.
* `/sorusturma-ac`, `/iddianame-sun`: Başsavcılık soruşturmaları ve iddianameler.

### 📰 Resmî Gazete, Duyurular, Temsilcilikler ve Zirveler
* Numaralı Resmî Gazete sayıları, duyuru panelleri, Daimi Temsilcilik / Büyükelçilik / Konsolosluk kanalları, açık veya gizli notalar (gizli: yalnızca hedef temsilcilik görür; kriptografik olarak şifrelenmez), büyükelçi atamaları, özel metin ve ses odalı barış/yaptırım zirveleri.

### 🌐 Sohbet Çevirisi (isteğe bağlı)
* Yerel servislerle çalışır: LibreTranslate, llama.cpp sunucusu (ör. TranslateGemma) veya OpenAI uyumlu bir uç nokta. Ayrıntılar: [docs/translation.md](docs/translation.md).

### 🎫 Ticket ve 🛡️ Moderasyon
* Özel ticket kanalları, yetkili atama, `MC-TCK-NNNN` takip numaraları, sonuç DM'i ve kapanışta log kanalına UTF-8 `.txt` transkript.
* Küfür koruması ve kademeli susturma, tutanaklı sohbet sıfırlama.

## Kurulum

Gereksinimler: Python 3.10–3.13 ve bot kullanıcısı olan bir Discord uygulaması.

```bash
git clone https://github.com/TechnoDiance23/league-of-nations-bot.git
cd league-of-nations-bot
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # DISCORD_TOKEN değerini girin
python main.py
```

### Discord Developer Portal
1. **Bot → Privileged Gateway Intents** altında **Message Content Intent** açık olmalıdır (çeviri, sohbet koruması ve moderasyon mesaj metnini okur). **Server Members Intent** isteğe bağlıdır; `.env` içinde `ENABLE_PRIVILEGED_INTENTS=1` ile etkinleştirilir.
2. **OAuth2 → URL Generator:** `bot` ve `applications.commands` kapsamlarını seçin. `Administrator` yerine en az yetki ilkesine uygun izin listesi için [docs/installation.md](docs/installation.md) belgesine bakın.

### İlk sunucu kurulumu
Bot sunucuya katıldıktan sonra bir yönetici **`/otomatik-kurulum`** komutunu bir kez çalıştırır: kategoriler, roller, metin ve ses kanalları, izinler ve paneller otomatik kurulur. Botun dili `/bot-dili` ile seçilir.

## Yapılandırma

* `.env`: token, dil, izin verilen sunucular ve isteğe bağlı servis adresleri (`.env.example`).
* `config/bot.json`: marka adları, Şart kodu, rol adları, sunucuya özel kanal/kategori kimlikleri, çeviri odaları ve yönetişim kuralları. Şablon: `config/bot.example.json`. Ayrıntılar: [docs/configuration.md](docs/configuration.md).

Kaynak kodda artık sunucuya özel kanal veya kategori kimliği bulunmaz.

## Belgeler

* Komut listesi (Türkçe ve İngilizce adlarıyla): [docs/commands.md](docs/commands.md)
* Mimari: [docs/architecture.md](docs/architecture.md)
* Veri, gizlilik, yedekleme ve geri yükleme: [docs/operations.md](docs/operations.md)
* Değişiklik günlüğü: [CHANGELOG.md](CHANGELOG.md)

## Dil Desteği

Varsayılan dil İngilizcedir; Türkçe tam desteklenir. Türkçe Discord istemcileri komutları özgün Türkçe adlarıyla (`/oylama`, `/dava-ac` …), diğer tüm istemciler İngilizce adlarıyla (`/vote`, `/file-case` …) görür. Panel ve RP metinlerinin çoğu Türkçe/İngilizce iki dillidir.

## Lisans

Kaynak kodu [MIT Lisansı](LICENSE) ile yayımlanmıştır, © 2026 Mehmet Timur AKGÜL. Üçüncü taraf bileşenler ve isteğe bağlı harici modeller [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) dosyasında listelenmiştir. `docs/brand/` içindeki logo ve görseller MIT kapsamında değildir ([docs/brand/README.md](docs/brand/README.md)).
