"""
user_manager.py - Çoklu kullanıcı (Multi-User) profil ve bildirim veritabanı yöneticisi.
SQLite kullanarak her kullanıcının Telegram bilgilerini, Riot ID'sini ve bildirim tercihlerini saklar.
"""

from __future__ import annotations
import logging
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import config

logger = logging.getLogger("UserManager")

DB_DIR = config.BASE_DIR / "data"
DB_PATH = DB_DIR / "users.db"


@dataclass
class UserProfile:
    chat_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    riot_name: Optional[str] = None
    shard: str = "eu"
    daily_notify: bool = True
    language: str = "tr"
    created_at: int = 0
    last_active: int = 0


class UserManager:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Kullanıcılar tablosunu oluşturur ve gerekirse admin hesabını kaydeder."""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    chat_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    riot_name TEXT,
                    shard TEXT DEFAULT 'eu',
                    daily_notify INTEGER DEFAULT 1,
                    language TEXT DEFAULT 'tr',
                    created_at INTEGER,
                    last_active INTEGER
                )
            """)
            # Mevcut veritabanında 'language' sütunu yoksa otomatik ekle
            cur = conn.execute("PRAGMA table_info(users)")
            cols = [row["name"] for row in cur.fetchall()]
            if "language" not in cols:
                conn.execute("ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'tr'")
            conn.commit()

        # Admin kullanıcısını veritabanında başlat
        if config.AUTHORIZED_CHAT_ID:
            self.register_or_update_user(
                chat_id=config.AUTHORIZED_CHAT_ID,
                username="Admin",
                first_name="Bot Sahibi"
            )

    def get_user(self, chat_id: int) -> Optional[UserProfile]:
        """Veritabanından belirtilen kullanıcı profilini döndürür."""
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM users WHERE chat_id = ?", (chat_id,))
            row = cur.fetchone()
            if row:
                return UserProfile(
                    chat_id=row["chat_id"],
                    username=row["username"],
                    first_name=row["first_name"],
                    riot_name=row["riot_name"],
                    shard=row["shard"] or "eu",
                    daily_notify=bool(row["daily_notify"]),
                    language=row["language"] if "language" in row.keys() and row["language"] else "tr",
                    created_at=row["created_at"] or 0,
                    last_active=row["last_active"] or 0
                )
        return None

    def register_or_update_user(
        self,
        chat_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None
    ) -> UserProfile:
        """Yeni kullanıcı kaydeder veya mevcut kullanıcının son aktiflik tarihini günceller."""
        now = int(time.time())
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM users WHERE chat_id = ?", (chat_id,))
            row = cur.fetchone()
            if row is None:
                conn.execute(
                    "INSERT INTO users (chat_id, username, first_name, created_at, last_active) VALUES (?, ?, ?, ?, ?)",
                    (chat_id, username, first_name, now, now)
                )
            else:
                conn.execute(
                    "UPDATE users SET username = COALESCE(?, username), first_name = COALESCE(?, first_name), last_active = ? WHERE chat_id = ?",
                    (username, first_name, now, chat_id)
                )
            conn.commit()

        return self.get_user(chat_id)

    def update_riot_info(self, chat_id: int, riot_name: str, shard: str = "eu") -> None:
        """Kullanıcının doğrulanan Riot adını ve sunucusunu kaydeder."""
        now = int(time.time())
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE users SET riot_name = ?, shard = ?, last_active = ? WHERE chat_id = ?",
                (riot_name, shard, now, chat_id)
            )
            conn.commit()
        logger.info(f"Kullanıcı ({chat_id}) Riot bilgisi güncellendi: {riot_name} [{shard.upper()}]")

    def unlink_riot(self, chat_id: int) -> None:
        """Kullanıcının bağlı Riot hesabını profilinden kaldırır."""
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE users SET riot_name = NULL WHERE chat_id = ?",
                (chat_id,)
            )
            conn.commit()

    def set_user_language(self, chat_id: int, lang: str) -> None:
        """Kullanıcının dil tercihini günceller."""
        now = int(time.time())
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE users SET language = ?, last_active = ? WHERE chat_id = ?",
                (lang, now, chat_id)
            )
            conn.commit()
        logger.info(f"Kullanıcı ({chat_id}) dil tercihi güncellendi: {lang}")

    def toggle_daily_notify(self, chat_id: int) -> bool:
        """Kullanıcının 03:01 otomatik mağaza bildirimini açar veya kapatır."""
        user = self.get_user(chat_id)
        new_state = not user.daily_notify if user else True
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE users SET daily_notify = ? WHERE chat_id = ?",
                (1 if new_state else 0, chat_id)
            )
            conn.commit()
        return new_state

    def get_all_active_users(self) -> List[UserProfile]:
        """03:01 mağaza bildirimi alacak tüm kullanıcıları getirir."""
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM users WHERE daily_notify = 1")
            rows = cur.fetchall()
            return [
                UserProfile(
                    chat_id=row["chat_id"],
                    username=row["username"],
                    first_name=row["first_name"],
                    riot_name=row["riot_name"],
                    shard=row["shard"] or "eu",
                    daily_notify=bool(row["daily_notify"]),
                    language=row["language"] if "language" in row.keys() and row["language"] else "tr",
                    created_at=row["created_at"] or 0,
                    last_active=row["last_active"] or 0
                )
                for row in rows
            ]

    def get_all_users(self) -> List[UserProfile]:
        """Tüm kayıtlı kullanıcıları listeler (Yönetici komutu için)."""
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM users ORDER BY created_at ASC")
            rows = cur.fetchall()
            return [
                UserProfile(
                    chat_id=row["chat_id"],
                    username=row["username"],
                    first_name=row["first_name"],
                    riot_name=row["riot_name"],
                    shard=row["shard"] or "eu",
                    daily_notify=bool(row["daily_notify"]),
                    language=row["language"] if "language" in row.keys() and row["language"] else "tr",
                    created_at=row["created_at"] or 0,
                    last_active=row["last_active"] or 0
                )
                for row in rows
            ]

    def delete_user(self, chat_id: int) -> None:
        """Kullanıcı kaydını siler."""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM users WHERE chat_id = ?", (chat_id,))
            conn.commit()
