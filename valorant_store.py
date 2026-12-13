"""
valorant_store.py - Valorant Mağaza, Paket, Cüzdan, Gece Pazarı ve Envanter / Loadout Çekme Motoru.
valapidocs.techchrism.me ve ValorantClientAPI standartlarına tam uyumludur.
"""

from __future__ import annotations
import base64
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Dict, Any
from curl_cffi import requests

import config
from riot_auth import RiotAuthClient, RiotTokens

logger = logging.getLogger("ValorantStore")


@dataclass
class WalletInfo:
    vp: int = 0
    radianite: int = 0
    kingdom_credits: int = 0


@dataclass
class StoreItem:
    uuid: str
    name: str
    icon_url: str
    price: Optional[int] = None


@dataclass
class BundleInfo:
    uuid: str
    name: str
    icon_url: str
    price: int
    remaining_seconds: int


@dataclass
class NightMarketItem:
    uuid: str
    name: str
    icon_url: str
    original_price: int
    discounted_price: int
    discount_percent: int


@dataclass
class AccessoryItem:
    uuid: str
    name: str
    item_type_name: str
    icon_url: str
    price: int
    item_type_id: str = ""


@dataclass
class StoreResult:
    items: List[StoreItem]
    remaining_seconds: int
    wallet: Optional[WalletInfo] = None
    bundle: Optional[BundleInfo] = None
    night_market: Optional[List[NightMarketItem]] = None
    accessory_store: Optional[List[AccessoryItem]] = None
    accessory_remaining_seconds: int = 0
    shard: str = "eu"


@dataclass
class EquippedGun:
    weapon_name: str
    category: str
    skin_name: str
    icon_url: Optional[str] = None
    charm_name: Optional[str] = None


@dataclass
class PlayerLoadoutResult:
    player_name: str
    account_level: int
    player_card_name: str
    player_card_image: str
    player_title: str
    guns: List[EquippedGun]
    total_owned_skins: int
    shard: str


CATEGORY_TITLES = {
    "EEquippableCategory::Melee": "🗡️ BIÇAK / YAKIN DÖVÜŞ",
    "EEquippableCategory::Rifle": "🔫 TÜFEKLER",
    "EEquippableCategory::Sniper": "🎯 DÜRBÜNLÜ TÜFEKLER",
    "EEquippableCategory::Sidearm": "🔫 TABANCALAR",
    "EEquippableCategory::SMG": "⚡ HAFİF MAKİNELİ (SMG)",
    "EEquippableCategory::Shotgun": "💣 POMPALI TÜFEKLER",
    "EEquippableCategory::Heavy": "💥 AĞIR SİLAHLAR",
}

CATEGORY_ORDER = {
    "EEquippableCategory::Melee": 1,
    "EEquippableCategory::Rifle": 2,
    "EEquippableCategory::Sniper": 3,
    "EEquippableCategory::Sidearm": 4,
    "EEquippableCategory::SMG": 5,
    "EEquippableCategory::Shotgun": 6,
    "EEquippableCategory::Heavy": 7,
}


class ValorantStoreClient:
    # Dil bazlı valorant-api.com silah ve skin önbelleği: { "tr-TR": {...}, "en-US": {...} }
    _shared_weapons_caches: Dict[str, Dict[str, Any]] = {}
    _shared_buddies_caches: Dict[str, Dict[str, str]] = {}
    _shard_cache: Dict[str, str] = {}
    _card_cache: Dict[tuple[str, str], tuple[str, str]] = {}
    _title_cache: Dict[tuple[str, str], str] = {}
    _accessory_cache: Dict[tuple[str, str, str], tuple[str, str, str]] = {}
    _client_version_cache: Optional[tuple[str, float]] = None

    def __init__(
        self,
        auth_client: Optional[RiotAuthClient] = None,
        user_id: Optional[int | str] = None,
        language: str = "tr-TR",
        cache_dir: Optional[Path] = None,
    ):
        if auth_client:
            self.auth_client = auth_client
        elif user_id is not None:
            self.auth_client = RiotAuthClient(user_id=user_id)
        else:
            self.auth_client = RiotAuthClient()

        self.language = language
        self.cache_dir = Path(cache_dir) if cache_dir is not None else None
        if self.cache_dir is not None:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session(impersonate="chrome120")

    def _read_disk_cache(self, filename: str, ttl_seconds: int = 86400) -> Optional[Any]:
        if self.cache_dir is None:
            return None
        path = self.cache_dir / filename
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and payload.get("expires_at", 0) > time.time():
                return payload.get("data")
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return None
        return None

    def _write_disk_cache(self, filename: str, data: Any, ttl_seconds: int = 86400) -> None:
        if self.cache_dir is None:
            return
        try:
            path = self.cache_dir / filename
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps({"expires_at": time.time() + ttl_seconds, "data": data}, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as e:
            logger.debug(f"Disk önbelleği yazılamadı ({filename}): {e}")

    def _get_player_shard(self, tokens: RiotTokens) -> str:
        """valapidocs standartlarına göre kullanıcının canlı oyun bölgesini (shard) otomatik tespit eder."""
        if tokens.puuid in ValorantStoreClient._shard_cache:
            return ValorantStoreClient._shard_cache[tokens.puuid]
        try:
            resp = self.session.put(
                config.PAS_GEO_URL,
                headers={
                    "Authorization": f"Bearer {tokens.access_token}",
                    "Content-Type": "application/json"
                },
                json={"id_token": tokens.id_token},
                timeout=10
            )
            if resp.status_code == 200:
                affinities = resp.json().get("affinities", {})
                live_shard = affinities.get("live")
                if live_shard:
                    ValorantStoreClient._shard_cache[tokens.puuid] = live_shard
                    logger.info(f"Hesap sunucu bölgesi (shard) otomatik tespit edildi: {live_shard}")
                    return live_shard
        except Exception as e:
            logger.warning(f"Bölge tespiti yapılamadı, varsayılan kullanılacak: {e}")
        return config.RIOT_REGION or "eu"

    def _get_riot_client_version(self) -> str:
        """valorant-api.com üzerinden dinamik olarak güncel istemci sürümünü çeker (1 saat önbellekli)."""
        cached = ValorantStoreClient._client_version_cache
        if cached and cached[1] > time.time():
            return cached[0]
        try:
            resp = self.session.get(config.VALORANT_API_VERSION_URL, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                client_version = data.get("data", {}).get("riotClientVersion")
                if client_version:
                    ValorantStoreClient._client_version_cache = (client_version, time.time() + 3600)
                    return client_version
        except Exception as e:
            logger.warning(f"Dinamik istemci sürümü alınamadı, fallback kullanılacak: {e}")

        return "release-09.07-shipping-1-2940250"

    def _get_skin_details(self, skin_level_uuid: str) -> tuple[str, str]:
        """Önce bellek/disk önbelleğinden, yoksa valorant-api.com üzerinden skin adını ve görselini çeker."""
        cache = self._get_weapons_data()
        skin_info = cache.get("skin_map", {}).get(skin_level_uuid.lower())
        if skin_info and skin_info.get("skin"):
            return skin_info["skin"], skin_info.get("icon") or ""

        url = f"{config.VALORANT_API_ITEM_URL}/{skin_level_uuid}?language={self.language}"
        try:
            resp = self.session.get(url, timeout=10)
            if resp.status_code == 200:
                data = resp.json().get("data", {})
                name = data.get("displayName", "Bilinmeyen Skin")
                icon = data.get("displayIcon") or ""
                return name, icon
        except Exception as e:
            logger.warning(f"Skin detayı alınamadı ({skin_level_uuid}): {e}")

        return "Bilinmeyen Silah Skini", ""

    def _get_bundle_details(self, bundle_uuid: str) -> tuple[str, str]:
        """valorant-api.com üzerinden koleksiyon paketi adını ve görselini çeker."""
        url = f"{config.VALORANT_API_BUNDLE_URL}/{bundle_uuid}?language={self.language}"
        try:
            resp = self.session.get(url, timeout=10)
            if resp.status_code == 200:
                data = resp.json().get("data", {})
                name = data.get("displayName", "Öne Çıkan Paket")
                icon = data.get("displayIcon") or data.get("verticalPromoImage") or ""
                return name, icon
        except Exception as e:
            logger.warning(f"Paket detayı alınamadı ({bundle_uuid}): {e}")
        
        return "Öne Çıkan Paket", ""

    def _get_accessory_details(self, item_type_id: str, item_id: str) -> tuple[str, str, str]:
        """Aksesuar mağazası eşyasının (kart, unvan, sprey, uğurluk) türünü, adını ve görselini çeker."""
        type_key = (item_type_id or "").lower()
        cache_key = (self.language, type_key, (item_id or "").lower())
        if cache_key in ValorantStoreClient._accessory_cache:
            return ValorantStoreClient._accessory_cache[cache_key]

        localized_labels = {
            "tr-TR": {"card": "Oyuncu Kartı", "title": "Unvan", "buddy": "Silah Uğurluğu", "spray": "Sprey", "fallback": "Aksesuar"},
            "en-US": {"card": "Player Card", "title": "Player Title", "buddy": "Gun Buddy", "spray": "Spray", "fallback": "Accessory"},
            "es-ES": {"card": "Tarjeta de Jugador", "title": "Título", "buddy": "Amuleto", "spray": "Grafiti", "fallback": "Accesorio"},
            "de-DE": {"card": "Spielerkarte", "title": "Titel", "buddy": "Talisman", "spray": "Spray", "fallback": "Zubehör"},
        }
        labels = localized_labels.get(self.language, localized_labels["en-US"])

        # Official Riot ItemTypeID UUIDs (+ legacy aliases for safety)
        type_map = {
            "3f296c07-64c3-494c-923b-fe692a4fa1bd": (labels["card"], "playercards"),
            "dd3bf334-87f3-40bd-b043-682a57a8dc3a": (labels["buddy"], "buddies/levels"),
            "d5f120f8-ff8c-4aac-92ea-f2b5acbe9475": (labels["spray"], "sprays"),
            "de7caa6b-adf7-4588-bbd1-143831e786c6": (labels["title"], "playertitles"),
            # Legacy fallback aliases
            "dbe8757a-9e92-4ed4-b39f-9dfc589691d4": (labels["card"], "playercards"),
            "de7da847-4d01-4e42-99ab-62404e49405b": (labels["title"], "playertitles"),
            "0e38b510-41a5-402a-9418-4228965f3f0a": (labels["buddy"], "buddies/levels"),
            "d354c595-4ccf-4c60-ab10-e6eead5923ca": (labels["spray"], "sprays"),
        }

        def _extract_name_and_icon(api_path: str, data: dict) -> tuple[str, str]:
            name = data.get("displayName") or data.get("titleText") or labels["fallback"]
            if api_path == "playercards":
                icon = data.get("largeArt") or data.get("wideArt") or data.get("displayIcon") or ""
            elif api_path == "sprays":
                icon = data.get("fullTransparentIcon") or data.get("fullIcon") or data.get("displayIcon") or ""
            elif api_path == "playertitles":
                icon = ""
            else:
                icon = data.get("displayIcon") or ""
            return name, icon

        if type_key in type_map:
            candidates = [type_map[type_key]]
        else:
            candidates = [
                (labels["card"], "playercards"),
                (labels["spray"], "sprays"),
                (labels["buddy"], "buddies/levels"),
                (labels["title"], "playertitles"),
            ]

        for label, api_path in candidates:
            url = f"https://valorant-api.com/v1/{api_path}/{item_id}?language={self.language}"
            try:
                resp = self.session.get(url, timeout=10)
                if resp.status_code == 200:
                    data = resp.json().get("data", {})
                    if data:
                        name, icon = _extract_name_and_icon(api_path, data)
                        result = (label, name, icon)
                        ValorantStoreClient._accessory_cache[cache_key] = result
                        return result
            except Exception as e:
                logger.warning(f"Aksesuar detayı alınamadı ({api_path}/{item_id}): {e}")

        return labels["fallback"], labels["fallback"], ""

    def _get_weapons_data(self) -> Dict[str, Any]:
        """valorant-api.com üzerinden tüm silah, skin ve chroma verilerini dil bazlı bellek/disk önbelleğe alır."""
        if self.language in ValorantStoreClient._shared_weapons_caches:
            return ValorantStoreClient._shared_weapons_caches[self.language]

        disk_name = f"weapons_{self.language}.json"
        disk_data = self._read_disk_cache(disk_name, ttl_seconds=86400)
        if isinstance(disk_data, dict) and "weapon_map" in disk_data and "skin_map" in disk_data:
            ValorantStoreClient._shared_weapons_caches[self.language] = disk_data
            return disk_data

        try:
            url = f"{config.VALORANT_API_WEAPONS_URL}?language={self.language}"
            resp = self.session.get(url, timeout=12)
            if resp.status_code == 200:
                weapons_list = resp.json().get("data", [])
                weapon_map = {}
                skin_map = {}
                for w in weapons_list:
                    w_name = w.get("displayName", "Bilinmeyen Silah")
                    w_cat = w.get("category", "")
                    weapon_map[w.get("uuid", "").lower()] = {
                        "name": w_name,
                        "category": w_cat
                    }
                    for skin in w.get("skins", []):
                        for lvl in skin.get("levels", []):
                            skin_map[lvl.get("uuid", "").lower()] = {
                                "weapon": w_name,
                                "category": w_cat,
                                "skin": lvl.get("displayName", w_name),
                                "icon": lvl.get("displayIcon")
                            }
                        for chr in skin.get("chromas", []):
                            skin_map[chr.get("uuid", "").lower()] = {
                                "weapon": w_name,
                                "category": w_cat,
                                "skin": chr.get("displayName", w_name),
                                "icon": chr.get("fullRender") or chr.get("displayIcon")
                            }
                payload = {"weapon_map": weapon_map, "skin_map": skin_map}
                ValorantStoreClient._shared_weapons_caches[self.language] = payload
                self._write_disk_cache(disk_name, payload, ttl_seconds=86400)
                return payload
        except Exception as e:
            logger.warning(f"Silah verisi önbelleği alınamadı ({self.language}): {e}")

        return {"weapon_map": {}, "skin_map": {}}

    def _get_buddies_data(self) -> Dict[str, str]:
        """Tüm silah uğurluklarını tek istekte çekip dil bazlı bellek/disk önbelleğe alır."""
        if self.language in ValorantStoreClient._shared_buddies_caches:
            return ValorantStoreClient._shared_buddies_caches[self.language]

        disk_name = f"buddies_{self.language}.json"
        disk_data = self._read_disk_cache(disk_name, ttl_seconds=86400)
        if isinstance(disk_data, dict):
            ValorantStoreClient._shared_buddies_caches[self.language] = disk_data
            return disk_data

        try:
            url = f"https://valorant-api.com/v1/buddies?language={self.language}"
            resp = self.session.get(url, timeout=12)
            if resp.status_code == 200:
                buddy_map: Dict[str, str] = {}
                for buddy in resp.json().get("data", []):
                    b_name = buddy.get("displayName") or ""
                    for lvl in buddy.get("levels", []):
                        lvl_uuid = (lvl.get("uuid") or "").lower()
                        if lvl_uuid:
                            buddy_map[lvl_uuid] = b_name or lvl.get("displayName") or ""
                ValorantStoreClient._shared_buddies_caches[self.language] = buddy_map
                self._write_disk_cache(disk_name, buddy_map, ttl_seconds=86400)
                return buddy_map
        except Exception as e:
            logger.warning(f"Uğurluk önbelleği alınamadı ({self.language}): {e}")

        return {}

    def _decode_player_name(self, id_token: str) -> str:
        """id_token JWT payload'ından oyuncu adını ve etiketini (Riot ID) çözer."""
        try:
            parts = id_token.split(".")
            if len(parts) >= 2:
                payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
                data = json.loads(base64.b64decode(payload_b64).decode("utf-8"))
                acct = data.get("acct", {})
                game_name = acct.get("game_name")
                tag_line = acct.get("tag_line")
                if game_name and tag_line:
                    return f"{game_name}#{tag_line}"
                elif game_name:
                    return game_name
        except Exception as e:
            logger.debug(f"Oyuncu adı çözülemedi: {e}")
        return "Valorant Oyuncusu"

    def _get_player_card(self, card_uuid: str) -> tuple[str, str]:
        """Oyuncu kartı adını ve büyük görselini çeker (dil + UUID önbellekli)."""
        default_art = "https://media.valorant-api.com/playercards/920957bd-4517-2e67-3402-92a0b782c678/largeart.png"
        if not card_uuid:
            return ("Standart Kart", default_art)
        cache_key = (self.language, card_uuid.lower())
        if cache_key in ValorantStoreClient._card_cache:
            return ValorantStoreClient._card_cache[cache_key]
        try:
            url = f"{config.VALORANT_API_PLAYERCARD_URL}/{card_uuid}?language={self.language}"
            resp = self.session.get(url, timeout=8)
            if resp.status_code == 200:
                data = resp.json().get("data", {})
                result = (
                    data.get("displayName", "Standart Kart"),
                    data.get("largeArt") or data.get("wideArt") or default_art
                )
                ValorantStoreClient._card_cache[cache_key] = result
                return result
        except Exception as e:
            logger.warning(f"Oyuncu kartı bilgisi alınamadı: {e}")
        return ("Standart Kart", default_art)

    def _get_player_title(self, title_uuid: str) -> str:
        """Oyuncu unvanını çeker (dil + UUID önbellekli)."""
        if not title_uuid:
            return ""
        cache_key = (self.language, title_uuid.lower())
        if cache_key in ValorantStoreClient._title_cache:
            return ValorantStoreClient._title_cache[cache_key]
        try:
            url = f"{config.VALORANT_API_PLAYERTITLE_URL}/{title_uuid}?language={self.language}"
            resp = self.session.get(url, timeout=8)
            if resp.status_code == 200:
                title = resp.json().get("data", {}).get("titleText", "")
                ValorantStoreClient._title_cache[cache_key] = title
                return title
        except Exception:
            pass
        return ""

    def _get_buddy_details(self, buddy_level_uuid: str) -> Optional[str]:
        """Uğurluk (charm) adını önce toplu önbellekten, yoksa tekil istekten çeker."""
        if not buddy_level_uuid:
            return None
        buddies_map = self._get_buddies_data()
        cached_name = buddies_map.get(buddy_level_uuid.lower())
        if cached_name:
            return cached_name
        try:
            url = f"{config.VALORANT_API_BUDDY_URL}/{buddy_level_uuid}?language={self.language}"
            resp = self.session.get(url, timeout=5)
            if resp.status_code == 200:
                return resp.json().get("data", {}).get("displayName")
        except Exception:
            pass
        return None

    def _get_account_level(self, shard: str, puuid: str, headers: dict) -> int:
        """Oyuncunun gerçek hesap seviyesini account-xp API'sinden çeker."""
        try:
            url = f"https://pd.{shard}.a.pvp.net/account-xp/v1/players/{puuid}"
            resp = self.session.get(url, headers=headers, timeout=8)
            if resp.status_code == 200:
                return resp.json().get("Progress", {}).get("Level", 0)
        except Exception as e:
            logger.debug(f"Hesap seviyesi alınamadı: {e}")
        return 0

    def _get_total_owned_skins(self, shard: str, puuid: str, headers: dict) -> int:
        """Oyuncunun sahip olduğu toplam silah skin adedini çeker."""
        try:
            url = f"https://pd.{shard}.a.pvp.net/store/v1/entitlements/{puuid}/{config.SKIN_ENTITLEMENT_TYPE}"
            resp = self.session.get(url, headers=headers, timeout=8)
            if resp.status_code == 200:
                return len(resp.json().get("Entitlements", []))
        except Exception as e:
            logger.debug(f"Sahip olunan skinler alınamadı: {e}")
        return 0

    def fetch_wallet(
        self,
        tokens: Optional[RiotTokens] = None,
        shard: Optional[str] = None,
        retry_on_auth_fail: bool = True
    ) -> WalletInfo:
        """Kullanıcının cüzdan bakiyesini (VP, RP, KC) çeker."""
        if tokens is None:
            tokens = self.auth_client.authenticate()
        if shard is None:
            shard = self._get_player_shard(tokens)
        client_version = self._get_riot_client_version()

        headers = {
            "Authorization": f"Bearer {tokens.access_token}",
            "X-Riot-Entitlements-JWT": tokens.entitlements_token,
            "X-Riot-ClientVersion": client_version,
            "X-Riot-ClientPlatform": config.CLIENT_PLATFORM,
        }
        wallet_url = f"https://pd.{shard}.a.pvp.net/store/v1/wallet/{tokens.puuid}"
        resp = self.session.get(wallet_url, headers=headers, timeout=10)

        if resp.status_code in (401, 403) and retry_on_auth_fail:
            logger.warning("Cüzdan isteği yetki hatası (401/403) aldı. Oturum yenileniyor...")
            if self.auth_client.tokens_path.exists():
                try:
                    self.auth_client.tokens_path.unlink()
                except Exception:
                    pass
            return self.fetch_wallet(tokens=None, shard=shard, retry_on_auth_fail=False)

        if resp.status_code == 200:
            balances = resp.json().get("Balances", {})
            return WalletInfo(
                vp=balances.get(config.VP_CURRENCY_ID, 0),
                radianite=balances.get(config.RADIANITE_CURRENCY_ID, 0),
                kingdom_credits=balances.get(config.KC_CURRENCY_ID, 0)
            )
        raise RuntimeError(f"Cüzdan verisi alınamadı. HTTP {resp.status_code}: {resp.text}")

    def fetch_raw_loadout(self, retry_on_auth_fail: bool = True) -> Dict[str, Any]:
        """Dil bağımsız ham loadout verisini Riot API'sinden tek seferde çeker."""
        tokens: RiotTokens = self.auth_client.authenticate()
        shard = self._get_player_shard(tokens)
        client_version = self._get_riot_client_version()

        headers = {
            "Authorization": f"Bearer {tokens.access_token}",
            "X-Riot-Entitlements-JWT": tokens.entitlements_token,
            "X-Riot-ClientVersion": client_version,
            "X-Riot-ClientPlatform": config.CLIENT_PLATFORM,
        }

        loadout_url = f"https://pd.{shard}.a.pvp.net/personalization/v3/players/{tokens.puuid}/playerloadout"
        logger.info(f"Kullanıcı envanter/loadout verisi çekiliyor: {loadout_url}")
        resp = self.session.get(loadout_url, headers=headers, timeout=15)

        if resp.status_code in (401, 403) and retry_on_auth_fail:
            logger.warning("Loadout isteği yetki hatası (401/403) aldı. Oturum baştan yenileniyor...")
            if self.auth_client.tokens_path.exists():
                try:
                    self.auth_client.tokens_path.unlink()
                except Exception:
                    pass
            return self.fetch_raw_loadout(retry_on_auth_fail=False)

        if resp.status_code != 200:
            raise RuntimeError(f"Loadout verisi alınamadı. HTTP {resp.status_code}: {resp.text}")

        loadout_data = resp.json()
        identity_data = loadout_data.get("Identity", {})
        guns = [
            {
                "gun_uuid": (g.get("ID") or "").lower(),
                "lvl_uuid": (g.get("SkinLevelID") or "").lower(),
                "chr_uuid": (g.get("ChromaID") or "").lower(),
                "charm_lvl_uuid": g.get("CharmLevelID"),
            }
            for g in loadout_data.get("Guns", [])
        ]

        return {
            "player_name": self._decode_player_name(tokens.id_token),
            "account_level": self._get_account_level(shard, tokens.puuid, headers) or identity_data.get("AccountLevel", 0),
            "card_uuid": identity_data.get("PlayerCardID", ""),
            "title_uuid": identity_data.get("PlayerTitleID", ""),
            "total_owned_skins": self._get_total_owned_skins(shard, tokens.puuid, headers),
            "shard": shard,
            "guns": guns,
        }

    def localize_loadout(self, raw: Dict[str, Any]) -> PlayerLoadoutResult:
        """Ham loadout verisini seçili dildeki bellek/disk önbellekleriyle yerelleştirir."""
        card_name, card_image = self._get_player_card(raw.get("card_uuid", ""))
        title_text = self._get_player_title(raw.get("title_uuid", ""))

        cache = self._get_weapons_data()
        weapon_map = cache.get("weapon_map", {})
        skin_map = cache.get("skin_map", {})

        equipped_guns: List[EquippedGun] = []
        for gun in raw.get("guns", []):
            w_info = weapon_map.get(gun.get("gun_uuid", ""), {})
            w_name = w_info.get("name", "Bilinmeyen Silah")
            w_cat = w_info.get("category", "")

            skin_info = skin_map.get(gun.get("chr_uuid", "")) or skin_map.get(gun.get("lvl_uuid", ""))
            if skin_info:
                skin_name = skin_info.get("skin", w_name)
                icon_url = skin_info.get("icon")
            else:
                skin_name = f"Standart {w_name}"
                icon_url = None

            charm_lvl_uuid = gun.get("charm_lvl_uuid")
            charm_name = self._get_buddy_details(charm_lvl_uuid) if charm_lvl_uuid else None

            equipped_guns.append(
                EquippedGun(
                    weapon_name=w_name,
                    category=w_cat,
                    skin_name=skin_name,
                    icon_url=icon_url,
                    charm_name=charm_name,
                )
            )

        equipped_guns.sort(key=lambda g: (CATEGORY_ORDER.get(g.category, 99), g.weapon_name))

        return PlayerLoadoutResult(
            player_name=raw.get("player_name", "Valorant Oyuncusu"),
            account_level=raw.get("account_level", 0),
            player_card_name=card_name,
            player_card_image=card_image,
            player_title=title_text,
            guns=equipped_guns,
            total_owned_skins=raw.get("total_owned_skins", 0),
            shard=raw.get("shard", "eu"),
        )

    def fetch_player_loadout(self, retry_on_auth_fail: bool = True) -> PlayerLoadoutResult:
        """
        Kullanıcının o an kuşanmış olduğu tüm silah skinlerini,
        oyuncu kartını, unvanını ve hesap seviyesini çeker (Player Loadout).
        """
        raw = self.fetch_raw_loadout(retry_on_auth_fail=retry_on_auth_fail)
        return self.localize_loadout(raw)

    def fetch_owned_skin_ids(self, retry_on_auth_fail: bool = True) -> List[str]:
        """Kullanıcının sahip olduğu skin level/item UUID listesini Riot API'sinden çeker."""
        tokens: RiotTokens = self.auth_client.authenticate()
        shard = self._get_player_shard(tokens)
        client_version = self._get_riot_client_version()

        headers = {
            "Authorization": f"Bearer {tokens.access_token}",
            "X-Riot-Entitlements-JWT": tokens.entitlements_token,
            "X-Riot-ClientVersion": client_version,
            "X-Riot-ClientPlatform": config.CLIENT_PLATFORM,
        }

        url = f"https://pd.{shard}.a.pvp.net/store/v1/entitlements/{tokens.puuid}/{config.SKIN_ENTITLEMENT_TYPE}"
        logger.info(f"Sahip olunan skinler çekiliyor: {url}")
        resp = self.session.get(url, headers=headers, timeout=15)

        if resp.status_code in (401, 403) and retry_on_auth_fail:
            if self.auth_client.tokens_path.exists():
                try:
                    self.auth_client.tokens_path.unlink()
                except Exception:
                    pass
            return self.fetch_owned_skin_ids(retry_on_auth_fail=False)

        if resp.status_code != 200:
            raise RuntimeError(f"Sahip olunan skinler alınamadı. HTTP {resp.status_code}")

        items = resp.json().get("Entitlements", [])
        return [it.get("ItemID", "") for it in items if it.get("ItemID")]

    def group_owned_skins(self, item_ids: List[str]) -> Dict[str, List[str]]:
        """Ham skin UUID listesini seçili dilde silahlara göre gruplanmış sözlüğe çevirir."""
        cache = self._get_weapons_data()
        skin_map = cache.get("skin_map", {})

        grouped: Dict[str, List[str]] = {}
        for item_id in item_ids:
            skin_info = skin_map.get(item_id.lower())
            if skin_info:
                w_name = skin_info["weapon"]
                s_name = skin_info["skin"]
                if w_name not in grouped:
                    grouped[w_name] = []
                if s_name not in grouped[w_name]:
                    grouped[w_name].append(s_name)

        return grouped

    def fetch_owned_skins(self, retry_on_auth_fail: bool = True) -> Dict[str, List[str]]:
        """
        Kullanıcının sahip olduğu tüm skinleri çeker ve silahlara göre gruplanmış sözlük olarak döndürür:
        { "VANDAL": ["Yağmacı Vandal", "Gaia'nın İntikamı Vandal", ...], "PHANTOM": [...] }
        """
        item_ids = self.fetch_owned_skin_ids(retry_on_auth_fail=retry_on_auth_fail)
        return self.group_owned_skins(item_ids)

    def fetch_daily_store(self, retry_on_auth_fail: bool = True) -> StoreResult:
        """
        Kullanıcının günlük mağaza tekliflerini, bakiyesini, öne çıkan paketini ve gece pazarını çeker.
        """
        tokens: RiotTokens = self.auth_client.authenticate()
        shard = self._get_player_shard(tokens)
        client_version = self._get_riot_client_version()

        headers = {
            "Authorization": f"Bearer {tokens.access_token}",
            "X-Riot-Entitlements-JWT": tokens.entitlements_token,
            "X-Riot-ClientVersion": client_version,
            "X-Riot-ClientPlatform": config.CLIENT_PLATFORM,
            "Content-Type": "application/json"
        }

        # 1. Adım: Cüzdan Bakiyesini Çek
        wallet_info = None
        wallet_url = f"https://pd.{shard}.a.pvp.net/store/v1/wallet/{tokens.puuid}"
        try:
            w_resp = self.session.get(wallet_url, headers=headers, timeout=10)
            if w_resp.status_code == 200:
                balances = w_resp.json().get("Balances", {})
                wallet_info = WalletInfo(
                    vp=balances.get(config.VP_CURRENCY_ID, 0),
                    radianite=balances.get(config.RADIANITE_CURRENCY_ID, 0),
                    kingdom_credits=balances.get(config.KC_CURRENCY_ID, 0)
                )
        except Exception as e:
            logger.warning(f"Cüzdan bakiyesi alınamadı: {e}")

        # 2. Adım: Mağaza (Storefront v3 POST)
        store_url = f"https://pd.{shard}.a.pvp.net/store/v3/storefront/{tokens.puuid}"
        logger.info(f"Mağaza verisi çekiliyor: {store_url}")
        resp = self.session.post(store_url, headers=headers, json={}, timeout=15)

        if resp.status_code in (401, 403) and retry_on_auth_fail:
            logger.warning("Mağaza isteği yetki hatası (401/403) aldı. Oturum baştan yenileniyor...")
            if self.auth_client.tokens_path.exists():
                try:
                    self.auth_client.tokens_path.unlink()
                except Exception:
                    pass
            return self.fetch_daily_store(retry_on_auth_fail=False)

        if resp.status_code == 404:
            raise RuntimeError(
                "Bu hesapta Valorant mağazası bulunamadı (HTTP 404). "
                "Bu hesapla daha önce Valorant oyununa hiç girilmemiş ve oyun profili oluşturulmamış. "
                "Lütfen bilgisayarda en az bir kez Valorant'a giriş yapmış aktif bir hesap kullanın."
            )

        if resp.status_code != 200:
            raise RuntimeError(f"Mağaza endpoint'i hata döndürdü. HTTP: {resp.status_code}, Yanıt: {resp.text}")

        store_data = resp.json()

        # 3. Adım: Günlük 4 Silah Teklifi
        skins_panel = store_data.get("SkinsPanelLayout", {})
        skin_uuids = skins_panel.get("SingleItemOffers", [])
        remaining_seconds = skins_panel.get("SingleItemOffersRemainingDurationInSeconds", 0)

        # 4. Adım: Fiyat Haritası
        price_map: Dict[str, int] = {}
        single_item_store_offers = skins_panel.get("SingleItemStoreOffers", [])
        for offer in single_item_store_offers:
            offer_id = offer.get("OfferID")
            cost_dict = offer.get("Cost", {})
            vp_price = cost_dict.get(config.VP_CURRENCY_ID)
            if offer_id and vp_price is not None:
                price_map[offer_id] = int(vp_price)

        items: List[StoreItem] = []
        for uuid in skin_uuids:
            name, icon = self._get_skin_details(uuid)
            price = price_map.get(uuid)
            items.append(StoreItem(uuid=uuid, name=name, icon_url=icon, price=price))

        # 5. Adım: Öne Çıkan Paket (Featured Bundle)
        bundle_info = None
        f_bundle_container = store_data.get("FeaturedBundle", {})
        featured_bundles = f_bundle_container.get("Bundles", [])
        if not featured_bundles and "Bundle" in f_bundle_container:
            featured_bundles = [f_bundle_container["Bundle"]]

        if featured_bundles:
            f_bundle = featured_bundles[0]
            bundle_asset_id = f_bundle.get("DataAssetID")
            bundle_cost = f_bundle.get("TotalDiscountedCost", {}).get(config.VP_CURRENCY_ID, 0)
            if not bundle_cost:
                bundle_cost = f_bundle.get("TotalBaseCost", {}).get(config.VP_CURRENCY_ID, 0)
            bundle_remaining = f_bundle.get("DurationRemainingInSeconds") or f_bundle_container.get("BundleRemainingDurationInSeconds", 0)
            if bundle_asset_id:
                b_name, b_icon = self._get_bundle_details(bundle_asset_id)
                bundle_info = BundleInfo(
                    uuid=bundle_asset_id,
                    name=b_name,
                    icon_url=b_icon,
                    price=bundle_cost,
                    remaining_seconds=bundle_remaining
                )

        # 6. Adım: Gece Pazarı (BonusStore / Night Market)
        night_market_items = None
        bonus_store = store_data.get("BonusStore")
        if bonus_store and "BonusStoreOffers" in bonus_store:
            night_market_items = []
            for b_offer in bonus_store.get("BonusStoreOffers", []):
                rewards = b_offer.get("Offer", {}).get("Rewards", [])
                item_uuid = rewards[0].get("ItemID") if rewards else None
                orig_cost = b_offer.get("Offer", {}).get("Cost", {}).get(config.VP_CURRENCY_ID, 0)
                disc_cost = b_offer.get("DiscountCosts", {}).get(config.VP_CURRENCY_ID, 0)
                disc_percent = b_offer.get("DiscountPercent", 0)
                if item_uuid:
                    nm_name, nm_icon = self._get_skin_details(item_uuid)
                    night_market_items.append(
                        NightMarketItem(
                            uuid=item_uuid,
                            name=nm_name,
                            icon_url=nm_icon,
                            original_price=orig_cost,
                            discounted_price=disc_cost,
                            discount_percent=disc_percent
                        )
                    )

        # 7. Adım: Aksesuar Mağazası (AccessoryStore / Kingdom Credits)
        accessory_items = None
        accessory_remaining_seconds = 0
        accessory_store = store_data.get("AccessoryStore")
        if accessory_store and "AccessoryStoreOffers" in accessory_store:
            accessory_remaining_seconds = accessory_store.get("AccessoryStoreRemainingDurationInSeconds", 0)
            accessory_items = []
            for a_offer in accessory_store.get("AccessoryStoreOffers", []):
                offer_data = a_offer.get("Offer", {})
                kc_cost = offer_data.get("Cost", {}).get(config.KC_CURRENCY_ID, 0)
                rewards = offer_data.get("Rewards", [])
                if rewards:
                    item_type_id = rewards[0].get("ItemTypeID")
                    item_id = rewards[0].get("ItemID")
                    if item_id:
                        t_name, a_name, a_icon = self._get_accessory_details(item_type_id, item_id)
                        accessory_items.append(
                            AccessoryItem(
                                uuid=item_id,
                                name=a_name,
                                item_type_name=t_name,
                                icon_url=a_icon,
                                price=kc_cost,
                                item_type_id=item_type_id,
                            )
                        )

        return StoreResult(
            items=items,
            remaining_seconds=remaining_seconds,
            wallet=wallet_info,
            bundle=bundle_info,
            night_market=night_market_items,
            accessory_store=accessory_items,
            accessory_remaining_seconds=accessory_remaining_seconds,
            shard=shard
        )
