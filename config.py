"""
config.py - Ortam değişkenleri ve global yapılandırma yöneticisi.
"""

from __future__ import annotations
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# .env dosyasını yükle
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)
else:
    load_dotenv()

# Riot Kimlik Bilgileri
RIOT_USERNAME: str = os.getenv("RIOT_USERNAME", "").strip()
RIOT_PASSWORD: str = os.getenv("RIOT_PASSWORD", "").strip()
RIOT_REGION: str = os.getenv("RIOT_REGION", "eu").strip().lower()

# Telegram Ayarları
TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
AUTHORIZED_CHAT_ID_STR: str = os.getenv("AUTHORIZED_CHAT_ID", "").strip()

try:
    AUTHORIZED_CHAT_ID: int = int(AUTHORIZED_CHAT_ID_STR) if AUTHORIZED_CHAT_ID_STR else 0
except ValueError:
    print(f"HATA: AUTHORIZED_CHAT_ID tamsayı (integer) olmalıdır. Girilen: '{AUTHORIZED_CHAT_ID_STR}'", file=sys.stderr)
    sys.exit(1)

# Bot Yöneticisi ve Çoklu Kullanıcı Ayarları
ADMIN_CHAT_ID: int = AUTHORIZED_CHAT_ID
ALLOW_ALL_USERS: bool = os.getenv("ALLOW_ALL_USERS", "true").strip().lower() in ("true", "1", "yes")


# API & Dil Ayarları
STORE_LANGUAGE: str = os.getenv("STORE_LANGUAGE", "tr-TR").strip()
COOKIES_FILE: Path = BASE_DIR / "cookies.json"

# Riot İstemci Platform Sabiti (Base64)
# Windows 10 x64 standart platform imzası
CLIENT_PLATFORM: str = (
    "ew0KCSJwbGF0Zm9ybVR5cGUiOiAiUEMiLA0KCSJwbGF0Zm9ybU9TIjogIldpbmRvd3MiLA0K"
    "CSJwbGF0Zm9ybU9TVmVyc2lvbiI6ICIxMC4wLjE5MDQyLjEuMjU2LjY0Yml0IiwNCgkicGxh"
    "dGZvcm1DaGlwc2V0IjogIlVua25vd24iDQp9"
)

# RSO API Sabitleri
AUTH_URL = "https://auth.riotgames.com/api/v1/authorization"
ENTITLEMENTS_URL = "https://entitlements.auth.riotgames.com/api/token/v1"
USERINFO_URL = "https://auth.riotgames.com/userinfo"
VALORANT_API_VERSION_URL = "https://valorant-api.com/v1/version"
VALORANT_API_ITEM_URL = "https://valorant-api.com/v1/weapons/skinlevels"

# API Sabitleri
VALORANT_API_BUNDLE_URL = "https://valorant-api.com/v1/bundles"
VALORANT_API_WEAPONS_URL = "https://valorant-api.com/v1/weapons"
VALORANT_API_PLAYERCARD_URL = "https://valorant-api.com/v1/playercards"
VALORANT_API_PLAYERTITLE_URL = "https://valorant-api.com/v1/playertitles"
VALORANT_API_BUDDY_URL = "https://valorant-api.com/v1/buddies/levels"
PAS_GEO_URL = "https://riot-geo.pas.si.riotgames.com/pas/v1/product/valorant"

# Envanter ve Eşya Sabitleri
SKIN_ENTITLEMENT_TYPE = "e7c63390-eda7-46e0-bb7a-a6abdacd2433"

# Para Birimi UUID'leri (valapidocs standardı)
VP_CURRENCY_ID = "85ad13f7-3d1b-5128-9eb2-7cd8ee0b5741"          # Valorant Points (VP)
RADIANITE_CURRENCY_ID = "e59aa87c-4cbf-517a-5983-6e81511be9b7"   # Radianite Points (RP)
KC_CURRENCY_ID = "85ca954a-41f2-ce94-9b45-8ca3dd39a00d"          # Kingdom Credits (KC)


def validate_config() -> None:
    """Temel konfigürasyon değişkenlerinin eksiksiz olduğunu doğrular."""
    missing = []
    if not RIOT_USERNAME:
        missing.append("RIOT_USERNAME")
    if not RIOT_PASSWORD:
        missing.append("RIOT_PASSWORD")
    if not TELEGRAM_BOT_TOKEN:
        missing.append("TELEGRAM_BOT_TOKEN")
    if not AUTHORIZED_CHAT_ID:
        missing.append("AUTHORIZED_CHAT_ID")
    
    if missing:
        print(f"HATA: .env dosyasında şu zorunlu alanlar eksik: {', '.join(missing)}", file=sys.stderr)
        print("Lütfen .env.example dosyasını referans alarak .env dosyanızı doldurun.", file=sys.stderr)
        sys.exit(1)
