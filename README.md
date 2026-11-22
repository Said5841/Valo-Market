# 🎯 Valorant Günlük Mağaza Telegram Botu

Bilgisayarda Valorant istemcisinin açık olmasına gerek kalmadan, Riot Sign-On (RSO) web kimlik doğrulama akışını taklit eden ve Telegram üzerinden günlük mağazanızı görsel albüm olarak ileten kişisel otomasyon botu.

---

## 🚀 Özellikler

- **Cloudflare & Bot Koruması:** `curl_cffi` kütüphanesi (`impersonate="chrome120"`) ile TLS parmak izi ve HTTP/2 denetimlerini sorunsuz aşar.
- **Akıllı Oturum Yönetimi:** Başarılı girişten sonra tokenları ve çerezleri kaydeder. Her çalıştığında şifre girmek yerine kayıtlı oturumla anında bağlanır.
- **Dinamik Shard Tespiti:** Hesabınızın bulunduğu sunucu bölgesini (`EU`, `NA`, vb.) otomatik tespit eder.
- **Zengin Medya Grubu:** 4 silah kaplamasını tek bir mesajda fotoğraflı Telegram albümü (`send_media_group`) olarak gönderir.
- **Oyuncu Envanteri & Loadout:** Kuşanılmış silah skinlerini, stillerini, uğurluklarını, oyuncu kartını, unvanını ve seviyesini fotoğraflı gösterir (`/envanter`).
- **Skin Defteri:** Sahip olunan tüm silah skinlerini silahlara göre gruplayarak listeler (`/skindefteri`).
- **Canlı Cüzdan & Gece Pazarı:** VP, RP ve Kingdom Credits bakiyenizi (`/cuzdan`) ve aktifse Gece Pazarı tekliflerinizi (`/gecepazari`) gösterir.
- **Aksesuar Mağazası:** Kingdom Credits ile satılan haftalık aksesuarları listeler (`/aksesuar`).
- **Otomatik Zamanlayıcı:** `APScheduler` ile her gece Türkiye saatiyle **03:01**'de yeni mağazanızı otomatik iletir.
- **Sıkı Güvenlik:** Sadece `.env` dosyasında izin verilen `AUTHORIZED_CHAT_ID` kullanıcısına yanıt verir; diğer istekleri yok sayar. Yalnızca **Okuma (Read-Only)** yapar.

---

## 🛠 Kurulum

### 1. Sanal Ortam (Virtual Environment) Oluşturun
```bash
python -m venv venv

# Windows (PowerShell veya CMD):
venv\Scripts\activate

# Linux / macOS:
source venv/bin/activate
```

### 2. Bağımlılıkları Yükleyin
```bash
pip install -r requirements.txt
```

### 3. Yapılandırma (`.env`)
`.env.example` dosyasını `.env` olarak kopyalayın:
```bash
copy .env.example .env
```

`.env` dosyasını açıp bilgilerinizi doldurun:
- **`RIOT_USERNAME`**: Riot kullanıcı adınız.
- **`RIOT_PASSWORD`**: Riot şifreniz.
- **`RIOT_REGION`**: Sunucunuz (Türkiye ve Avrupa için `eu`).
- **`TELEGRAM_BOT_TOKEN`**: [@BotFather](https://t.me/BotFather) üzerinden aldığınız bot belirteci.
- **`AUTHORIZED_CHAT_ID`**: [@userinfobot](https://t.me/userinfobot) botuna mesaj atarak öğrenebileceğiniz Telegram Chat ID'niz (Sayısal değer).

---

## 🔑 İlk Kurulum & 2FA Onayı (Önemli)

Eğer Riot hesabınızda 2FA (E-posta kodu) açıksa, botu arka planda başlatmadan önce tek seferlik şu komutu çalıştırın:

```bash
python riot_auth.py
```

1. Terminal sizden e-postanıza gelen 6 haneli kodu isteyecektir.
2. Kodu girdiğinizde oturum onaylanacak ve `cookies.json` oluşturulacaktır.
3. Bu işlemden sonra çerezler uzun süre geçerli kalır ve bir daha kod girmeniz gerekmez.

---

## 🤖 Botu Çalıştırma

```bash
python bot.py
```

## 🤖 Bot Komutları
- `/magaza` - Günlük 4 silah teklifini, kalan süreyi, öne çıkan paketi ve cüzdanı fotoğraflı albümle getirir.
- `/envanter` (veya `/loadout`) - Kuşanmış olduğunuz tüm silah skinlerini, stillerini, uğurluklarını ve oyuncu kartı görselinizi getirir.
- `/skindefteri` (veya `/skins`) - Hesabınızda sahip olduğunuz tüm silah skinlerini silah türlerine göre listeler.
- `/cuzdan` - Anlık VP, RP ve Kingdom Credits bakiyenizi gösterir.
- `/aksesuar` - Kingdom Credits ile satın alınabilen haftalık aksesuar mağazanızı listeler.
- `/gecepazari` - Aktif dönemde Gece Pazarı indirimli skin tekliflerinizi listeler.
- `/durum` - Botun çalışma durumunu ve zamanlayıcısını kontrol eder.

---

## 🔒 Güvenlik Notları
- Bu script **kesinlikle read-only** çalışır; hiçbir satın alma veya ayar değiştirme API'si çağırmaz.
- Tokenlar ve şifreler konsola veya Telegram mesajlarına asla yazdırılmaz.
- `.env` ve `cookies.json` dosyalarını asla GitHub veya halka açık yerlerde paylaşmayın (`.gitignore` dosyasına eklenmiştir).
