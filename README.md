# 🎯 Valorant Günlük Mağaza Telegram Botu

Bilgisayarda Valorant istemcisinin açık olmasına gerek kalmadan, Riot Sign-On (RSO) kimlik doğrulama akışını kullanan ve Telegram üzerinden günlük mağazanızı, cüzdanınızı ve envanterinizi ileten **çoklu kullanıcı (multi-user)** destekli otomasyon botu.

---

## 🚀 Özellikler

- **Çoklu Kullanıcı (Multi-User) Desteği:** Her kullanıcı `/token` komutuyla kendi Riot hesabını bağlayabilir. Tokenlar ve veriler `data/users/<chat_id>/` altında tamamen izole saklanır.
- **Şifresiz Tarayıcı Girişi (`/token`):** Riot şifrenizi bota yazmanıza gerek kalmadan resmi Riot giriş sayfası üzerinden yönlendirme bağlantısı ile güvenli oturum açılır.
- **Cloudflare & Bot Koruması:** `curl_cffi` (`impersonate="chrome120"`) ile TLS parmak izi ve HTTP/2 denetimlerini aşar.
- **Dinamik Shard Tespiti:** Hesabınızın bulunduğu sunucu bölgesini (`EU`, `NA`, vb.) otomatik tespit eder.
- **Zengin Medya Grubu:** 4 günlük silah kaplamasını tek bir mesajda fotoğraflı Telegram albümü (`send_media_group`) olarak gönderir (`/magaza`).
- **Oyuncu Envanteri & Loadout:** Kuşanılmış silah skinlerini, uğurluklarını, oyuncu kartını, unvanını ve seviyesini gösterir (`/envanter`).
- **Skin Defteri:** Sahip olunan tüm silah skinlerini silahlara göre gruplayarak listeler (`/skindefteri`).
- **Canlı Cüzdan & Gece Pazarı:** VP, Radyanit (RP) ve Kingdom Credits (KC) bakiyenizi (`/cuzdan`) ve aktifse Gece Pazarı tekliflerinizi (`/gecepazari`) gösterir.
- **Aksesuar Mağazası:** Kingdom Credits ile satılan haftalık aksesuarları listeler (`/aksesuar`).
- **Otomatik Zamanlayıcı:** `APScheduler` ile her gece Türkiye saatiyle **03:01**'de günlük mağazayı otomatik iletir (`/bildirim` ile açılıp kapatılabilir).

---

## 🛠 Kurulum

### 1. Sanal Ortam (Virtual Environment) ve Bağımlılıklar
```bash
python3 -m venv venv

# Linux / macOS:
source venv/bin/activate

# Windows (PowerShell veya CMD):
venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Yapılandırma (`.env`)
Proje ana dizininde `.env` dosyası oluşturup aşağıdaki alanları doldurun:

```env
# Telegram Bot Yapılandırması (Zorunlu)
TELEGRAM_BOT_TOKEN=bot_tokeniniz
AUTHORIZED_CHAT_ID=admin_chat_id_numaraniz

# Çoklu Kullanıcı & Mağaza Ayarları (Opsiyonel)
ALLOW_ALL_USERS=true
RIOT_REGION=eu
STORE_LANGUAGE=tr-TR
```

- **`TELEGRAM_BOT_TOKEN`**: [@BotFather](https://t.me/BotFather) üzerinden aldığınız bot belirteci.
- **`AUTHORIZED_CHAT_ID`**: [@userinfobot](https://t.me/userinfobot) üzerinden öğrenebileceğiniz yönetici Telegram Chat ID'niz.
- **`ALLOW_ALL_USERS`**: `true` ise bota yazan herkes kendi hesabını bağlayabilir; `false` ise yalnızca `AUTHORIZED_CHAT_ID` kullanabilir.

---

## 🤖 Çalıştırma

### Doğrudan Python ile
```bash
python bot.py
```

### Docker ile
```bash
docker compose up -d --build
```

### Systemd Servisi ile (Linux)
Projede örnek `valobot.service` dosyası yer almaktadır. Servis kuruluysa:
```bash
sudo systemctl restart valobot
sudo systemctl status valobot
```

---

## 💬 Bot Komutları

- `/magaza` - Günlük 4 silah teklifini, kalan süreyi, öne çıkan paketi ve cüzdanı fotoğraflı albümle getirir.
- `/envanter` (veya `/loadout`) - Kuşanmış olduğunuz tüm silah skinlerini, uğurluklarını ve oyuncu kartı görselinizi getirir.
- `/skindefteri` (veya `/skins`) - Hesabınızda sahip olduğunuz tüm silah skinlerini silah türlerine göre listeler.
- `/cuzdan` - Anlık VP, RP ve Kingdom Credits bakiyenizi gösterir.
- `/aksesuar` - Kingdom Credits ile satın alınabilen haftalık aksesuar mağazanızı listeler.
- `/gecepazari` - Aktif dönemde Gece Pazarı indirimli skin tekliflerinizi listeler.
- `/token` (veya `/giris`) - Resmi Riot giriş bağlantısı alır ve oturumunuzu bağlar/yeniler.
- `/bildirim` - Gece 03:01 otomatik mağaza bildirimini açar veya kapatır.
- `/cikis` - Bağlı Riot hesabının oturumunu kapatır ve kayıtlı tokenları siler.
- `/durum` - Botun çalışma durumunu ve zamanlayıcısını kontrol eder.
- `/yardim` - Botun kullanımı hakkında bilgi verir.

---

## 🔒 Güvenlik Notları

- Bu bot **kesinlikle read-only** çalışır; hiçbir satın alma veya hesap ayarı değiştirme API'si çağırmaz.
- Riot şifreniz bota yazılmaz; oturum yalnızca resmi Riot yönlendirme bağlantısındaki `access_token` üzerinden alınır ve mesajınız sohbetten otomatik silinir.
- `.env`, `data/`, `*.db`, `tokens.json` ve `cookies.json` dosyaları `.gitignore` ile korunmaktadır; asla herkese açık ortamlarda paylaşmayın.
