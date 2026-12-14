"""
riot_auth.py - Riot Sign-On (RSO) kimlik doğrulama ve token yönetim motoru.
Cloudflare denetimlerini aşmak için curl_cffi (chrome120) kullanır.
"""

from __future__ import annotations
import base64
import json
import logging
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Dict, Any
from urllib.parse import parse_qs, urlparse

from curl_cffi import requests

import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("RiotAuth")


def _has_interactive_stdin() -> bool:
    """PyInstaller --windowed modunda sys.stdin None olabilir; guvenli TTY kontrolu."""
    return bool(sys.stdin is not None and getattr(sys.stdin, "isatty", lambda: False)())


class RiotAuthError(Exception):
    """Riot kimlik doğrulama hataları için özel istisna sınıfı."""
    pass


class Riot2FARequiredError(RiotAuthError):
    """2FA kodunun interaktif olmayan bir ortamda talep edildiğini belirten istisna."""
    pass


@dataclass
class RiotTokens:
    access_token: str
    id_token: str
    entitlements_token: str
    puuid: str


class RiotAuthClient:
    def __init__(
        self,
        user_id: Optional[int | str] = None,
        cookies_path: Optional[Path] = None,
        tokens_path: Optional[Path] = None
    ):
        self.user_id = user_id
        if user_id is not None:
            user_dir = config.BASE_DIR / "data" / "users" / str(user_id)
            user_dir.mkdir(parents=True, exist_ok=True)
            self.cookies_path = user_dir / "cookies.json"
            self.tokens_path = user_dir / "tokens.json"

            # Eğer ana dizinde eski tokens.json varsa ve bu kullanıcı AUTHORIZED_CHAT_ID ise, otomatik taşı
            if not self.tokens_path.exists() and config.AUTHORIZED_CHAT_ID and str(user_id) == str(config.AUTHORIZED_CHAT_ID):
                old_tokens = config.BASE_DIR / "tokens.json"
                if old_tokens.exists():
                    try:
                        import shutil
                        shutil.copy2(old_tokens, self.tokens_path)
                        logger.info(f"Mevcut tokens.json, {user_id} kullanıcısının klasörüne otomatik aktarıldı.")
                    except Exception as e:
                        logger.warning(f"Eski token kopyalanamadı: {e}")
                old_cookies = config.BASE_DIR / "cookies.json"
                if old_cookies.exists() and not self.cookies_path.exists():
                    try:
                        import shutil
                        shutil.copy2(old_cookies, self.cookies_path)
                    except Exception:
                        pass
        else:
            self.cookies_path = cookies_path or config.COOKIES_FILE
            self.tokens_path = tokens_path or (config.BASE_DIR / "tokens.json")

        self.session = requests.Session(impersonate="chrome120")
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
        })

    def has_saved_tokens(self) -> bool:
        """Kullanıcının kayıtlı bir tokens.json dosyası olup olmadığını kontrol eder."""
        return self.tokens_path.exists()

    def clear_session(self) -> None:
        """Kullanıcının kayıtlı token ve çerez dosyalarını siler (Oturumu sıfırla)."""
        if self.tokens_path.exists():
            try:
                self.tokens_path.unlink()
            except Exception:
                pass
        if self.cookies_path.exists():
            try:
                self.cookies_path.unlink()
            except Exception:
                pass

    def _extract_exp_from_jwt(self, jwt_token: str) -> Optional[float]:
        """JWT payload içindeki 'exp' (son kullanma zamanı) değerini okur."""
        if not jwt_token or "." not in jwt_token:
            return None
        try:
            parts = jwt_token.split(".")
            if len(parts) >= 2:
                payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
                data = json.loads(base64.b64decode(payload_b64).decode("utf-8"))
                exp = data.get("exp")
                if isinstance(exp, (int, float)):
                    return float(exp)
        except Exception:
            pass
        return None

    def _save_tokens(self, tokens: RiotTokens, expires_in: int = 3600) -> None:
        """Geçerli tokenları ve son kullanma tarihini 'tokens.json' dosyasına kaydeder."""
        try:
            jwt_exp = self._extract_exp_from_jwt(tokens.access_token)
            expires_at = jwt_exp if jwt_exp else (time.time() + expires_in)
            data = {
                "access_token": tokens.access_token,
                "id_token": tokens.id_token,
                "entitlements_token": tokens.entitlements_token,
                "puuid": tokens.puuid,
                "expires_at": expires_at
            }
            self.tokens_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.tokens_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            logger.info(f"Oturum tokenları kaydedildi: {self.tokens_path}")
        except Exception as e:
            logger.warning(f"Tokenlar kaydedilemedi: {e}")


    def _load_cached_tokens(self) -> Optional[RiotTokens]:
        """Eğer tokens.json varsa ve süresi dolmamışsa önbellekten yükler."""
        if not self.tokens_path.exists():
            return None
        try:
            with open(self.tokens_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            # 60 saniye güvenlik payı bırak
            if data.get("expires_at", 0) > time.time() + 60:
                logger.info("Önbellekteki geçerli tokenlar kullanılıyor.")
                return RiotTokens(
                    access_token=data["access_token"],
                    id_token=data["id_token"],
                    entitlements_token=data["entitlements_token"],
                    puuid=data["puuid"]
                )
        except Exception as e:
            logger.warning(f"Önbellekteki tokenlar okunamadı: {e}")
        return None

    def _save_cookies(self) -> None:
        """curl_cffi oturum çerezlerini güvenli bir şekilde JSON dosyasına kaydeder."""
        try:
            cookie_dict = {}
            for k, v in self.session.cookies.items():
                cookie_dict[k] = v

            self.cookies_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.cookies_path, "w", encoding="utf-8") as f:
                json.dump(cookie_dict, f, indent=2)
            logger.info(f"Oturum çerezleri kaydedildi: {self.cookies_path}")
        except Exception as e:
            logger.warning(f"Çerezler kaydedilirken hata oluştu: {e}")

    def _load_cookies(self) -> bool:
        """Kayıtlı çerezler varsa oturuma aktarır."""
        if not self.cookies_path.exists():
            return False
        try:
            with open(self.cookies_path, "r", encoding="utf-8") as f:
                cookie_dict = json.load(f)
            
            for k, v in cookie_dict.items():
                self.session.cookies.set(k, v, domain="auth.riotgames.com")
            logger.info("Kayıtlı çerezler oturuma yüklendi.")
            return True
        except Exception as e:
            logger.warning(f"Çerez dosyası okunamadı veya bozuk: {e}")
            return False

    def get_browser_auth_url(self) -> str:
        """Tarayıcı üzerinden resmi Riot giriş bağlantısını döndürür."""
        return (
            "https://auth.riotgames.com/authorize?"
            "redirect_uri=https%3A%2F%2Fplayvalorant.com%2Fopt_in&"
            "client_id=play-valorant-web-prod&"
            "response_type=token%20id_token&"
            "nonce=1&"
            "scope=account%20openid"
        )

    def _extract_tokens_from_uri(self, uri: str) -> tuple[str, str]:
        """Yönlendirme URI'sindeki fragment üzerinden access_token ve id_token ayrıştırır."""
        uri = uri.strip()
        if "#" in uri:
            fragment_str = uri.split("#", 1)[1]
        elif "?" in uri:
            fragment_str = uri.split("?", 1)[1]
        else:
            fragment_str = uri

        fragment_params = parse_qs(fragment_str)
        access_token_list = fragment_params.get("access_token")
        id_token_list = fragment_params.get("id_token")

        if not access_token_list or not id_token_list:
            raise RiotAuthError("Gönderilen linkte 'access_token' veya 'id_token' bulunamadı. Lütfen linkin tamamını kopyaladığınızdan emin olun.")

        return access_token_list[0], id_token_list[0]

    def authenticate_with_redirect_url(self, redirect_url: str) -> RiotTokens:
        """
        Kullanıcının tarayıcıdan kopyalayıp Telegram'a yapıştırdığı
        playvalorant.com/opt_in#access_token=... linkini işler,
        entitlements ve PUUID'yi çekip tokens.json'a kaydeder.
        """
        redirect_url = redirect_url.strip()
        if not redirect_url or "access_token=" not in redirect_url:
            raise RiotAuthError("Geçersiz bağlantı! Lütfen içinde 'access_token=' bulunan yönlendirme linkini yapıştırın.")

        access_token, id_token = self._extract_tokens_from_uri(redirect_url)
        entitlements_token = self._fetch_entitlements_token(access_token)
        puuid = self._fetch_puuid(access_token, id_token)

        riot_tokens = RiotTokens(
            access_token=access_token,
            id_token=id_token,
            entitlements_token=entitlements_token,
            puuid=puuid
        )
        self._save_tokens(riot_tokens)
        logger.info("Yönlendirme bağlantısı üzerinden oturum tokenları başarıyla güncellendi.")
        return riot_tokens

    def _authorize_via_cookies(self) -> Optional[tuple[str, str]]:
        """Mevcut çerezleri kullanarak doğrudan yeni access_token almayı dener."""
        if not self._load_cookies():
            return None

        payload = {
            "client_id": "play-valorant-web-prod",
            "nonce": "1",
            "redirect_uri": "https://playvalorant.com/opt_in",
            "response_type": "token id_token",
            "scope": "account openid"
        }

        try:
            resp = self.session.post(config.AUTH_URL, json=payload, timeout=15)
            if resp.status_code != 200:
                logger.info("Çerezle oturum alma başarısız oldu (Geçersiz yanıt).")
                return None

            data = resp.json()
            resp_type = data.get("type")

            if resp_type == "response":
                uri = data.get("response", {}).get("parameters", {}).get("uri", "")
                if uri:
                    logger.info("Mevcut çerezler geçerli. Şifresiz oturum yenilendi.")
                    self._save_cookies()
                    return self._extract_tokens_from_uri(uri)
            
            logger.info("Çerezlerin süresi dolmuş veya yeni oturum gerekiyor.")
            return None
        except Exception as e:
            logger.warning(f"Çerez ile oturum yenilenirken istisna: {e}")
            return None

    def _authorize_via_credentials(self) -> tuple[str, str]:
        """Kullanıcı adı ve şifre kullanarak tam RSO akışını yürütür."""
        logger.info("Kullanıcı adı ve şifre ile RSO giriş akışı başlatılıyor...")
        
        # 1. Aşama: Oturum başlatma (Auth Session Init)
        init_payload = {
            "client_id": "play-valorant-web-prod",
            "nonce": "1",
            "redirect_uri": "https://playvalorant.com/opt_in",
            "response_type": "token id_token",
            "scope": "account openid"
        }

        init_resp = self.session.post(config.AUTH_URL, json=init_payload, timeout=15)
        if init_resp.status_code != 200:
            raise RiotAuthError(f"RSO Başlatma hatası. HTTP Kodu: {init_resp.status_code}")

        # 2. Aşama: Kimlik doğrulama isteği (Credentials PUT)
        login_payload = {
            "type": "auth",
            "username": config.RIOT_USERNAME,
            "password": config.RIOT_PASSWORD,
            "remember": True,
            "language": "en_US"
        }

        login_resp = self.session.put(config.AUTH_URL, json=login_payload, timeout=15)
        if login_resp.status_code != 200:
            raise RiotAuthError(f"Giriş isteği başarısız oldu. HTTP Kodu: {login_resp.status_code}")

        login_data = login_resp.json()
        resp_type = login_data.get("type")

        # Başarılı doğrudan giriş
        if resp_type == "response":
            uri = login_data.get("response", {}).get("parameters", {}).get("uri", "")
            self._save_cookies()
            return self._extract_tokens_from_uri(uri)

        # 2FA / MFA Kontrolü
        if resp_type == "multifactor":
            return self._handle_2fa(login_data)

        # Hata durumları (Geçersiz şifre, rate limit, Captcha vb.)
        error_name = login_data.get("error", "bilinmeyen_hata")
        if error_name == "auth_failure":
            if _has_interactive_stdin():
                logger.warning("Riot doğrudan API şifre girişini reddetti (Captcha / Cloudflare WAF veya hatalı bilgi).")
                logger.info("Tarayıcı üzerinden resmi Riot giriş akışına geçiliyor...")
                return self._authorize_via_browser()
            raise RiotAuthError(
                "Oturum süreniz doldu veya Riot Captcha doğrulaması gerekiyor.\n"
                "👉 Lütfen bu sohbete /token yazarak yeni giriş bağlantınızı gönderin."
            )
        elif error_name == "rate_limited":
            raise RiotAuthError("Riot API istek limiti aşıldı (Rate Limit). Lütfen bir süre bekleyin.")
        else:
            raise RiotAuthError(f"Giriş başarısız oldu: {error_name}")

    def _authorize_via_browser(self) -> tuple[str, str]:
        """
        Riot'un Captcha veya anti-bot engeline takılmamak için kullanıcının
        kendi tarayıcısında resmi Riot login sayfasından giriş yapmasını sağlar.
        """
        import webbrowser
        auth_url = self.get_browser_auth_url()
        print("\n" + "=" * 65)
        print("🌐 TARAYICI İLE RESMİ RIOT GİRİŞİ")
        print("Riot doğrudan API üzerinden şifre denemelerini Captcha ile korumaktadır.")
        print("Tarayıcınızda resmi Riot giriş sayfası açılıyor...")
        print(f"Otomatik açılmazsa şu linki tarayıcınıza yapıştırın:\n{auth_url}")
        print("=" * 65)

        try:
            webbrowser.open(auth_url)
        except Exception:
            pass

        print("\nAdımlar:")
        print("1. Açılan resmi Riot sayfasından hesabınıza giriş yapın.")
        print("2. Giriş tamamlandığında tarayıcınız 'playvalorant.com/opt_in#access_token=...' sayfasına gidecektir.")
        print("3. Adres çubuğundaki o linkin tamamını kopyalayıp buraya yapıştırın:\n")

        redirect_url = input("Yönlendirme linki: ").strip()
        if not redirect_url or "access_token=" not in redirect_url:
            raise RiotAuthError("Geçersiz yönlendirme bağlantısı girildi (içinde access_token bulunamadı).")

        return self._extract_tokens_from_uri(redirect_url)

    def _handle_2fa(self, mfa_data: Dict[str, Any]) -> tuple[str, str]:
        """2FA kodunu terminalden interaktif olarak alır ve gönderir."""
        email = mfa_data.get("multifactor", {}).get("email", "hesabınıza kayıtlı e-posta")
        logger.warning(f"Hesapta 2FA aktif! Doğrulama kodu şuraya gönderildi: {email}")

        if not _has_interactive_stdin():
            raise Riot2FARequiredError(
                "Hesapta 2FA aktif veya oturum yenilenmeli.\n"
                "👉 Lütfen bu sohbete /token yazarak tarayıcı üzerinden yeni giriş bağlantınızı gönderin."
            )

        code = input(f"[{email}] adresine gelen 6 haneli 2FA kodunu girin: ").strip()
        mfa_payload = {
            "type": "multifactor",
            "code": code,
            "rememberDevice": True
        }

        mfa_resp = self.session.put(config.AUTH_URL, json=mfa_payload, timeout=15)
        if mfa_resp.status_code != 200:
            raise RiotAuthError(f"2FA doğrulama isteği başarısız. HTTP Kodu: {mfa_resp.status_code}")

        mfa_result = mfa_resp.json()
        if mfa_result.get("type") == "response":
            uri = mfa_result.get("response", {}).get("parameters", {}).get("uri", "")
            logger.info("2FA başarıyla doğrulandı!")
            self._save_cookies()
            return self._extract_tokens_from_uri(uri)
        else:
            raise RiotAuthError(f"Girilen 2FA kodu geçersiz: {mfa_result.get('error', 'hata')}")

    def _fetch_entitlements_token(self, access_token: str) -> str:
        """Entitlements JWT belirtecini alır."""
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        resp = self.session.post(config.ENTITLEMENTS_URL, headers=headers, json={}, timeout=15)
        if resp.status_code != 200:
            logger.warning(f"Entitlements hatası ({resp.status_code}): {resp.text[:200]}")
            raise RiotAuthError(f"Entitlements token alınamadı. HTTP: {resp.status_code}")
        
        entitlements_token = resp.json().get("entitlements_token")
        if not entitlements_token:
            raise RiotAuthError("Entitlements token yanıtı boş döndü.")
        return entitlements_token

    def _extract_puuid_from_jwt(self, jwt_token: str) -> Optional[str]:
        """JWT belirtecinin (id_token veya access_token) payload kısmından 'sub' (PUUID) alanını çözer."""
        if not jwt_token or "." not in jwt_token:
            return None
        try:
            parts = jwt_token.split(".")
            if len(parts) >= 2:
                payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
                data = json.loads(base64.b64decode(payload_b64).decode("utf-8"))
                return data.get("sub")
        except Exception as e:
            logger.debug(f"JWT'den sub (PUUID) çözülemedi: {e}")
        return None

    def _fetch_puuid(self, access_token: str, id_token: Optional[str] = None) -> str:
        """Kullanıcının benzersiz PUUID (sub) değerini JWT payload'ından çözer veya userinfo üzerinden çeker."""
        # 1. Öncelik: id_token ve access_token içindeki 'sub' alanı doğrudan oyuncunun PUUID'sidir.
        # Bu yöntem sıfır gecikmelidir ve Riot auth sunucusunun 500 hatalarından/kesintilerinden etkilenmez.
        for token_candidate in [id_token, access_token]:
            if token_candidate:
                puuid = self._extract_puuid_from_jwt(token_candidate)
                if puuid:
                    logger.info(f"PUUID doğrudan JWT payload'ından başarıyla çözüldü: {puuid}")
                    return puuid

        # 2. Yedek: Eğer token ayrıştırılamazsa /userinfo uç noktasını dene
        logger.info("PUUID JWT'den alınamadı, userinfo endpoint'i deneniyor...")
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        try:
            resp = self.session.get(config.USERINFO_URL, headers=headers, timeout=15)
            if resp.status_code == 200:
                puuid = resp.json().get("sub")
                if puuid:
                    return puuid
            logger.warning(f"Userinfo endpoint HTTP {resp.status_code} döndürdü.")
        except Exception as e:
            logger.warning(f"Userinfo isteği başarısız oldu: {e}")

        raise RiotAuthError("Kullanıcı PUUID değeri ne token payload'ından ne de Userinfo servisinden alınamadı.")

    def authenticate(self) -> RiotTokens:
        """
        Tüm kimlik doğrulama sürecini yönetir.
        Önce önbellekteki tokenları, ardından çerezleri dener, gerekirse giriş yapar.
        """
        # 0. Adım: Önbellekte geçerli token var mı?
        cached = self._load_cached_tokens()
        if cached:
            return cached

        # 1. Adım: Kayıtlı çerezlerle sessiz oturum denemesi
        tokens = self._authorize_via_cookies()

        # 2. Adım: Çerez yoksa veya geçersizse
        if not tokens:
            # Çoklu kullanıcı / Telegram bot modunda (user_id varsa) başka kullanıcının oturumu için
            # .env içindeki admin kullanıcı adı/şifresiyle giriş denenmemelidir.
            if self.user_id is not None or not _has_interactive_stdin():
                raise RiotAuthError(
                    "Riot oturumunuzun süresi doldu. Lütfen yeniden giriş yapın."
                )
            tokens = self._authorize_via_credentials()

        access_token, id_token = tokens

        # 3. Adım: Entitlements ve PUUID alımı
        entitlements_token = self._fetch_entitlements_token(access_token)
        puuid = self._fetch_puuid(access_token, id_token)

        riot_tokens = RiotTokens(
            access_token=access_token,
            id_token=id_token,
            entitlements_token=entitlements_token,
            puuid=puuid
        )
        self._save_tokens(riot_tokens)
        logger.info("Riot kimlik doğrulama süreci başarıyla tamamlandı.")
        return riot_tokens


if __name__ == "__main__":
    # Test ve ilk kurulum modu (Terminal üzerinden 2FA kodu girebilmek için)
    print("=== Riot Kimlik Doğrulama Testi & İlk Kurulum ===")
    config.validate_config()
    client = RiotAuthClient()
    try:
        res = client.authenticate()
        print("\n[BAŞARILI]")
        print(f"PUUID: {res.puuid[:8]}... (Başarıyla alındı)")
        print(f"Çerezler: '{config.COOKIES_FILE}' adresine kaydedildi.")
        print("Artık bot.py dosyasını arka planda güvenle çalıştırabilirsiniz.\n")
    except Exception as exc:
        print(f"\n[HATA] Kimlik doğrulama başarısız: {exc}\n", file=sys.stderr)
        sys.exit(1)
