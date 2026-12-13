# 🎯 Valorant Store Telegram Bot (Valo-Market)

<p align="center">
  <a href="https://github.com/Said5841/Valo-Market/actions/workflows/ci.yml"><img src="https://github.com/Said5841/Valo-Market/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB.svg?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED.svg?logo=docker&logoColor=white" alt="Docker Ready">
</p>

<p align="center">
  <a href="#-türkçe">Türkçe</a> •
  <a href="#-english">English</a> •
  <a href="#-español">Español</a> •
  <a href="#-deutsch">Deutsch</a>
</p>

---

## 🇹🇷 Türkçe

Bilgisayarda Valorant istemcisinin açık olmasına gerek kalmadan, Riot Sign-On (RSO) kimlik doğrulama akışını kullanan ve Telegram üzerinden günlük mağazanızı, cüzdanınızı ve envanterinizi ileten **çoklu kullanıcı ve çoklu dil destekli** otomasyon botu.

### 🚀 Özellikler

- **Çoklu Dil Desteği:** Türkçe (`tr`), English (`en`), Español (`es`) ve Deutsch (`de`). Kullanıcı `/dil` komutuyla dilini anında değiştirebilir; klavye menüleri, Valorant API silah adları ve komut listesi seçilen dile göre otomatik uyarlanır.

### 🖥️ Masaüstü Uygulaması (Windows & Linux)

Telegram botu, Docker veya Python kurmadan doğrudan bilgisayarınızda kullanabileceğiniz grafik arayüzlü masaüstü uygulaması:

- **İndirme:** En güncel kurulum (**Setup / `.deb`**) veya taşınabilir (**Portable**) dosyalarını [Releases](https://github.com/Said5841/Valo-Market/releases/latest) sayfasından indirin. (`SHA256SUMS.txt` ile dosya bütünlüğünü doğrulayabilirsiniz.)
- **Windows:**
  - *Kurulumlu (Setup):* `Valo-Market-Setup-Windows-x64.exe` dosyasını çalıştırıp kurun (Başlat Menüsü + isteğe bağlı Masaüstü kısayolu + Kaldırıcı).
  - *Kurulumsuz (Portable):* `Valo-Market-Windows-x64.exe` dosyasını doğrudan çift tıklayın. *(Kod imzalama sertifikası olmadığı için ilk açılışta SmartScreen uyarısı çıkarsa **Ek bilgi → Yine de çalıştır** seçin.)*
- **Linux:**
  - *Kurulumlu (`.deb` — Ubuntu/Debian):* `sudo apt install ./Valo-Market-Linux-x64.deb` (gerekli WebKitGTK bağımlılıklarını otomatik kurar ve uygulama menüsüne ekler).
  - *Kurulumsuz (Portable):* WebKitGTK kurulu olduğundan emin olun (`sudo apt install libwebkit2gtk-4.1-0 gir1.2-webkit2-4.1`), ardından:
    ```bash
    chmod +x Valo-Market-Linux-x64
    ./Valo-Market-Linux-x64
    ```
- **Kaynaktan çalıştırma / derleme:**
  ```bash
  pip install -r desktop/requirements-desktop.txt
  python desktop/app.py          # Doğrudan çalıştır
  python desktop/build_desktop.py # Tek dosya binary üret
  ```
- **Çoklu Kullanıcı Mimarisi:** Her kullanıcı `/token` komutuyla kendi Riot hesabını bağlayabilir. Oturumlar `data/users/<chat_id>/` altında tamamen izole saklanır.
- **Şifresiz Tarayıcı Girişi (`/token`):** Riot şifrenizi bota yazmanıza gerek kalmadan resmi Riot giriş sayfası üzerinden yönlendirme linki ile güvenli oturum açılır.
- **Cloudflare & WAF Bypass:** `curl_cffi` (`impersonate="chrome120"`) ile TLS parmak izi ve HTTP/2 denetimlerini aşar.
- **Dinamik Shard Tespiti:** Hesabınızın bulunduğu sunucu bölgesini (`EU`, `NA`, vb.) otomatik tespit eder.
- **Zengin Medya Grubu:** 4 günlük silah kaplamasını tek bir mesajda fotoğraflı Telegram albümü (`send_media_group`) olarak gönderir (`/magaza`).
- **Oyuncu Envanteri & Loadout:** Kuşanılmış silah skinlerini, stillerini, uğurluklarını, oyuncu kartını, unvanını ve seviyesini gösterir (`/envanter`).
- **Skin Defteri:** Sahip olunan tüm silah skinlerini silahlara göre gruplayarak listeler (`/skindefteri`).
- **Canlı Cüzdan & Gece Pazarı:** VP, Radyanit (RP) ve Kingdom Credits (KC) bakiyenizi (`/cuzdan`) ve aktifse Gece Pazarı tekliflerinizi (`/gecepazari`) gösterir.
- **Aksesuar Mağazası:** Kingdom Credits ile satılan haftalık aksesuarları listeler (`/aksesuar`).
- **Otomatik Zamanlayıcı:** `APScheduler` ile her gece Türkiye saatiyle **03:01**'de günlük mağazayı otomatik iletir (`/bildirim` ile açılıp kapatılabilir).

### 🛠 Kurulum

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### `.env` Yapılandırması:
```env
TELEGRAM_BOT_TOKEN=bot_tokeniniz
AUTHORIZED_CHAT_ID=admin_chat_id_numaraniz
ALLOW_ALL_USERS=true
RIOT_REGION=eu
```

### 🤖 Çalıştırma
```bash
# Python ile:
python bot.py

# Docker ile:
docker compose up -d --build

# Systemd (Linux):
sudo systemctl restart valobot
```

### 💬 Komutlar (Türkçe)
- `/magaza` - Günlük 4 mağaza teklifini ve fiyatları fotoğraf albümüyle getirir.
- `/envanter` - Kuşanılmış skinler, uğurluklar ve oyuncu kartını gösterir.
- `/skindefteri` - Sahip olunan tüm skinlerin koleksiyonunu listeler.
- `/cuzdan` - VP, RP ve Kingdom Credits bakiyelerini gösterir.
- `/aksesuar` - Kingdom Credits aksesuar mağazasını listeler.
- `/gecepazari` - Gece Pazarı indirimli tekliflerini listeler.
- `/token` - Resmi Riot giriş linki alır ve oturumu bağlar.
- `/dil` - Bot dilini değiştirir (Türkçe, English, Español, Deutsch).
- `/bildirim` - 03:01 otomatik mağaza bildirimini açar/kapatır.
- `/cikis` - Bağlı Riot hesabının oturumunu kapatır ve tokenları siler.
- `/durum` - Botun çalışma durumunu ve zamanlayıcıyı kontrol eder.
- `/yardim` - Kullanım rehberini gösterir.

---

## 🇬🇧 English

A multi-user and multilingual Telegram bot that interacts with the Riot Sign-On (RSO) authorization flow to track your daily Valorant store, inventory, wallet, and Night Market without launching the game client.

### 🚀 Features

- **Multilingual Support:** English (`en`), Turkish (`tr`), Spanish (`es`), and German (`de`). Users can switch languages instantly with `/language`; menus, Valorant API skin names, and commands adapt dynamically.

### 🖥️ Desktop App (Windows & Linux)

Use Valo-Market directly on your computer with zero Telegram, Docker, or Python setup:

- **Download:** Grab the installer (**Setup / `.deb`**) or portable binary from the [latest release](https://github.com/Said5841/Valo-Market/releases/latest). Verify integrity with `SHA256SUMS.txt`.
- **Windows:**
  - *Installer (Setup):* Run `Valo-Market-Setup-Windows-x64.exe` (Start Menu shortcut, optional Desktop shortcut, clean uninstaller).
  - *Portable:* Run `Valo-Market-Windows-x64.exe` directly. *(Because open-source releases are unsigned, SmartScreen may warn on first launch — click **More info → Run anyway**.)*
- **Linux:**
  - *Installer (`.deb` — Ubuntu/Debian):* `sudo apt install ./Valo-Market-Linux-x64.deb` (automatically installs WebKitGTK dependencies and adds a desktop launcher).
  - *Portable:* Ensure WebKitGTK is installed (`sudo apt install libwebkit2gtk-4.1-0 gir1.2-webkit2-4.1`), then:
    ```bash
    chmod +x Valo-Market-Linux-x64
    ./Valo-Market-Linux-x64
    ```
- **Run / build from source:**
  ```bash
  pip install -r desktop/requirements-desktop.txt
  python desktop/app.py           # Run from source
  python desktop/build_desktop.py # Build standalone binary
  ```
- **Multi-User Architecture:** Each user can link their own Riot account via `/token`. Sessions are strictly isolated under `data/users/<chat_id>/`.
- **Passwordless Browser Authentication (`/token`):** No need to enter credentials into the bot. Log in via official Riot website and paste the redirect URL.
- **Cloudflare & Anti-Bot Bypass:** Uses `curl_cffi` (`impersonate="chrome120"`) to replicate authentic TLS client fingerprints.
- **Dynamic Shard Detection:** Automatically identifies your active game region (`EU`, `NA`, `AP`, `KR`, etc.).
- **Rich Media Groups:** Sends your 4 daily weapon skins as a clean, single Telegram photo album (`/store`).
- **Player Loadout & Profile:** Displays equipped skins, chromas, buddies, player card, title, and account level (`/inventory`).
- **Collection Book:** Lists all owned weapon skins categorized by firearm (`/collection`).
- **Live Wallet & Night Market:** Checks VP, Radianite (RP), Kingdom Credits (KC) (`/wallet`), and active Night Market discounts (`/nightmarket`).
- **Accessory Store:** Shows weekly Kingdom Credits cosmetic offers (`/accessory`).
- **Automated Daily Notification:** APScheduler sends updated store offers every night at **03:01 UTC+3** (`/notify`).

### 🛠 Setup

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### `.env` Configuration:
```env
TELEGRAM_BOT_TOKEN=your_bot_token
AUTHORIZED_CHAT_ID=your_admin_chat_id
ALLOW_ALL_USERS=true
RIOT_REGION=eu
```

### 🤖 Running
```bash
# Direct Python:
python bot.py

# Docker Compose:
docker compose up -d --build

# Systemd Service:
sudo systemctl restart valobot
```

### 💬 Bot Commands (English)
- `/store` - View daily 4 featured weapon skins and VP prices in a photo album.
- `/inventory` - View equipped weapons, buddies, and player card.
- `/collection` - View full collection of all owned skins.
- `/wallet` - Check VP, Radianite, and Kingdom Credits balances.
- `/accessory` - Check weekly Accessory Store items.
- `/nightmarket` - View personal Night Market discounts.
- `/token` - Obtain official Riot login link and link/refresh session.
- `/language` - Change bot language (English, Turkish, Spanish, German).
- `/notify` - Toggle daily store notification.
- `/logout` - Log out and securely erase stored tokens.
- `/status` - Check bot status and scheduler info.
- `/help` - Show user guide and help.

---

## 🇪🇸 Español

Un bot de Telegram multiusuario y multilingüe que interactúa con el flujo de autenticación de Riot Sign-On (RSO) para consultar tu tienda diaria de Valorant, inventario, billetera y Mercado Nocturno sin necesidad de abrir el juego.

### 🚀 Características

- **Soporte Multilingüe:** Español (`es`), Inglés (`en`), Turco (`tr`) y Alemán (`de`). Cambia el idioma en cualquier momento con `/idioma`; los menús, nombres de skins de la API de Valorant y la lista de comandos se adaptan al instante.
- **Arquitectura Multiusuario:** Cada usuario puede vincular su propia cuenta de Riot con el comando `/token`. Las sesiones se guardan de forma aislada en `data/users/<chat_id>/`.
- **Autenticación Segura vía Navegador (`/token`):** No necesitas escribir tu contraseña en el bot. Inicias sesión en la web oficial de Riot y pegas el enlace de redirección.
- **Protección Cloudflare & WAF:** Usa `curl_cffi` (`impersonate="chrome120"`) para replicar la huella TLS de Chrome y evitar bloqueos.
- **Detección Dinámica de Región:** Detecta automáticamente el servidor de tu cuenta (`EU`, `NA`, `LATAM`, etc.).
- **Álbum de Fotos Enriquecido:** Envía las 4 ofertas diarias de skins como un único álbum fotográfico en Telegram (`/tienda`).
- **Inventario y Perfil:** Muestra las armas equipadas, accesorios, tarjeta de jugador, título y nivel de cuenta (`/inventario`).
- **Colección de Skins:** Lista todas las skins en propiedad agrupadas por arma (`/coleccion`).
- **Billetera y Mercado Nocturno:** Consulta balances de VP, Radianita (RP), Kingdom Credits (KC) (`/billetera`) y ofertas del Mercado Nocturno (`/mercadonocturno`).
- **Tienda de Accesorios:** Muestra cosméticos semanales que se pueden comprar con Kingdom Credits (`/accesorios`).
- **Notificación Diaria Automática:** Envía las nuevas ofertas de la tienda cada noche de forma programada (`/notificaciones`).

### 🛠 Instalación

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### Configuración `.env`:
```env
TELEGRAM_BOT_TOKEN=tu_token_de_bot
AUTHORIZED_CHAT_ID=tu_chat_id_de_administrador
ALLOW_ALL_USERS=true
RIOT_REGION=eu
```

### 🤖 Ejecución
```bash
# Python directo:
python bot.py

# Con Docker:
docker compose up -d --build

# Servicio Systemd:
sudo systemctl restart valobot
```

### 💬 Comandos del Bot (Español)
- `/tienda` - Consulta las 4 skins diarias y sus precios en un álbum.
- `/inventario` - Muestra tu equipamiento actual, tarjeta y nivel.
- `/coleccion` - Colección completa de skins obtenidas.
- `/billetera` - Saldo de VP, Radianita y Kingdom Credits.
- `/accesorios` - Tienda de accesorios semanales.
- `/mercadonocturno` - Descuentos activos del Mercado Nocturno.
- `/token` - Obtener enlace oficial de inicio de sesión de Riot y vincular cuenta.
- `/idioma` - Cambiar idioma del bot (Español, English, Türkçe, Deutsch).
- `/notificaciones` - Activar o desactivar notificaciones diarias.
- `/salir` - Cerrar sesión y eliminar tokens guardados.
- `/estado` - Estado del bot y del programador de tareas.
- `/ayuda` - Guía de uso y ayuda.

---

## 🇩🇪 Deutsch

Ein mehrbenutzerfähiger und mehrsprachiger Telegram-Bot, der den Riot Sign-On (RSO) Authentifizierungsfluss nutzt, um deinen täglichen Valorant-Shop, dein Inventar, Guthaben und den Nachtmarkt abzufragen, ohne das Spiel starten zu müssen.

### 🚀 Funktionen

- **Mehrsprachigkeit:** Deutsch (`de`), Englisch (`en`), Spanisch (`es`) und Türkisch (`tr`). Die Sprache kann jederzeit über `/sprache` geändert werden; Menüs, Waffen-Skin-Namen der Valorant-API und Befehle passen sich automatisch an.
- **Mehrbenutzer-Unterstützung:** Jeder Benutzer kann über `/token` seinen eigenen Riot-Account verknüpfen. Sitzungen werden isoliert unter `data/users/<chat_id>/` gespeichert.
- **Passwortlose Browser-Anmeldung (`/token`):** Keine Passworteingabe im Bot erforderlich. Einfach über die offizielle Riot-Website einloggen und den Weiterleitungslink senden.
- **Cloudflare & WAF-Bypass:** Nutzt `curl_cffi` (`impersonate="chrome120"`), um echte TLS-Fingerabdrücke zu simulieren.
- **Automatische Shard-Erkennung:** Erkennt automatisch deine Spielregion (`EU`, `NA`, etc.).
- **Fotoalbum-Vorschau:** Sendet die 4 täglichen Waffen-Skins als übersichtliches Telegram-Fotoalbum (`/shop`).
- **Spieler-Ausrüstung & Profil:** Zeigt ausgerüstete Skins, Talismane, Spielerkarte, Titel und Account-Level an (`/ausruestung`).
- **Skin-Sammlung:** Listet alle Skins auf, die sich in deinem Besitz befinden, sortiert nach Waffentyp (`/sammlung`).
- **Live-Guthaben & Nachtmarkt:** Ruft VP, Radianit-Punkte (RP) und Kingdom Credits (KC) ab (`/guthaben`) sowie Nachtmarkt-Angebote (`/nachtmarkt`).
- **Zubehör-Shop:** Listet wöchentliche Accessoires auf, die mit Kingdom Credits erhältlich sind (`/zubehoer`).
- **Automatische Benachrichtigungen:** Sendet jede Nacht automatisch die neuen Shop-Angebote per Scheduler (`/benachrichtigung`).

### 🛠 Installation

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### `.env`-Konfiguration:
```env
TELEGRAM_BOT_TOKEN=dein_bot_token
AUTHORIZED_CHAT_ID=deine_admin_chat_id
ALLOW_ALL_USERS=true
RIOT_REGION=eu
```

### 🤖 Starten
```bash
# Direkt mit Python:
python bot.py

# Mit Docker:
docker compose up -d --build

# Als Systemd-Dienst:
sudo systemctl restart valobot
```

### 💬 Bot-Befehle (Deutsch)
- `/shop` - Tägliche 4 Shop-Angebote mit Preisen als Fotoalbum ansehen.
- `/ausruestung` - Aktuell ausgerüstete Skins, Talismane und Spielerkarte anzeigen.
- `/sammlung` - Gesamte Skin-Sammlung auflisten.
- `/guthaben` - VP-, Radianit- und Kingdom Credits-Guthaben abfragen.
- `/zubehoer` - Wöchentlichen Zubehör-Shop anzeigen.
- `/nachtmarkt` - Angebote aus dem Nachtmarkt anzeigen.
- `/token` - Offiziellen Riot-Login-Link abrufen und Sitzung verknüpfen.
- `/sprache` - Bot-Sprache ändern (Deutsch, English, Español, Türkçe).
- `/benachrichtigung` - Tägliche Shop-Benachrichtigung ein-/ausschalten.
- `/abmelden` - Abmelden und gespeicherte Tokens sicher löschen.
- `/status` - Status des Bots und Schedulers prüfen.
- `/hilfe` - Hilfe und Bedienungsanleitung aufrufen.

---

## ⚠️ Disclaimer & License

- **Disclaimer:** This project is not affiliated with, endorsed by, or officially connected to Riot Games or Valorant. It uses undocumented Riot Sign-On (RSO) and Valorant Client APIs for educational and personal use only. Use at your own risk.
- **Security Note:** By default, `ALLOW_ALL_USERS=true` allows any Telegram user to link their own Riot account via `/token`. Set `ALLOW_ALL_USERS=false` in `.env` if you want to restrict the bot strictly to `AUTHORIZED_CHAT_ID`.
- **License:** Distributed under the [MIT License](LICENSE).

