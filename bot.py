"""
bot.py - Çoklu Kullanıcı ve Çoklu Dil Destekli Valorant Telegram Botu.
Desteklenen Diller: Türkçe (tr), English (en), Español (es), Deutsch (de).
valapidocs.techchrism.me ve ValorantClientAPI standartlarına tam uyumludur.
"""

from __future__ import annotations
import functools
import logging
import sys
from datetime import timedelta
from typing import Optional, Dict

import pytz
import telebot
from telebot.types import (
    InputMediaPhoto,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
    Message,
    BotCommandScopeChat
)
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

import config
from i18n import (
    SUPPORTED_LANGUAGES,
    DEFAULT_LANGUAGE,
    get_text,
    get_api_language,
    get_bot_commands
)
from riot_auth import RiotAuthError
from user_manager import UserManager, UserProfile
from valorant_store import (
    ValorantStoreClient,
    StoreResult,
    PlayerLoadoutResult
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s]: %(message)s"
)
logger = logging.getLogger("ValoBot")

# Yapılandırmayı doğrula
config.validate_config()

bot = telebot.TeleBot(token=config.TELEGRAM_BOT_TOKEN, parse_mode="HTML")
user_db = UserManager()

# Kullanıcı bazlı izole ValorantStoreClient önbelleği: { (chat_id, lang): client }
_store_clients: Dict[tuple[int, str], ValorantStoreClient] = {}


def get_user_lang(chat_id: int) -> str:
    """Kullanıcının tercih ettiği dil kodunu (tr, en, es, de) döndürür."""
    user = user_db.get_user(chat_id)
    if user and user.language in SUPPORTED_LANGUAGES:
        return user.language
    return DEFAULT_LANGUAGE


def get_store_client(chat_id: int) -> ValorantStoreClient:
    """Belirtilen kullanıcı (chat_id) için diline uygun izole ValorantStoreClient döndürür."""
    lang = get_user_lang(chat_id)
    cache_key = (chat_id, lang)
    if cache_key not in _store_clients:
        api_lang = get_api_language(lang)
        _store_clients[cache_key] = ValorantStoreClient(user_id=chat_id, language=api_lang)
    return _store_clients[cache_key]


def get_main_menu_keyboard(lang: str = DEFAULT_LANGUAGE) -> ReplyKeyboardMarkup:
    """Kullanıcının klavyesinin üzerinde her zaman hazır duran kalıcı menü butonları."""
    markup = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        KeyboardButton(get_text(lang, "btn_store")),
        KeyboardButton(get_text(lang, "btn_loadout"))
    )
    markup.add(
        KeyboardButton(get_text(lang, "btn_wallet")),
        KeyboardButton(get_text(lang, "btn_accessory"))
    )
    markup.add(
        KeyboardButton(get_text(lang, "btn_nightmarket")),
        KeyboardButton(get_text(lang, "btn_skins"))
    )
    markup.add(
        KeyboardButton(get_text(lang, "btn_token")),
        KeyboardButton(get_text(lang, "btn_lang"))
    )
    markup.add(
        KeyboardButton(get_text(lang, "btn_help")),
        KeyboardButton(get_text(lang, "btn_status"))
    )
    return markup


def setup_chat_commands(chat_id: int, lang: str) -> None:
    """Belirli bir sohbet için kullanıcının dilinde komut menüsünü kaydeder."""
    try:
        commands = get_bot_commands(lang)
        bot.set_my_commands(commands, scope=BotCommandScopeChat(chat_id))
    except Exception as e:
        logger.debug(f"Kullanıcıya özel komut menüsü ayarlanamadı (Chat ID {chat_id}): {e}")


def setup_default_bot_commands() -> None:
    """Telegram sohbetindeki '/' menü butonuna varsayılan komutları kaydeder."""
    try:
        bot.set_my_commands(get_bot_commands(DEFAULT_LANGUAGE))
        logger.info("Telegram komut menüsü (set_my_commands) başarıyla kaydedildi.")
    except Exception as e:
        logger.warning(f"Telegram komut menüsü kaydedilemedi: {e}")


def user_allowed(func):
    """
    Kullanıcının botu kullanma yetkisini kontrol eder.
    ALLOW_ALL_USERS=True ise bota yazan herkes kendi Riot hesabını bağlayarak kullanabilir.
    """
    @functools.wraps(func)
    def wrapper(message: Message, *args, **kwargs):
        chat_id = message.chat.id
        lang = get_user_lang(chat_id)
        if not config.ALLOW_ALL_USERS and chat_id != config.ADMIN_CHAT_ID:
            user_info = f"@{message.from_user.username}" if (message.from_user and message.from_user.username) else "Bilinmeyen"
            logger.warning(f"Yetkisiz erişim denemesi! Chat ID: {chat_id}, Kullanıcı: {user_info}")
            bot.send_message(
                chat_id,
                get_text(lang, "private_mode_msg"),
                parse_mode="HTML"
            )
            return

        # Kullanıcıyı veritabanında kaydet veya güncelle (inline callback'lerde message.from_user bot olabilir)
        if message.from_user and not message.from_user.is_bot:
            user_db.register_or_update_user(
                chat_id,
                message.from_user.username,
                message.from_user.first_name
            )

        return func(message, *args, **kwargs)
    return wrapper


def require_linked_account(chat_id: int) -> bool:
    """Kullanıcının Riot oturumu olup olmadığını kontrol eder. Yoksa yönlendirir."""
    lang = get_user_lang(chat_id)
    client = get_store_client(chat_id)
    if not client.auth_client.has_saved_tokens():
        auth_url = client.auth_client.get_browser_auth_url()
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton(text=get_text(lang, "btn_open_auth"), url=auth_url))
        text = get_text(lang, "no_account_title") + get_text(lang, "no_account_text")
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")
        return False
    return True


def format_remaining_time(seconds: int, lang: str = DEFAULT_LANGUAGE) -> str:
    """Kalan saniyeyi kullanıcının diline göre biçimlendirir."""
    if seconds <= 0:
        return get_text(lang, "time_renewing")
    td = timedelta(seconds=seconds)
    hours = td.seconds // 3600
    minutes = (td.seconds % 3600) // 60
    return get_text(lang, "time_format", hours=hours, minutes=minutes)


def handle_error_with_guidance(chat_id: int, error: Exception, context_name: str = "İşlem") -> None:
    """Hataları analiz eder; token süresi bitmişse tek tıkla yenileme butonu gösterir."""
    lang = get_user_lang(chat_id)
    err_str = str(error)
    is_auth_error = isinstance(error, RiotAuthError) or any(
        kw in err_str.lower()
        for kw in ["token", "401", "unauthorized", "oturum", "expired", "forbidden", "cookie", "süresi doldu"]
    )

    if is_auth_error:
        client = get_store_client(chat_id)
        auth_url = client.auth_client.get_browser_auth_url()
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton(text=get_text(lang, "btn_open_auth"), url=auth_url))

        msg = get_text(lang, "auth_expired_title") + get_text(lang, "auth_expired_text")
        bot.send_message(chat_id, msg, reply_markup=markup, parse_mode="HTML")
    else:
        msg = get_text(lang, "generic_error", context=context_name, error=err_str)
        bot.send_message(chat_id, msg, parse_mode="HTML")


def build_store_caption(store_result: StoreResult, lang: str = DEFAULT_LANGUAGE) -> str:
    """Telegram albümünün ilk fotoğrafına eklenecek zengin başlık metnini hazırlar."""
    lines = [
        get_text(lang, "store_caption_header"),
        f"{get_text(lang, 'server_shard')} <code>{store_result.shard.upper()}</code>",
        f"{get_text(lang, 'remaining_time')} {format_remaining_time(store_result.remaining_seconds, lang)}",
    ]

    if store_result.wallet:
        w = store_result.wallet
        lines.append(get_text(lang, "wallet_line", vp=f"{w.vp:,}", rp=f"{w.radianite:,}", kc=f"{w.kingdom_credits:,}"))

    if store_result.bundle:
        b = store_result.bundle
        lines.append(get_text(lang, "featured_bundle", name=b.name, price=f"{b.price:,}"))

    lines.append("──────────────────────")
    for idx, item in enumerate(store_result.items, 1):
        price_text = f" • <b>{item.price:,} VP</b>" if item.price else ""
        lines.append(f"{idx}️⃣ <b>{item.name}</b>{price_text}")

    if store_result.accessory_store:
        lines.append("──────────────────────")
        lines.append(get_text(lang, "accessory_line", count=len(store_result.accessory_store)))

    if store_result.night_market:
        lines.append("──────────────────────")
        lines.append(get_text(lang, "night_market_active"))

    lines.append("──────────────────────")
    lines.append(get_text(lang, "have_fun"))
    return "\n".join(lines)


def build_loadout_profile_caption(loadout: PlayerLoadoutResult, lang: str = DEFAULT_LANGUAGE) -> str:
    """Oyuncu kartı fotoğrafının altına eklenecek profil özet metnini hazırlar."""
    title_display = loadout.player_title or get_text(lang, "profile_not_set")
    return (
        f"{get_text(lang, 'profile_title')}\n"
        f"{get_text(lang, 'profile_player')} <code>{loadout.player_name}</code>\n"
        f"{get_text(lang, 'profile_level')} <code>{loadout.account_level}</code>\n"
        f"{get_text(lang, 'profile_title_tag')} <i>{title_display}</i>\n"
        f"{get_text(lang, 'profile_card')} {loadout.player_card_name}\n"
        f"{get_text(lang, 'server_shard')} <code>{loadout.shard.upper()}</code>\n"
        f"{get_text(lang, 'profile_skins_count', count=loadout.total_owned_skins)}\n"
        "──────────────────────\n"
        f"{get_text(lang, 'profile_footer')}"
    )


def build_loadout_guns_message(loadout: PlayerLoadoutResult, lang: str = DEFAULT_LANGUAGE) -> str:
    """Kuşanılmış tüm silahları kategorilerine göre listeleyen mesaj metnini hazırlar."""
    category_map = get_text(lang, "categories")
    lines = [
        get_text(lang, "loadout_title"),
        "──────────────────────"
    ]
    current_cat = None
    for g in loadout.guns:
        if g.category != current_cat:
            current_cat = g.category
            cat_title = category_map.get(current_cat, "🔫")
            lines.append(f"\n<b>{cat_title}</b>")

        charm_txt = get_text(lang, "charm_prefix", charm=g.charm_name) if g.charm_name else ""
        lines.append(f"• <b>{g.weapon_name}:</b> {g.skin_name}{charm_txt}")

    lines.append("\n──────────────────────")
    lines.append(get_text(lang, "loadout_footer"))
    return "\n".join(lines)


def send_daily_store_to_chat(chat_id: int) -> None:
    """Kullanıcının mağazasını çeker ve Telegram sohbetine fotoğraf albümü olarak gönderir."""
    lang = get_user_lang(chat_id)
    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "upload_photo")
        status_msg = bot.send_message(chat_id, get_text(lang, "fetching_store"))
        store_result = client.fetch_daily_store()

        if not store_result.items:
            bot.send_message(chat_id, get_text(lang, "no_store_items"))
            return

        caption = build_store_caption(store_result, lang)
        media_group = []

        for i, item in enumerate(store_result.items):
            item_caption = caption if i == 0 else ""
            icon_url = item.icon_url or "https://media.valorant-api.com/competitivetiers/03621f52-342b-cf4e-4f86-9350a49c6d04/0/largeicon.png"

            media_group.append(
                InputMediaPhoto(
                    media=icon_url,
                    caption=item_caption,
                    parse_mode="HTML"
                )
            )

        bot.send_media_group(chat_id=chat_id, media=media_group)
        logger.info(f"Mağaza albümü Chat ID ({chat_id}) kullanıcısına başarıyla gönderildi.")

        # Albümün altına hızlı geçiş butonları ekle
        nav_markup = InlineKeyboardMarkup()
        nav_markup.row(
            InlineKeyboardButton(text=get_text(lang, "btn_wallet"), callback_data="cb_wallet"),
            InlineKeyboardButton(text=get_text(lang, "btn_loadout"), callback_data="cb_loadout")
        )
        extra_btns = []
        if store_result.accessory_store:
            extra_btns.append(InlineKeyboardButton(text="🟣", callback_data="cb_accessory"))
        if store_result.night_market:
            extra_btns.append(InlineKeyboardButton(text="🌙", callback_data="cb_nightmarket"))
        if extra_btns:
            nav_markup.row(*extra_btns)

        bot.send_message(
            chat_id,
            get_text(lang, "quick_actions"),
            reply_markup=nav_markup,
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Mağaza gönderilirken hata oluştu (Chat ID {chat_id}): {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Mağaza")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


# Çok dilli komut eşleme yardımcı fonksiyonu
def is_command_or_button(message: Message, command_aliases: list[str], button_key: str) -> bool:
    if not message.text:
        return False
    txt = message.text.strip().lower()
    # /komut kontrolü
    if txt.startswith("/"):
        cmd_name = txt[1:].split()[0].split("@")[0].lower()
        if cmd_name in command_aliases:
            return True
    # Tüm dillerdeki buton etiketleri kontrolü
    for lang_code in SUPPORTED_LANGUAGES.keys():
        btn_label = get_text(lang_code, button_key).lower()
        if txt == btn_label:
            return True
    return False


@bot.message_handler(commands=["start", "yardim", "help", "ayuda", "hilfe"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["start", "yardim", "help", "ayuda", "hilfe"], "btn_help"))
@user_allowed
def handle_start(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    setup_chat_commands(chat_id, lang)
    client = get_store_client(chat_id)
    has_account = client.auth_client.has_saved_tokens()
    user_prof = user_db.get_user(chat_id)

    status_line = ""
    if has_account and user_prof and user_prof.riot_name:
        status_line = get_text(lang, "status_linked", name=user_prof.riot_name, shard=user_prof.shard.upper())
    elif not has_account:
        status_line = get_text(lang, "status_unlinked")

    welcome_text = (
        get_text(lang, "welcome_header") +
        status_line +
        get_text(lang, "welcome_body")
    )
    bot.send_message(
        chat_id,
        welcome_text,
        reply_markup=get_main_menu_keyboard(lang),
        parse_mode="HTML"
    )


# Dil Değiştirme Komutu & Butonu
@bot.message_handler(commands=["dil", "language", "idioma", "sprache", "lang"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["dil", "language", "idioma", "sprache", "lang"], "btn_lang"))
@user_allowed
def handle_language_command(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)

    markup = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton(text="🇹🇷 Türkçe", callback_data="set_lang_tr"),
        InlineKeyboardButton(text="🇬🇧 English", callback_data="set_lang_en"),
        InlineKeyboardButton(text="🇪🇸 Español", callback_data="set_lang_es"),
        InlineKeyboardButton(text="🇩🇪 Deutsch", callback_data="set_lang_de"),
    ]
    markup.add(*buttons)

    bot.send_message(
        chat_id,
        get_text(lang, "lang_select_title"),
        reply_markup=markup,
        parse_mode="HTML"
    )


@bot.message_handler(commands=["token", "giris", "login"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["token", "giris", "login"], "btn_token"))
@user_allowed
def handle_token_command(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    client = get_store_client(chat_id)
    auth_url = client.auth_client.get_browser_auth_url()
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(text=get_text(lang, "btn_open_auth"), url=auth_url))

    bot.send_message(
        chat_id,
        get_text(lang, "token_instructions"),
        reply_markup=markup,
        disable_web_page_preview=True,
        parse_mode="HTML"
    )


@bot.message_handler(func=lambda m: bool(m.text and "access_token=" in m.text))
@user_allowed
def handle_redirect_url_message(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    status_msg = None
    try:
        bot.send_chat_action(chat_id, "typing")
        status_msg = bot.reply_to(message, get_text(lang, "token_verifying"))
        client = get_store_client(chat_id)
        tokens = client.auth_client.authenticate_with_redirect_url(message.text)
        player_name = client._decode_player_name(tokens.id_token)
        shard = client._get_player_shard(tokens)

        user_db.update_riot_info(chat_id, player_name, shard)

        try:
            bot.delete_message(chat_id, message.message_id)
        except Exception:
            pass

        success_text = get_text(lang, "token_success", player_name=player_name, shard=shard.upper())
        quick_markup = InlineKeyboardMarkup()
        quick_markup.row(
            InlineKeyboardButton(text=get_text(lang, "btn_store"), callback_data="cb_store"),
            InlineKeyboardButton(text=get_text(lang, "btn_loadout"), callback_data="cb_loadout")
        )
        bot.send_message(
            chat_id,
            success_text,
            reply_markup=get_main_menu_keyboard(lang),
            parse_mode="HTML"
        )
        bot.send_message(
            chat_id,
            get_text(lang, "quick_actions"),
            reply_markup=quick_markup,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Token güncelleme hatası: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Token")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["magaza", "store", "tienda", "shop"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["magaza", "store", "tienda", "shop"], "btn_store"))
@user_allowed
def handle_store(message: Message):
    if require_linked_account(message.chat.id):
        send_daily_store_to_chat(message.chat.id)


@bot.message_handler(commands=["envanter", "loadout", "inventory", "profil", "ausruestung"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["envanter", "loadout", "inventory", "profil", "ausruestung"], "btn_loadout"))
@user_allowed
def handle_loadout(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    if not require_linked_account(chat_id):
        return

    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "upload_photo")
        status_msg = bot.reply_to(message, get_text(lang, "fetching_loadout"))
        loadout = client.fetch_player_loadout()

        profile_caption = build_loadout_profile_caption(loadout, lang)
        guns_text = build_loadout_guns_message(loadout, lang)

        if loadout.player_card_image:
            bot.send_photo(
                chat_id=chat_id,
                photo=loadout.player_card_image,
                caption=profile_caption,
                parse_mode="HTML"
            )
        else:
            bot.send_message(chat_id, profile_caption, parse_mode="HTML")

        nav_markup = InlineKeyboardMarkup()
        nav_markup.row(
            InlineKeyboardButton(text=get_text(lang, "btn_store"), callback_data="cb_store"),
            InlineKeyboardButton(text=get_text(lang, "btn_view_skins"), callback_data="cb_skins")
        )
        bot.send_message(chat_id, guns_text, reply_markup=nav_markup, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Envanter çekilirken hata oluştu: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Envanter")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["skindefteri", "skins", "collection", "coleccion", "sammlung"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["skindefteri", "skins", "collection", "coleccion", "sammlung"], "btn_skins"))
@user_allowed
def handle_owned_skins(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    if not require_linked_account(chat_id):
        return

    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "typing")
        status_msg = bot.reply_to(message, get_text(lang, "fetching_skins"))
        owned_dict = client.fetch_owned_skins()

        total_count = sum(len(skins) for skins in owned_dict.values())
        if total_count == 0:
            bot.reply_to(message, get_text(lang, "no_skins"))
            return

        lines = [
            get_text(lang, "skins_header", count=total_count),
            "──────────────────────"
        ]

        for w_name in sorted(owned_dict.keys()):
            skins = owned_dict[w_name]
            lines.append(f"\n🔫 <b>{w_name}</b> ({len(skins)}):")
            for s in skins:
                lines.append(f"  • {s}")

        lines.append("\n──────────────────────")
        lines.append(get_text(lang, "skins_footer"))

        nav_markup = InlineKeyboardMarkup()
        nav_markup.row(
            InlineKeyboardButton(text=get_text(lang, "btn_view_loadout"), callback_data="cb_loadout"),
            InlineKeyboardButton(text=get_text(lang, "btn_store"), callback_data="cb_store")
        )

        full_text = "\n".join(lines)
        if len(full_text) <= 4000:
            bot.send_message(chat_id, full_text, reply_markup=nav_markup, parse_mode="HTML")
        else:
            chunk = ""
            for line in lines:
                if len(chunk) + len(line) + 1 > 3800:
                    bot.send_message(chat_id, chunk, parse_mode="HTML")
                    chunk = line + "\n"
                else:
                    chunk += line + "\n"
            if chunk:
                bot.send_message(chat_id, chunk, reply_markup=nav_markup, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Sahip olunan skinler çekilirken hata: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Skin Defteri")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["cuzdan", "wallet", "billetera", "guthaben"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["cuzdan", "wallet", "billetera", "guthaben"], "btn_wallet"))
@user_allowed
def handle_wallet(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    if not require_linked_account(chat_id):
        return

    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "typing")
        tokens = client.auth_client.authenticate()
        shard = client._get_player_shard(tokens)
        wallet = client.fetch_wallet(tokens, shard)

        text = (
            f"{get_text(lang, 'wallet_title')}\n"
            "──────────────────────\n"
            f"🪙 <b>Valorant Points (VP):</b> <code>{wallet.vp:,} VP</code>\n"
            f"💠 <b>Radianite (RP):</b> <code>{wallet.radianite:,} RP</code>\n"
            f"🟣 <b>Kingdom Credits (KC):</b> <code>{wallet.kingdom_credits:,} / 10,000 KC</code>\n"
            "──────────────────────\n"
            f"{get_text(lang, 'server_shard')} <code>{shard.upper()}</code>"
        )
        markup = InlineKeyboardMarkup()
        markup.row(
            InlineKeyboardButton(text=get_text(lang, "btn_store"), callback_data="cb_store"),
            InlineKeyboardButton(text=get_text(lang, "btn_loadout"), callback_data="cb_loadout")
        )
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Cüzdan çekilirken hata: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Cüzdan")


@bot.message_handler(commands=["gecepazari", "nightmarket", "mercadonocturno", "nachtmarkt"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["gecepazari", "nightmarket", "mercadonocturno", "nachtmarkt"], "btn_nightmarket"))
@user_allowed
def handle_night_market(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    if not require_linked_account(chat_id):
        return

    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "upload_photo")
        status_msg = bot.send_message(chat_id, get_text(lang, "fetching_nightmarket"))
        res = client.fetch_daily_store()
        if not res.night_market:
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(text=get_text(lang, "btn_store"), callback_data="cb_store"))
            bot.send_message(chat_id, get_text(lang, "nightmarket_inactive"), reply_markup=markup, parse_mode="HTML")
            return

        lines = [
            get_text(lang, "nightmarket_title"),
            "──────────────────────"
        ]
        for item in res.night_market:
            lines.append(
                f"• <b>{item.name}</b>\n"
                f"  <s>{item.original_price:,} VP</s> ➡️ <b>{item.discounted_price:,} VP</b> (%{item.discount_percent})"
            )
        full_caption = "\n".join(lines)
        media_group = []
        for i, item in enumerate(res.night_market):
            caption = full_caption if i == 0 else ""
            icon = item.icon_url or "https://media.valorant-api.com/competitivetiers/03621f52-342b-cf4e-4f86-9350a49c6d04/0/largeicon.png"
            media_group.append(InputMediaPhoto(media=icon, caption=caption, parse_mode="HTML"))

        bot.send_media_group(chat_id, media=media_group)
    except Exception as e:
        logger.error(f"Gece Pazarı çekilirken hata: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Gece Pazarı")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["aksesuar", "accessory", "accesorios", "zubehoer"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["aksesuar", "accessory", "accesorios", "zubehoer"], "btn_accessory"))
@user_allowed
def handle_accessory(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    if not require_linked_account(chat_id):
        return

    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "upload_photo")
        status_msg = bot.send_message(chat_id, get_text(lang, "fetching_accessory"))
        res = client.fetch_daily_store()
        if not res.accessory_store:
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(text=get_text(lang, "btn_store"), callback_data="cb_store"))
            bot.send_message(chat_id, get_text(lang, "accessory_inactive"), reply_markup=markup, parse_mode="HTML")
            return

        lines = [
            get_text(lang, "accessory_title"),
            f"{get_text(lang, 'remaining_time')} {format_remaining_time(res.accessory_remaining_seconds, lang)}",
            "──────────────────────"
        ]
        for item in res.accessory_store:
            lines.append(
                f"• <b>[{item.item_type_name}]</b> {item.name}: <b>{item.price:,} KC</b>"
            )
        full_caption = "\n".join(lines)
        media_group = []
        for i, item in enumerate(res.accessory_store):
            caption = full_caption if i == 0 else ""
            icon = item.icon_url or "https://media.valorant-api.com/competitivetiers/03621f52-342b-cf4e-4f86-9350a49c6d04/0/largeicon.png"
            media_group.append(InputMediaPhoto(media=icon, caption=caption, parse_mode="HTML"))

        bot.send_media_group(chat_id, media=media_group)
    except Exception as e:
        logger.error(f"Aksesuar mağazası çekilirken hata: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Aksesuar")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["bildirim", "notify", "notificaciones", "benachrichtigung"])
@user_allowed
def handle_toggle_notify(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    new_state = user_db.toggle_daily_notify(chat_id)
    status_label = get_text(lang, "notify_on" if new_state else "notify_off")
    desc = get_text(lang, "notify_on_desc" if new_state else "notify_off_desc")

    text = get_text(lang, "notify_title", status=status_label) + desc
    bot.send_message(chat_id, text, parse_mode="HTML")


@bot.message_handler(commands=["cikis", "logout", "salir", "abmelden"])
@user_allowed
def handle_logout(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    client = get_store_client(chat_id)
    client.auth_client.clear_session()
    user_db.unlink_riot(chat_id)

    bot.send_message(
        chat_id,
        get_text(lang, "logout_msg"),
        reply_markup=get_main_menu_keyboard(lang),
        parse_mode="HTML"
    )


@bot.message_handler(commands=["kullanicilar", "users", "admin"])
@user_allowed
def handle_admin_users(message: Message):
    chat_id = message.chat.id
    if chat_id != config.ADMIN_CHAT_ID:
        bot.send_message(chat_id, "⚠️ Bu komut yalnızca bot yöneticisine özeldir.", parse_mode="HTML")
        return

    all_users = user_db.get_all_users()
    lines = [
        f"👥 <b>KAYITLI BOT KULLANICILARI</b> (Toplam: <b>{len(all_users)}</b>)",
        "──────────────────────"
    ]
    for idx, u in enumerate(all_users, 1):
        uname = f"@{u.username}" if u.username else (u.first_name or "İsimsiz")
        riot = u.riot_name or "<i>Hesap Bağlı Değil</i>"
        notify = "🔔 Açık" if u.daily_notify else "🔕 Kapalı"
        flag = SUPPORTED_LANGUAGES.get(u.language, {}).get("flag", "🌐")
        lines.append(f"{idx}. {uname} (ID: <code>{u.chat_id}</code>)\n   🎮 {riot} [{u.shard.upper()}] | {flag} | {notify}")

    bot.send_message(chat_id, "\n".join(lines), parse_mode="HTML")


@bot.message_handler(commands=["durum", "status", "estado"])
@bot.message_handler(func=lambda m: is_command_or_button(m, ["durum", "status", "estado"], "btn_status"))
@user_allowed
def handle_status(message: Message):
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    user_prof = user_db.get_user(chat_id)
    riot_info = user_prof.riot_name if (user_prof and user_prof.riot_name) else "—"
    notify_info = "Açık (03:01)" if (user_prof and user_prof.daily_notify) else "Kapalı"

    text = (
        f"{get_text(lang, 'status_title')}\n"
        "──────────────────────\n"
        f"{get_text(lang, 'status_active')}\n"
        f"{get_text(lang, 'status_account')} <code>{riot_info}</code>\n"
        f"{get_text(lang, 'status_notify')} <code>{notify_info}</code>\n"
        f"{get_text(lang, 'status_multi')} <code>{'Aktif' if config.ALLOW_ALL_USERS else 'Özel'}</code>\n"
        f"{get_text(lang, 'status_scheduler')}\n"
        "──────────────────────\n"
        f"{get_text(lang, 'status_footer')}"
    )
    markup = InlineKeyboardMarkup()
    markup.row(
        InlineKeyboardButton(text=get_text(lang, "btn_store"), callback_data="cb_store"),
        InlineKeyboardButton(text=get_text(lang, "btn_wallet"), callback_data="cb_wallet"),
        InlineKeyboardButton(text=get_text(lang, "btn_loadout"), callback_data="cb_loadout")
    )
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")


@bot.callback_query_handler(func=lambda call: True)
def handle_callback_query(call: CallbackQuery):
    """Inline buton tıklamalarını yönetir."""
    chat_id = call.message.chat.id
    lang = get_user_lang(chat_id)

    if not config.ALLOW_ALL_USERS and chat_id != config.ADMIN_CHAT_ID:
        bot.answer_callback_query(call.id, get_text(lang, "unauthorized_btn"), show_alert=True)
        return

    if call.from_user and not call.from_user.is_bot:
        user_db.register_or_update_user(
            chat_id,
            call.from_user.username,
            call.from_user.first_name
        )

    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    data = call.data

    # Dil seçimi callback'leri
    if data.startswith("set_lang_"):
        new_lang = data.replace("set_lang_", "")
        if new_lang in SUPPORTED_LANGUAGES:
            user_db.set_user_language(chat_id, new_lang)
            setup_chat_commands(chat_id, new_lang)
            # Dil değişince istemci önbelleğini sıfırla
            for k in list(_store_clients.keys()):
                if k[0] == chat_id:
                    del _store_clients[k]

            bot.send_message(
                chat_id,
                get_text(new_lang, "lang_changed"),
                reply_markup=get_main_menu_keyboard(new_lang),
                parse_mode="HTML"
            )
        return

    if data == "cb_store":
        if require_linked_account(chat_id):
            send_daily_store_to_chat(chat_id)
    elif data == "cb_loadout":
        handle_loadout(call.message)
    elif data == "cb_wallet":
        handle_wallet(call.message)
    elif data == "cb_accessory":
        handle_accessory(call.message)
    elif data == "cb_nightmarket":
        handle_night_market(call.message)
    elif data == "cb_skins":
        handle_owned_skins(call.message)
    elif data == "cb_token":
        handle_token_command(call.message)
    elif data == "cb_help":
        handle_start(call.message)
    elif data == "cb_status":
        handle_status(call.message)


@bot.message_handler(func=lambda m: True)
@user_allowed
def handle_fallback(message: Message):
    """Tanımlanamayan mesajlarda kullanıcıya ana menüyü gösterir."""
    chat_id = message.chat.id
    lang = get_user_lang(chat_id)
    bot.send_message(
        chat_id,
        get_text(lang, "fallback_msg"),
        reply_markup=get_main_menu_keyboard(lang),
        parse_mode="HTML"
    )


def scheduled_job():
    """Her gece saat 03:01'de tüm aktif kullanıcılar için mağazayı çeker ve gönderir."""
    logger.info("Zamanlanmış görev tetiklendi (Saat 03:01). Tüm aktif kullanıcılar taranıyor...")
    try:
        active_users = user_db.get_all_active_users()
        logger.info(f"Bildirim alacak toplam kullanıcı sayısı: {len(active_users)}")
        for u in active_users:
            client = get_store_client(u.chat_id)
            if client.auth_client.has_saved_tokens():
                try:
                    send_daily_store_to_chat(u.chat_id)
                except Exception as e:
                    logger.error(f"Zamanlanmış mağaza gönderiminde hata (Chat ID {u.chat_id}): {e}")
    except Exception as e:
        logger.error(f"Zamanlayıcı genel hatası: {e}", exc_info=True)


def start_scheduler():
    """APScheduler'ı Europe/Istanbul saat dilimiyle başlatır."""
    istanbul_tz = pytz.timezone("Europe/Istanbul")
    scheduler = BackgroundScheduler(timezone=istanbul_tz)

    trigger = CronTrigger(hour=3, minute=1, timezone=istanbul_tz)
    scheduler.add_job(
        scheduled_job,
        trigger=trigger,
        id="valorant_daily_store_job",
        replace_existing=True
    )
    scheduler.start()
    logger.info("APScheduler başlatıldı: Her gece 03:01 (Europe/Istanbul) için zamanlandı.")
    return scheduler


if __name__ == "__main__":
    logger.info("Valorant Store Bot başlatılıyor...")

    # Varsayılan komut menüsünü kaydet
    setup_default_bot_commands()

    # Zamanlayıcıyı başlat
    scheduler = start_scheduler()

    # Telegram bot polling döngüsü
    try:
        logger.info("Bot dinlemede... (Çoklu dil ve kullanıcı polling aktif)")
        bot.infinity_polling(timeout=25, long_polling_timeout=15)
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot durduruluyor...")
        scheduler.shutdown()
        sys.exit(0)
    except Exception as err:
        logger.critical(f"Beklenmeyen bot hatası: {err}", exc_info=True)
        scheduler.shutdown()
        sys.exit(1)
