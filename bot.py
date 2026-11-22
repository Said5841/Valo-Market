"""
bot.py - Çoklu Kullanıcı (Multi-User) Destekli Valorant Telegram Botu.
valapidocs.techchrism.me ve ValorantClientAPI standartlarına tam uyumludur.
Her kullanıcı kendi Riot oturumunu (token/cookie) tamamen izole bir şekilde kullanır.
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
    BotCommand,
    CallbackQuery,
    Message
)
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

import config
from riot_auth import RiotAuthError
from user_manager import UserManager, UserProfile
from valorant_store import (
    ValorantStoreClient,
    StoreResult,
    PlayerLoadoutResult,
    CATEGORY_TITLES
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

# Kullanıcı bazlı izole ValorantStoreClient önbelleği
_store_clients: Dict[int, ValorantStoreClient] = {}


def get_store_client(chat_id: int) -> ValorantStoreClient:
    """Belirtilen kullanıcı (chat_id) için izole edilmiş ValorantStoreClient döndürür."""
    if chat_id not in _store_clients:
        _store_clients[chat_id] = ValorantStoreClient(user_id=chat_id)
    return _store_clients[chat_id]


# Kalıcı Klavye Menü Butonları
BTN_STORE = "🛒 Günlük Mağaza"
BTN_LOADOUT = "🎒 Envanter & Profil"
BTN_WALLET = "💰 Cüzdan Bakiyesi"
BTN_ACCESSORY = "🟣 Aksesuar Mağazası"
BTN_NIGHTMARKET = "🌙 Gece Pazarı"
BTN_SKINS = "📦 Skin Defteri"
BTN_TOKEN = "🔑 Giriş / Token"
BTN_HELP = "ℹ️ Nasıl Kullanılır?"
BTN_STATUS = "⚙️ Bot Durumu"


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Kullanıcının klavyesinin üzerinde her zaman hazır duran kalıcı menü butonları."""
    markup = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(KeyboardButton(BTN_STORE), KeyboardButton(BTN_LOADOUT))
    markup.add(KeyboardButton(BTN_WALLET), KeyboardButton(BTN_ACCESSORY))
    markup.add(KeyboardButton(BTN_NIGHTMARKET), KeyboardButton(BTN_SKINS))
    markup.add(KeyboardButton(BTN_TOKEN), KeyboardButton(BTN_HELP))
    return markup


def setup_bot_commands() -> None:
    """Telegram sohbetindeki '/' menü butonuna komutları ve açıklamalarını kaydeder."""
    commands = [
        BotCommand("magaza", "🛒 Günlük 4 mağaza teklifi, paket ve fiyatlar"),
        BotCommand("envanter", "🎒 Kuşanılan silahlar, seviye ve profil kartı"),
        BotCommand("cuzdan", "💰 VP, Radyanit (RP) ve KC bakiyeleri"),
        BotCommand("aksesuar", "🟣 Kingdom Credits Aksesuar Mağazası"),
        BotCommand("gecepazari", "🌙 Gece Pazarı indirimli teklifleri"),
        BotCommand("skindefteri", "📦 Hesaptaki tüm skinlerin tam koleksiyonu"),
        BotCommand("token", "🔑 Giriş linki al ve Riot token yenile"),
        BotCommand("bildirim", "🔔 03:01 günlük mağaza bildirimini aç/kapat"),
        BotCommand("cikis", "🚪 Bağlı Riot hesabının oturumunu kapat"),
        BotCommand("yardim", "ℹ️ Botun kullanımı ve detaylı rehber"),
        BotCommand("durum", "⚙️ Bot ve sunucu çalışma durumu"),
    ]
    try:
        bot.set_my_commands(commands)
        logger.info("Telegram komut menüsü (set_my_commands) başarıyla kaydedildi.")
    except Exception as e:
        logger.warning(f"Telegram komut menüsü kaydedilemedi: {e}")


def user_allowed(func):
    """
    Kullanıcının botu kullanma yetkisini kontrol eder.
    ALLOW_ALL_USERS=True ise bota yazan herkes kendi Riot hesabını bağlayarak kullanabilir.
    ALLOW_ALL_USERS=False ise yalnızca ADMIN_CHAT_ID kullanabilir.
    """
    @functools.wraps(func)
    def wrapper(message: Message, *args, **kwargs):
        chat_id = message.chat.id
        if not config.ALLOW_ALL_USERS and chat_id != config.ADMIN_CHAT_ID:
            user_info = f"@{message.from_user.username}" if (message.from_user and message.from_user.username) else "Bilinmeyen"
            logger.warning(f"Yetkisiz erişim denemesi! Chat ID: {chat_id}, Kullanıcı: {user_info}")
            bot.send_message(
                chat_id,
                "🔒 <b>Bu bot şu anda özel (private) erişim modundadır.</b>\n\n"
                "Kullanabilmek için lütfen bot yöneticisi ile iletişime geçin.",
                parse_mode="HTML"
            )
            return

        # Kullanıcıyı veritabanında kaydet veya güncelle (inline callback'lerde message.from_user bottur, onu ezme)
        if message.from_user and not message.from_user.is_bot:
            user_db.register_or_update_user(
                chat_id,
                message.from_user.username,
                message.from_user.first_name
            )

        return func(message, *args, **kwargs)
    return wrapper


def require_linked_account(chat_id: int) -> bool:
    """Kullanıcının Riot oturumu olup olmadığını kontrol eder. Yoksa giriş yapmaya yönlendirir."""
    client = get_store_client(chat_id)
    if not client.auth_client.has_saved_tokens():
        auth_url = client.auth_client.get_browser_auth_url()
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton(text="🌐 Riot Giriş Sayfasına Git ↗️", url=auth_url))
        text = (
            "⚠️ <b>Henüz Bir Riot Hesabı Bağlamadınız!</b>\n"
            "──────────────────────\n"
            "Mağazanızı, cüzdanınızı ve envanterinizi görebilmek için önce Riot hesabınızla giriş yapmanız gerekir.\n\n"
            "👉 <b>Nasıl Bağlanır?</b>\n"
            "1️⃣ Aşağıdaki <b>'🌐 Riot Giriş Sayfasına Git'</b> butonuna dokunun.\n"
            "2️⃣ Açılan Riot sayfasında kullanıcı adı ve şifrenizle giriş yapın.\n"
            "3️⃣ Yönlendirildiğiniz sayfanın linkini kopyalayıp bu sohbete gönderin.\n\n"
            "🔒 <i>Şifreniz bota asla kaydedilmez. Her kullanıcının verileri tamamen izoledir.</i>"
        )
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")
        return False
    return True


def format_remaining_time(seconds: int) -> str:
    """Kalan saniyeyi 'X saat Y dakika' formatına çevirir."""
    if seconds <= 0:
        return "Yenileniyor..."
    td = timedelta(seconds=seconds)
    hours = td.seconds // 3600
    minutes = (td.seconds % 3600) // 60
    return f"{hours} saat {minutes} dakika"


def handle_error_with_guidance(chat_id: int, error: Exception, context_name: str = "İşlem") -> None:
    """Hataları analiz eder; token süresi bitmişse tek tıkla yenileme butonu gösterir."""
    err_str = str(error)
    is_auth_error = isinstance(error, RiotAuthError) or any(
        kw in err_str.lower()
        for kw in ["token", "401", "unauthorized", "oturum", "expired", "forbidden", "cookie"]
    )

    if is_auth_error:
        client = get_store_client(chat_id)
        auth_url = client.auth_client.get_browser_auth_url()
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton(text="🌐 Riot Giriş Sayfasına Git ↗️", url=auth_url))

        msg = (
            "⚠️ <b>Riot Oturumunuzun Süresi Dolmuş!</b>\n"
            "──────────────────────\n"
            "Riot Games güvenlik sebebiyle oturum anahtarlarını belirli aralıklarla sonlandırır.\n\n"
            "👉 <b>Çözüm Çok Kolay:</b>\n"
            "1. Aşağıdaki <b>'🌐 Riot Giriş Sayfasına Git'</b> butonuna dokunun.\n"
            "2. Giriş yaptıktan sonra yönlendirildiğiniz sayfanın linkini bu sohbete yapıştırıp gönderin.\n\n"
            "Oturumunuz anında yenilenecektir!"
        )
        bot.send_message(chat_id, msg, reply_markup=markup, parse_mode="HTML")
    else:
        bot.send_message(
            chat_id,
            f"❌ <b>{context_name} sırasında bir hata oluştu:</b>\n<code>{err_str}</code>\n\n"
            "💡 <i>Sorun devam ederse <b>🔑 Giriş / Token</b> butonu ile oturumunuzu tazelemeyi deneyebilirsiniz.</i>",
            parse_mode="HTML"
        )


def build_store_caption(store_result: StoreResult) -> str:
    """Telegram albümünün ilk fotoğrafına eklenecek zengin başlık metnini hazırlar."""
    lines = [
        "🛒 <b>GÜNLÜK VALORANT MAĞAZANIZ</b>",
        f"🌍 <b>Sunucu (Shard):</b> <code>{store_result.shard.upper()}</code>",
        f"⏱ <b>Kalan Süre:</b> {format_remaining_time(store_result.remaining_seconds)}",
    ]

    # Cüzdan Bakiyesi
    if store_result.wallet:
        w = store_result.wallet
        lines.append(f"💰 <b>Cüzdan:</b> 🪙 {w.vp:,} VP | 💠 {w.radianite:,} RP | 🟣 {w.kingdom_credits:,} KC")

    # Öne Çıkan Paket
    if store_result.bundle:
        b = store_result.bundle
        lines.append(f"📦 <b>Öne Çıkan Paket:</b> {b.name} (🪙 {b.price:,} VP)")

    lines.append("──────────────────────")
    for idx, item in enumerate(store_result.items, 1):
        price_text = f" • <b>{item.price:,} VP</b>" if item.price else ""
        lines.append(f"{idx}️⃣ <b>{item.name}</b>{price_text}")

    if store_result.accessory_store:
        lines.append("──────────────────────")
        lines.append(f"🟣 <b>Aksesuar Mağazası:</b> {len(store_result.accessory_store)} teklif mevcut")

    if store_result.night_market:
        lines.append("──────────────────────")
        lines.append("🌙 <b>Gece Pazarı Aktif!</b> (İndirimli tekliflerinizi görüntüleyebilirsiniz)")

    lines.append("──────────────────────")
    lines.append("✨ <i>İyi oyunlar!</i>")
    return "\n".join(lines)


def build_loadout_profile_caption(loadout: PlayerLoadoutResult) -> str:
    """Oyuncu kartı fotoğrafının altına eklenecek profil özet metnini hazırlar."""
    return (
        "🎴 <b>VALORANT OYUNCU PROFİLİ</b>\n"
        f"👤 <b>Oyuncu:</b> <code>{loadout.player_name}</code>\n"
        f"🎖 <b>Hesap Seviyesi:</b> <code>{loadout.account_level}</code>\n"
        f"🏷 <b>Unvan:</b> <i>{loadout.player_title or 'Belirtilmemiş'}</i>\n"
        f"🖼 <b>Kart:</b> {loadout.player_card_name}\n"
        f"🌍 <b>Sunucu (Shard):</b> <code>{loadout.shard.upper()}</code>\n"
        f"📦 <b>Toplam Sahip Olunan Skin:</b> <b>{loadout.total_owned_skins} Adet</b>\n"
        "──────────────────────\n"
        "👇 <i>Kuşanılan tüm silah ve kaplamalar aşağıda listelenmiştir.</i>"
    )


def build_loadout_guns_message(loadout: PlayerLoadoutResult) -> str:
    """Kuşanılmış tüm silahları kategorilerine göre listeleyen mesaj metnini hazırlar."""
    lines = [
        "🎒 <b>KUŞANILAN SİLAHLAR & ENCOUNTER (LOADOUT)</b>",
        "──────────────────────"
    ]
    current_cat = None
    for g in loadout.guns:
        if g.category != current_cat:
            current_cat = g.category
            cat_title = CATEGORY_TITLES.get(current_cat, "🔫 DİĞER")
            lines.append(f"\n<b>{cat_title}</b>")

        charm_txt = f" <i>(Uğurluk: {g.charm_name})</i>" if g.charm_name else ""
        lines.append(f"• <b>{g.weapon_name}:</b> {g.skin_name}{charm_txt}")

    lines.append("\n──────────────────────")
    lines.append("✨ <i>Tüm skin koleksiyonunuz için '📦 Skin Defteri' butonunu kullanabilirsiniz.</i>")
    return "\n".join(lines)


def send_daily_store_to_chat(chat_id: int) -> None:
    """Kullanıcının mağazasını çeker ve Telegram sohbetine fotoğraf albümü olarak gönderir."""
    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "upload_photo")
        status_msg = bot.send_message(chat_id, "🔍 <i>Günlük mağaza verileri Riot sunucularından çekiliyor...</i>")
        store_result = client.fetch_daily_store()

        if not store_result.items:
            bot.send_message(chat_id, "⚠️ Günlük mağazada listelenecek eşya bulunamadı.")
            return

        caption = build_store_caption(store_result)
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
            InlineKeyboardButton(text="💰 Cüzdan Bakiyesi", callback_data="cb_wallet"),
            InlineKeyboardButton(text="🎒 Envanter & Profil", callback_data="cb_loadout")
        )
        extra_btns = []
        if store_result.accessory_store:
            extra_btns.append(InlineKeyboardButton(text="🟣 Aksesuar", callback_data="cb_accessory"))
        if store_result.night_market:
            extra_btns.append(InlineKeyboardButton(text="🌙 Gece Pazarı", callback_data="cb_nightmarket"))
        if extra_btns:
            nav_markup.row(*extra_btns)

        bot.send_message(
            chat_id,
            "💡 <i>Hızlı işlemler için dokunabilirsiniz:</i>",
            reply_markup=nav_markup,
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Mağaza gönderilirken hata oluştu (Chat ID {chat_id}): {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Mağaza Sorgulama")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["start", "yardim", "help"])
@bot.message_handler(func=lambda m: bool(m.text and m.text.strip().lower() in [BTN_HELP.lower(), "yardım", "yardim", "help"]))
@user_allowed
def handle_start(message: Message):
    chat_id = message.chat.id
    client = get_store_client(chat_id)
    has_account = client.auth_client.has_saved_tokens()
    user_prof = user_db.get_user(chat_id)

    status_line = ""
    if has_account and user_prof and user_prof.riot_name:
        status_line = f"👤 <b>Bağlı Riot Hesabı:</b> <code>{user_prof.riot_name}</code> [{user_prof.shard.upper()}]\n\n"
    elif not has_account:
        status_line = "⚠️ <b>Durum:</b> Henüz bir Riot hesabı bağlı değil. (Başlamak için <b>🔑 Giriş / Token</b> butonuna dokunun)\n\n"

    welcome_text = (
        "👋 <b>Valorant Asistanı'na Hoş Geldiniz!</b>\n\n"
        f"{status_line}"
        "Bu bot ile oyuna girmeden Valorant mağazanızı, cüzdanınızı, "
        "envanterinizi ve Gece Pazarı'nı doğrudan Telegram'dan takip edebilirsiniz.\n\n"
        "👥 <b>Çoklu Kullanıcı Desteği:</b>\n"
        "Her kullanıcı kendi Riot hesabını bağlayabilir. Tokenlarınız ve mağazanız tamamen size özeldir; "
        "farklı kullanıcıların hesapları asla birbirine karışmaz.\n\n"
        "📱 <b>Hızlı Menü Butonları:</b>\n"
        "🛒 <b>Günlük Mağaza:</b> Size özel günlük 4 silah skini ve VP fiyatları\n"
        "🎒 <b>Envanter & Profil:</b> Kuşanılan silahlar, seviye ve oyuncu kartı\n"
        "💰 <b>Cüzdan Bakiyesi:</b> VP, Radyanit (RP) ve Kingdom Credits (KC)\n"
        "🟣 <b>Aksesuar Mağazası:</b> KC ile satın alınabilen haftalık aksesuarlar\n"
        "🌙 <b>Gece Pazarı:</b> Aktif olduğunda indirimli kişisel teklifleriniz\n"
        "📦 <b>Skin Defteri:</b> Hesabınızdaki tüm silah skinlerinin koleksiyonu\n"
        "🔑 <b>Giriş / Token:</b> Riot oturumunuzu güvenle bağlama / yenileme\n\n"
        "⏰ <b>Otomatik Bildirim:</b> Her gece Türkiye saatiyle <b>03:01</b>'de yeni mağazanız otomatik olarak gönderilir."
    )
    bot.send_message(
        chat_id,
        welcome_text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )


@bot.message_handler(commands=["token", "giris", "login"])
@bot.message_handler(func=lambda m: bool(m.text and m.text.strip().lower() in [BTN_TOKEN.lower(), "giriş", "giris", "token", "login"]))
@user_allowed
def handle_token_command(message: Message):
    chat_id = message.chat.id
    client = get_store_client(chat_id)
    auth_url = client.auth_client.get_browser_auth_url()
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(text="🌐 Riot Giriş Sayfasına Git ↗️", url=auth_url))

    text = (
        "🔑 <b>RIOT HESAP GİRİŞİ & TOKEN YENİLEME</b>\n"
        "──────────────────────\n"
        "Botun mağazanızı görebilmesi için resmi Riot Games oturumuna ihtiyaç vardır. "
        "Şifrenizi kesinlikle bota yazmazsınız!\n\n"
        "<b>Adım Adım Nasıl Yapılır?</b>\n"
        "1️⃣ Aşağıdaki <b>'🌐 Riot Giriş Sayfasına Git'</b> butonuna dokunun.\n"
        "2️⃣ Açılan resmi Riot sayfasında kullanıcı adı ve şifrenizle giriş yapın (2FA varsa kodu girin).\n"
        "3️⃣ Giriş yaptıktan sonra sayfa <code>playvalorant.com</code> adresine yönlendirilecektir.\n"
        "4️⃣ Tarayıcının adres çubuğundaki linkin tamamını kopyalayın (<code>...#access_token=...</code>).\n"
        "5️⃣ Kopyaladığınız linki <b>doğrudan bu sohbete yapıştırıp mesaj olarak gönderin</b>.\n\n"
        "🔒 <b>Güvenlik & Gizlilik:</b>\n"
        "• Şifreniz Riot sunucularında kalır, bota asla gelmez.\n"
        "• Hesabınız yalnızca sizin Telegram Chat ID'nize özel olarak saklanır.\n"
        "• Gönderdiğiniz linkteki oturum anahtarı kaydedildikten hemen sonra mesajınız <b>otomatik olarak silinir</b>."
    )
    bot.send_message(
        chat_id,
        text,
        reply_markup=markup,
        disable_web_page_preview=True,
        parse_mode="HTML"
    )


@bot.message_handler(func=lambda m: bool(m.text and "access_token=" in m.text))
@user_allowed
def handle_redirect_url_message(message: Message):
    chat_id = message.chat.id
    status_msg = None
    try:
        bot.send_chat_action(chat_id, "typing")
        status_msg = bot.reply_to(message, "⏳ <i>Giriş bağlantısı doğrulanıyor ve hesabınız bağlanıyor...</i>")
        client = get_store_client(chat_id)
        tokens = client.auth_client.authenticate_with_redirect_url(message.text)
        player_name = client._decode_player_name(tokens.id_token)
        shard = client._get_player_shard(tokens)

        # Veritabanında kullanıcının Riot bilgilerini güncelle
        user_db.update_riot_info(chat_id, player_name, shard)

        # Güvenlik için token linkini sohbetten sil
        try:
            bot.delete_message(chat_id, message.message_id)
        except Exception:
            pass

        success_text = (
            "✅ <b>Giriş Başarılı! Riot Hesabınız Bağlandı.</b>\n"
            "──────────────────────\n"
            f"👤 <b>Oyuncu:</b> <code>{player_name}</code>\n"
            f"🌍 <b>Sunucu (Shard):</b> <code>{shard.upper()}</code>\n"
            "──────────────────────\n"
            "🎉 Artık aşağıdaki menü butonlarından dilediğinizi hemen kullanabilirsiniz!"
        )
        quick_markup = InlineKeyboardMarkup()
        quick_markup.row(
            InlineKeyboardButton(text="🛒 Günlük Mağaza", callback_data="cb_store"),
            InlineKeyboardButton(text="🎒 Envanter & Profil", callback_data="cb_loadout")
        )
        bot.send_message(
            chat_id,
            success_text,
            reply_markup=get_main_menu_keyboard(),
            parse_mode="HTML"
        )
        bot.send_message(
            chat_id,
            "👇 <i>Hemen görüntülemek istediğiniz bölümü seçin:</i>",
            reply_markup=quick_markup,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Token güncelleme hatası: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Token Güncelleme")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["magaza", "store"])
@bot.message_handler(func=lambda m: bool(m.text and m.text.strip().lower() in [BTN_STORE.lower(), "mağaza", "magaza", "store"]))
@user_allowed
def handle_store(message: Message):
    if require_linked_account(message.chat.id):
        send_daily_store_to_chat(message.chat.id)


@bot.message_handler(commands=["envanter", "loadout", "inventory", "profil"])
@bot.message_handler(func=lambda m: bool(m.text and m.text.strip().lower() in [BTN_LOADOUT.lower(), "envanter", "profil", "loadout", "inventory"]))
@user_allowed
def handle_loadout(message: Message):
    chat_id = message.chat.id
    if not require_linked_account(chat_id):
        return

    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "upload_photo")
        status_msg = bot.reply_to(message, "🎒 <i>Oyuncu envanteri ve kuşanılan skinler Riot sunucularından çekiliyor...</i>")
        loadout = client.fetch_player_loadout()

        profile_caption = build_loadout_profile_caption(loadout)
        guns_text = build_loadout_guns_message(loadout)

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
            InlineKeyboardButton(text="🛒 Günlük Mağaza", callback_data="cb_store"),
            InlineKeyboardButton(text="📦 Tüm Skin Koleksiyonu", callback_data="cb_skins")
        )
        bot.send_message(chat_id, guns_text, reply_markup=nav_markup, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Envanter çekilirken hata oluştu: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Envanter Görüntüleme")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["skindefteri", "skins", "sahipolunanlar"])
@bot.message_handler(func=lambda m: bool(m.text and m.text.strip().lower() in [BTN_SKINS.lower(), "skin defteri", "skindefteri", "skinler", "skins"]))
@user_allowed
def handle_owned_skins(message: Message):
    chat_id = message.chat.id
    if not require_linked_account(chat_id):
        return

    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "typing")
        status_msg = bot.reply_to(message, "📦 <i>Sahip olduğunuz tüm silah skinleri taranıyor...</i>")
        owned_dict = client.fetch_owned_skins()

        total_count = sum(len(skins) for skins in owned_dict.values())
        if total_count == 0:
            bot.reply_to(message, "⚠️ Hesabınızda kayıtlı silah skini bulunamadı.")
            return

        lines = [
            f"📦 <b>SAHİP OLUNAN TÜM SKİNLER</b> (Toplam: <b>{total_count} Adet</b>)",
            "──────────────────────"
        ]

        for w_name in sorted(owned_dict.keys()):
            skins = owned_dict[w_name]
            lines.append(f"\n🔫 <b>{w_name}</b> ({len(skins)} Adet):")
            for s in skins:
                lines.append(f"  • {s}")

        lines.append("\n──────────────────────")
        lines.append("✨ <i>Kuşanılan skinleri görmek için aşağıdaki butona dokunabilirsiniz.</i>")

        nav_markup = InlineKeyboardMarkup()
        nav_markup.row(
            InlineKeyboardButton(text="🎒 Kuşanılan Envanter", callback_data="cb_loadout"),
            InlineKeyboardButton(text="🛒 Günlük Mağaza", callback_data="cb_store")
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
        logger.error(f"Sahip olunan skinler çekilirken hata oluştu: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Skin Defteri Görüntüleme")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["cuzdan", "wallet", "bakiye"])
@bot.message_handler(func=lambda m: bool(m.text and m.text.strip().lower() in [BTN_WALLET.lower(), "cüzdan", "cuzdan", "bakiye", "wallet"]))
@user_allowed
def handle_wallet(message: Message):
    chat_id = message.chat.id
    if not require_linked_account(chat_id):
        return

    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "typing")
        tokens = client.auth_client.authenticate()
        shard = client._get_player_shard(tokens)
        wallet = client.fetch_wallet(tokens, shard)
        text = (
            "💰 <b>VALORANT CÜZDAN BİLGİNİZ</b>\n"
            "──────────────────────\n"
            f"🪙 <b>Valorant Points (VP):</b> <code>{wallet.vp:,} VP</code>\n"
            f"💠 <b>Radyanit Puanı (RP):</b> <code>{wallet.radianite:,} RP</code>\n"
            f"🟣 <b>Kingdom Credits (KC):</b> <code>{wallet.kingdom_credits:,} / 10,000 KC</code>\n"
            "──────────────────────\n"
            f"🌍 <b>Sunucu (Shard):</b> <code>{shard.upper()}</code>"
        )
        markup = InlineKeyboardMarkup()
        markup.row(
            InlineKeyboardButton(text="🛒 Günlük Mağaza", callback_data="cb_store"),
            InlineKeyboardButton(text="🎒 Envanter & Profil", callback_data="cb_loadout")
        )
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Cüzdan çekilirken hata: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Cüzdan Sorgulama")


@bot.message_handler(commands=["gecepazari", "nightmarket"])
@bot.message_handler(func=lambda m: bool(m.text and m.text.strip().lower() in [BTN_NIGHTMARKET.lower(), "gece pazarı", "gecepazari", "nightmarket"]))
@user_allowed
def handle_night_market(message: Message):
    chat_id = message.chat.id
    if not require_linked_account(chat_id):
        return

    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "upload_photo")
        status_msg = bot.send_message(chat_id, "🌙 <i>Gece Pazarı kontrol ediliyor...</i>")
        res = client.fetch_daily_store()
        if not res.night_market:
            text = (
                "🌙 <b>VALORANT GECE PAZARI</b>\n"
                "──────────────────────\n"
                "ℹ️ <b>Gece Pazarı şu anda aktif değil.</b>\n\n"
                "Riot Games belirli dönemlerde Gece Pazarı etkinliği başlatır. "
                "Etkinlik başladığında indirimli silah teklifleriniz burada görüntülenecektir."
            )
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(text="🛒 Günlük Mağazayı Gör", callback_data="cb_store"))
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")
            return

        lines = [
            "🌙 <b>VALORANT GECE PAZARINIZ</b>",
            "──────────────────────"
        ]
        media_group = []
        for i, item in enumerate(res.night_market):
            lines.append(
                f"• <b>{item.name}</b>\n"
                f"  <s>{item.original_price:,} VP</s> ➡️ <b>{item.discounted_price:,} VP</b> (%{item.discount_percent} İndirim)"
            )
            caption = "\n".join(lines) if i == 0 else ""
            icon = item.icon_url or "https://media.valorant-api.com/competitivetiers/03621f52-342b-cf4e-4f86-9350a49c6d04/0/largeicon.png"
            media_group.append(InputMediaPhoto(media=icon, caption=caption, parse_mode="HTML"))

        bot.send_media_group(chat_id, media=media_group)
    except Exception as e:
        logger.error(f"Gece Pazarı çekilirken hata: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Gece Pazarı Sorgulama")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["aksesuar", "accessory"])
@bot.message_handler(func=lambda m: bool(m.text and m.text.strip().lower() in [BTN_ACCESSORY.lower(), "aksesuar", "accessory"]))
@user_allowed
def handle_accessory(message: Message):
    chat_id = message.chat.id
    if not require_linked_account(chat_id):
        return

    status_msg = None
    try:
        client = get_store_client(chat_id)
        bot.send_chat_action(chat_id, "upload_photo")
        status_msg = bot.send_message(chat_id, "🟣 <i>Aksesuar Mağazası (Kingdom Credits) kontrol ediliyor...</i>")
        res = client.fetch_daily_store()
        if not res.accessory_store:
            text = (
                "🟣 <b>VALORANT AKSESUAR MAĞAZASI</b>\n"
                "──────────────────────\n"
                "ℹ️ Aksesuar Mağazasında şu anda listelenecek teklif bulunamadı."
            )
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(text="🛒 Günlük Mağazayı Gör", callback_data="cb_store"))
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")
            return

        lines = [
            "🟣 <b>VALORANT AKSESUAR MAĞAZANIZ</b>",
            f"⏱ <b>Kalan Süre:</b> {format_remaining_time(res.accessory_remaining_seconds)}",
            "──────────────────────"
        ]
        media_group = []
        for i, item in enumerate(res.accessory_store):
            lines.append(
                f"• <b>[{item.item_type_name}]</b> {item.name}: <b>{item.price:,} KC</b>"
            )
            caption = "\n".join(lines) if i == 0 else ""
            icon = item.icon_url or "https://media.valorant-api.com/competitivetiers/03621f52-342b-cf4e-4f86-9350a49c6d04/0/largeicon.png"
            media_group.append(InputMediaPhoto(media=icon, caption=caption, parse_mode="HTML"))

        bot.send_media_group(chat_id, media=media_group)
    except Exception as e:
        logger.error(f"Aksesuar mağazası çekilirken hata: {e}", exc_info=True)
        handle_error_with_guidance(chat_id, e, "Aksesuar Mağazası Sorgulama")
    finally:
        if status_msg:
            try:
                bot.delete_message(chat_id, status_msg.message_id)
            except Exception:
                pass


@bot.message_handler(commands=["bildirim", "notify"])
@user_allowed
def handle_toggle_notify(message: Message):
    chat_id = message.chat.id
    new_state = user_db.toggle_daily_notify(chat_id)
    status_text = "🟢 <b>AÇIK</b>" if new_state else "🔴 <b>KAPALI</b>"
    text = (
        f"🔔 <b>Gece 03:01 Günlük Mağaza Bildirimi:</b> {status_text}\n"
        "──────────────────────\n"
    )
    if new_state:
        text += "Her gece saat 03:01'de güncellenen mağazanız otomatik olarak bu sohbete gönderilecektir."
    else:
        text += "Otomatik gece bildirimi kapatıldı. İstediğiniz zaman butonlara basarak mağazanızı görebilirsiniz."

    bot.send_message(chat_id, text, parse_mode="HTML")


@bot.message_handler(commands=["cikis", "logout"])
@user_allowed
def handle_logout(message: Message):
    chat_id = message.chat.id
    client = get_store_client(chat_id)
    client.auth_client.clear_session()
    user_db.unlink_riot(chat_id)

    text = (
        "🚪 <b>Riot Oturumu Kapatıldı!</b>\n"
        "──────────────────────\n"
        "Hesabınızın bağlantısı kaldırıldı ve kayıtlı oturum tokenlarınız sunucudan güvenle silindi.\n\n"
        "Dilediğiniz zaman <b>🔑 Giriş / Token</b> butonuna dokunarak yeni bir hesap bağlayabilirsiniz."
    )
    bot.send_message(chat_id, text, reply_markup=get_main_menu_keyboard(), parse_mode="HTML")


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
        lines.append(f"{idx}. {uname} (ID: <code>{u.chat_id}</code>)\n   🎮 {riot} [{u.shard.upper()}] | {notify}")

    bot.send_message(chat_id, "\n".join(lines), parse_mode="HTML")


@bot.message_handler(commands=["durum", "status"])
@bot.message_handler(func=lambda m: bool(m.text and m.text.strip().lower() in [BTN_STATUS.lower(), "durum", "status"]))
@user_allowed
def handle_status(message: Message):
    chat_id = message.chat.id
    user_prof = user_db.get_user(chat_id)
    riot_info = user_prof.riot_name if (user_prof and user_prof.riot_name) else "Bağlı Değil"
    notify_info = "Açık (03:01)" if (user_prof and user_prof.daily_notify) else "Kapalı"

    text = (
        "⚙️ <b>BOT & SERVİS ÇALIŞMA DURUMU</b>\n"
        "──────────────────────\n"
        "🟢 <b>Durum:</b> Aktif ve Çalışıyor\n"
        f"👤 <b>Hesabınız:</b> <code>{riot_info}</code>\n"
        f"🔔 <b>Günlük Bildirim:</b> <code>{notify_info}</code>\n"
        f"👥 <b>Çoklu Kullanıcı:</b> <code>{'Aktif (Açık)' if config.ALLOW_ALL_USERS else 'Özel Mod'}</code>\n"
        "⏰ <b>Zamanlayıcı (Cron):</b> Her gün <code>03:01</code> (Europe/Istanbul)\n"
        "──────────────────────\n"
        "✨ <i>Bot 7/24 aralıksız olarak çalışmaya devam etmektedir.</i>"
    )
    markup = InlineKeyboardMarkup()
    markup.row(
        InlineKeyboardButton(text="🛒 Mağaza", callback_data="cb_store"),
        InlineKeyboardButton(text="💰 Cüzdan", callback_data="cb_wallet"),
        InlineKeyboardButton(text="🎒 Envanter", callback_data="cb_loadout")
    )
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")


@bot.callback_query_handler(func=lambda call: True)
def handle_callback_query(call: CallbackQuery):
    """Mesaj altındaki hızlı işlem butonlarına tıklandığında ilgili fonksiyonu çalıştırır."""
    chat_id = call.message.chat.id
    if not config.ALLOW_ALL_USERS and chat_id != config.ADMIN_CHAT_ID:
        bot.answer_callback_query(call.id, "⚠️ Bu butonu kullanma yetkiniz bulunmamaktadır.", show_alert=True)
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
    text = (
        "👋 <b>Valorant Asistanı</b>\n\n"
        "Aşağıdaki menü butonlarına dokunarak dilediğiniz işlemi kolayca gerçekleştirebilirsiniz."
    )
    bot.send_message(
        message.chat.id,
        text,
        reply_markup=get_main_menu_keyboard(),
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

    # Telegram komut menüsünü kaydet
    setup_bot_commands()

    # Zamanlayıcıyı başlat
    scheduler = start_scheduler()

    # Telegram bot polling döngüsü
    try:
        logger.info("Bot dinlemede... (Çoklu kullanıcı polling aktif)")
        bot.infinity_polling(timeout=25, long_polling_timeout=15)
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot durduruluyor...")
        scheduler.shutdown()
        sys.exit(0)
    except Exception as err:
        logger.critical(f"Beklenmeyen bot hatası: {err}", exc_info=True)
        scheduler.shutdown()
        sys.exit(1)
