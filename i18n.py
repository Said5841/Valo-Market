"""
i18n.py - Çoklu Dil (Multilingual) Çeviri ve Dil Yönetim Modülü.
Desteklenen Diller: Türkçe (tr), English (en), Español (es), Deutsch (de)
"""

from __future__ import annotations
from typing import Dict, Any, List
from telebot.types import BotCommand

SUPPORTED_LANGUAGES = {
    "tr": {
        "name": "Türkçe",
        "flag": "🇹🇷",
        "api_lang": "tr-TR"
    },
    "en": {
        "name": "English",
        "flag": "🇬🇧",
        "api_lang": "en-US"
    },
    "es": {
        "name": "Español",
        "flag": "🇪🇸",
        "api_lang": "es-ES"
    },
    "de": {
        "name": "Deutsch",
        "flag": "🇩🇪",
        "api_lang": "de-DE"
    }
}

DEFAULT_LANGUAGE = "tr"

STRINGS: Dict[str, Dict[str, Any]] = {
    "tr": {
        # Buttons
        "btn_store": "🛒 Günlük Mağaza",
        "btn_loadout": "🎒 Envanter & Profil",
        "btn_wallet": "💰 Cüzdan Bakiyesi",
        "btn_accessory": "🟣 Aksesuar Mağazası",
        "btn_nightmarket": "🌙 Gece Pazarı",
        "btn_skins": "📦 Skin Defteri",
        "btn_token": "🔑 Giriş / Token",
        "btn_lang": "🌐 Dil / Language",
        "btn_help": "ℹ️ Nasıl Kullanılır?",
        "btn_status": "⚙️ Bot Durumu",

        # Commands list for Telegram menu
        "commands": [
            ("magaza", "🛒 Günlük 4 mağaza teklifi, paket ve fiyatlar"),
            ("envanter", "🎒 Kuşanılan silahlar, seviye ve profil kartı"),
            ("cuzdan", "💰 VP, Radyanit (RP) ve KC bakiyeleri"),
            ("aksesuar", "🟣 Kingdom Credits Aksesuar Mağazası"),
            ("gecepazari", "🌙 Gece Pazarı indirimli teklifleri"),
            ("skindefteri", "📦 Hesaptaki tüm skinlerin tam koleksiyonu"),
            ("token", "🔑 Giriş linki al ve Riot token yenile"),
            ("dil", "🌐 Dili değiştir / Change language"),
            ("bildirim", "🔔 03:01 günlük mağaza bildirimini aç/kapat"),
            ("cikis", "🚪 Bağlı Riot hesabının oturumunu kapat"),
            ("yardim", "ℹ️ Botun kullanımı ve detaylı rehber"),
            ("durum", "⚙️ Bot ve sunucu çalışma durumu"),
        ],

        # Messages
        "private_mode_msg": (
            "🔒 <b>Bu bot şu anda özel (private) erişim modundadır.</b>\n\n"
            "Kullanabilmek için lütfen bot yöneticisi ile iletişime geçin."
        ),
        "no_account_title": "⚠️ <b>Henüz Bir Riot Hesabı Bağlamadınız!</b>\n──────────────────────\n",
        "no_account_text": (
            "Mağazanızı, cüzdanınızı ve envanterinizi görebilmek için önce Riot hesabınızla giriş yapmanız gerekir.\n\n"
            "👉 <b>Nasıl Bağlanır?</b>\n"
            "1️⃣ Aşağıdaki <b>'🌐 Riot Giriş Sayfasına Git'</b> butonuna dokunun.\n"
            "2️⃣ Açılan Riot sayfasında kullanıcı adı ve şifrenizle giriş yapın.\n"
            "3️⃣ Yönlendirildiğiniz sayfanın linkini kopyalayıp bu sohbete gönderin.\n\n"
            "🔒 <i>Şifreniz bota asla kaydedilmez. Her kullanıcının verileri tamamen izoledir.</i>"
        ),
        "btn_open_auth": "🌐 Riot Giriş Sayfasına Git ↗️",
        "auth_expired_title": "⚠️ <b>Riot Oturumunuzun Süresi Dolmuş!</b>\n──────────────────────\n",
        "auth_expired_text": (
            "Riot Games güvenlik sebebiyle oturum anahtarlarını belirli aralıklarla sonlandırır.\n\n"
            "👉 <b>Çözüm Çok Kolay:</b>\n"
            "1. Aşağıdaki <b>'🌐 Riot Giriş Sayfasına Git'</b> butonuna dokunun.\n"
            "2. Giriş yaptıktan sonra yönlendirildiğiniz sayfanın linkini bu sohbete yapıştırıp gönderin.\n\n"
            "Oturumunuz anında yenilenecektir!"
        ),
        "generic_error": (
            "❌ <b>{context} sırasında bir hata oluştu:</b>\n<code>{error}</code>\n\n"
            "💡 <i>Sorun devam ederse <b>🔑 Giriş / Token</b> butonu ile oturumunuzu tazelemeyi deneyebilirsiniz.</i>"
        ),
        "store_caption_header": "🛒 <b>GÜNLÜK VALORANT MAĞAZANIZ</b>",
        "server_shard": "🌍 <b>Sunucu (Shard):</b>",
        "remaining_time": "⏱ <b>Kalan Süre:</b>",
        "time_renewing": "Yenileniyor...",
        "time_format": "{hours} saat {minutes} dakika",
        "wallet_line": "💰 <b>Cüzdan:</b> 🪙 {vp} VP | 💠 {rp} RP | 🟣 {kc} KC",
        "featured_bundle": "📦 <b>Öne Çıkan Paket:</b> {name} (🪙 {price} VP)",
        "accessory_line": "🟣 <b>Aksesuar Mağazası:</b> {count} teklif mevcut",
        "night_market_active": "🌙 <b>Gece Pazarı Aktif!</b> (İndirimli tekliflerinizi görüntüleyebilirsiniz)",
        "have_fun": "✨ <i>İyi oyunlar!</i>",
        "quick_actions": "💡 <i>Hızlı işlemler için dokunabilirsiniz:</i>",
        "no_store_items": "⚠️ Günlük mağazada listelenecek eşya bulunamadı.",
        "fetching_store": "🔍 <i>Günlük mağaza verileri Riot sunucularından çekiliyor...</i>",

        # Profile / Loadout
        "profile_title": "🎴 <b>VALORANT OYUNCU PROFİLİ</b>",
        "profile_player": "👤 <b>Oyuncu:</b>",
        "profile_level": "🎖 <b>Hesap Seviyesi:</b>",
        "profile_title_tag": "🏷 <b>Unvan:</b>",
        "profile_not_set": "Belirtilmemiş",
        "profile_card": "🖼 <b>Kart:</b>",
        "profile_skins_count": "📦 <b>Toplam Sahip Olunan Skin:</b> <b>{count} Adet</b>",
        "profile_footer": "👇 <i>Kuşanılan tüm silah ve kaplamalar aşağıda listelenmiştir.</i>",
        "loadout_title": "🎒 <b>KUŞANILAN SİLAHLAR & ENCOUNTER (LOADOUT)</b>",
        "charm_prefix": " (Uğurluk: {charm})",
        "loadout_footer": "✨ <i>Tüm skin koleksiyonunuz için '📦 Skin Defteri' butonunu kullanabilirsiniz.</i>",
        "fetching_loadout": "🎒 <i>Oyuncu envanteri ve kuşanılan skinler Riot sunucularından çekiliyor...</i>",

        # Collection
        "fetching_skins": "📦 <i>Sahip olduğunuz tüm silah skinleri taranıyor...</i>",
        "no_skins": "⚠️ Hesabınızda kayıtlı silah skini bulunamadı.",
        "skins_header": "📦 <b>SAHİP OLUNAN TÜM SKİNLER</b> (Toplam: <b>{count} Adet</b>)",
        "skins_footer": "✨ <i>Kuşanılan skinleri görmek için aşağıdaki butona dokunabilirsiniz.</i>",
        "btn_view_loadout": "🎒 Kuşanılan Envanter",
        "btn_view_skins": "📦 Tüm Skin Koleksiyonu",

        # Wallet
        "wallet_title": "💰 <b>VALORANT CÜZDAN BİLGİNİZ</b>",
        "fetching_wallet": "💰 <i>Cüzdan bilgisi alınıyor...</i>",

        # Night Market
        "fetching_nightmarket": "🌙 <i>Gece Pazarı kontrol ediliyor...</i>",
        "nightmarket_inactive": (
            "🌙 <b>VALORANT GECE PAZARI</b>\n──────────────────────\n"
            "ℹ️ <b>Gece Pazarı şu anda aktif değil.</b>\n\n"
            "Riot Games belirli dönemlerde Gece Pazarı etkinliği başlatır. "
            "Etkinlik başladığında indirimli silah teklifleriniz burada görüntülenecektir."
        ),
        "nightmarket_title": "🌙 <b>VALORANT GECE PAZARINIZ</b>",

        # Accessory
        "fetching_accessory": "🟣 <i>Aksesuar Mağazası (Kingdom Credits) kontrol ediliyor...</i>",
        "accessory_inactive": (
            "🟣 <b>VALORANT AKSESUAR MAĞAZASI</b>\n──────────────────────\n"
            "ℹ️ Aksesuar Mağazasında şu anda listelenecek teklif bulunamadı."
        ),
        "accessory_title": "🟣 <b>VALORANT AKSESUAR MAĞAZANIZ</b>",

        # Notify
        "notify_title": "🔔 <b>Gece 03:01 Günlük Mağaza Bildirimi:</b> {status}\n──────────────────────\n",
        "notify_on": "🟢 <b>AÇIK</b>",
        "notify_off": "🔴 <b>KAPALI</b>",
        "notify_on_desc": "Her gece saat 03:01'de güncellenen mağazanız otomatik olarak bu sohbete gönderilecektir.",
        "notify_off_desc": "Otomatik gece bildirimi kapatıldı. İstediğiniz zaman butonlara basarak mağazanızı görebilirsiniz.",

        # Logout
        "logout_msg": (
            "🚪 <b>Riot Oturumu Kapatıldı!</b>\n──────────────────────\n"
            "Hesabınızın bağlantısı kaldırıldı ve kayıtlı oturum tokenlarınız sunucudan güvenle silindi.\n\n"
            "Dilediğiniz zaman <b>🔑 Giriş / Token</b> butonuna dokunarak yeni bir hesap bağlayabilirsiniz."
        ),

        # Token command
        "token_instructions": (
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
        ),
        "token_verifying": "⏳ <i>Giriş bağlantısı doğrulanıyor ve hesabınız bağlanıyor...</i>",
        "token_success": (
            "✅ <b>Giriş Başarılı! Riot Hesabınız Bağlandı.</b>\n"
            "──────────────────────\n"
            "👤 <b>Oyuncu:</b> <code>{player_name}</code>\n"
            "🌍 <b>Sunucu (Shard):</b> <code>{shard}</code>\n"
            "──────────────────────\n"
            "🎉 Artık aşağıdaki menü butonlarından dilediğinizi hemen kullanabilirsiniz!"
        ),

        # Language selection
        "lang_select_title": "🌐 <b>Lütfen bir dil seçin / Please select a language:</b>",
        "lang_changed": "✅ Dil başarıyla <b>Türkçe</b> olarak ayarlandı. Menü ve komutlar güncellendi!",

        # Status
        "status_title": "⚙️ <b>BOT & SERVİS ÇALIŞMA DURUMU</b>",
        "status_active": "🟢 <b>Durum:</b> Aktif ve Çalışıyor",
        "status_account": "👤 <b>Hesabınız:</b>",
        "status_notify": "🔔 <b>Günlük Bildirim:</b>",
        "status_multi": "👥 <b>Çoklu Kullanıcı:</b>",
        "status_scheduler": "⏰ <b>Zamanlayıcı (Cron):</b> Her gün <code>03:01</code> (Europe/Istanbul)",
        "status_footer": "✨ <i>Bot 7/24 aralıksız olarak çalışmaya devam etmektedir.</i>",

        # Start / Welcome
        "welcome_header": "👋 <b>Valorant Asistanı'na Hoş Geldiniz!</b>\n\n",
        "status_linked": "👤 <b>Bağlı Riot Hesabı:</b> <code>{name}</code> [{shard}]\n\n",
        "status_unlinked": "⚠️ <b>Durum:</b> Henüz bir Riot hesabı bağlı değil. (Başlamak için <b>🔑 Giriş / Token</b> butonuna dokunun)\n\n",
        "welcome_body": (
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
            "🔑 <b>Giriş / Token:</b> Riot oturumunuzu güvenle bağlama / yenileme\n"
            "🌐 <b>Dil / Language:</b> Türkçe, English, Español, Deutsch\n\n"
            "⏰ <b>Otomatik Bildirim:</b> Her gece Türkiye saatiyle <b>03:01</b>'de yeni mağazanız otomatik olarak gönderilir."
        ),
        "fallback_msg": (
            "👋 <b>Valorant Asistanı</b>\n\n"
            "Aşağıdaki menü butonlarına dokunarak dilediğiniz işlemi kolayca gerçekleştirebilirsiniz."
        ),
        "unauthorized_btn": "⚠️ Bu butonu kullanma yetkiniz bulunmamaktadır.",
        "categories": {
            "EEquippableCategory::Melee": "🗡️ BIÇAK / YAKIN DÖVÜŞ",
            "EEquippableCategory::Rifle": "🔫 TÜFEKLER",
            "EEquippableCategory::Sniper": "🎯 DÜRBÜNLÜ TÜFEKLER",
            "EEquippableCategory::Sidearm": "🔫 TABANCALAR",
            "EEquippableCategory::SMG": "⚡ HAFİF MAKİNELİ (SMG)",
            "EEquippableCategory::Shotgun": "💣 POMPALI TÜFEKLER",
            "EEquippableCategory::Heavy": "💥 AĞIR SİLAHLAR",
        }
    },

    "en": {
        # Buttons
        "btn_store": "🛒 Daily Store",
        "btn_loadout": "🎒 Inventory & Profile",
        "btn_wallet": "💰 Wallet Balance",
        "btn_accessory": "🟣 Accessory Store",
        "btn_nightmarket": "🌙 Night Market",
        "btn_skins": "📦 Collection Book",
        "btn_token": "🔑 Login / Token",
        "btn_lang": "🌐 Language / Dil",
        "btn_help": "ℹ️ How to Use?",
        "btn_status": "⚙️ Bot Status",

        # Commands list for Telegram menu
        "commands": [
            ("store", "🛒 4 daily offers, featured bundle, and prices"),
            ("inventory", "🎒 Equipped weapons, player card, and level"),
            ("wallet", "💰 VP, Radianite (RP), and KC balances"),
            ("accessory", "🟣 Kingdom Credits Accessory Store"),
            ("nightmarket", "🌙 Night Market discounted offers"),
            ("collection", "📦 Full collection of all owned skins"),
            ("token", "🔑 Get login URL and refresh Riot token"),
            ("language", "🌐 Change language / Dili değiştir"),
            ("notify", "🔔 Toggle 03:01 daily store notification"),
            ("logout", "🚪 Log out and remove stored Riot session"),
            ("help", "ℹ️ How to use the bot & full guide"),
            ("status", "⚙️ Bot and scheduler operating status"),
        ],

        # Messages
        "private_mode_msg": (
            "🔒 <b>This bot is currently in private mode.</b>\n\n"
            "Please contact the bot administrator to gain access."
        ),
        "no_account_title": "⚠️ <b>No Riot Account Linked!</b>\n──────────────────────\n",
        "no_account_text": (
            "You need to connect your Riot account before you can view your store, wallet, or loadout.\n\n"
            "👉 <b>How to Connect:</b>\n"
            "1️⃣ Tap the <b>'🌐 Go to Riot Login Page'</b> button below.\n"
            "2️⃣ Sign in with your Riot username and password on the official page.\n"
            "3️⃣ Copy the full redirect URL and send it as a message to this chat.\n\n"
            "🔒 <i>Your password is never stored or seen by the bot. All user data is fully isolated.</i>"
        ),
        "btn_open_auth": "🌐 Go to Riot Login Page ↗️",
        "auth_expired_title": "⚠️ <b>Riot Session Expired!</b>\n──────────────────────\n",
        "auth_expired_text": (
            "Riot Games periodically terminates authorization keys for security.\n\n"
            "👉 <b>Quick Solution:</b>\n"
            "1. Tap the <b>'🌐 Go to Riot Login Page'</b> button below.\n"
            "2. After signing in, copy and paste the redirect link into this chat.\n\n"
            "Your session will be refreshed immediately!"
        ),
        "generic_error": (
            "❌ <b>An error occurred during {context}:</b>\n<code>{error}</code>\n\n"
            "💡 <i>If the issue persists, try refreshing your session using <b>🔑 Login / Token</b>.</i>"
        ),
        "store_caption_header": "🛒 <b>YOUR DAILY VALORANT STORE</b>",
        "server_shard": "🌍 <b>Server (Shard):</b>",
        "remaining_time": "⏱ <b>Remaining Time:</b>",
        "time_renewing": "Renewing...",
        "time_format": "{hours} hours {minutes} minutes",
        "wallet_line": "💰 <b>Wallet:</b> 🪙 {vp} VP | 💠 {rp} RP | 🟣 {kc} KC",
        "featured_bundle": "📦 <b>Featured Bundle:</b> {name} (🪙 {price} VP)",
        "accessory_line": "🟣 <b>Accessory Store:</b> {count} offers available",
        "night_market_active": "🌙 <b>Night Market Active!</b> (Check your discounted offers)",
        "have_fun": "✨ <i>Good luck & have fun!</i>",
        "quick_actions": "💡 <i>Tap below for quick actions:</i>",
        "no_store_items": "⚠️ No items found in your daily store.",
        "fetching_store": "🔍 <i>Fetching daily store data from Riot servers...</i>",

        # Profile / Loadout
        "profile_title": "🎴 <b>VALORANT PLAYER PROFILE</b>",
        "profile_player": "👤 <b>Player:</b>",
        "profile_level": "🎖 <b>Account Level:</b>",
        "profile_title_tag": "🏷 <b>Title:</b>",
        "profile_not_set": "Not specified",
        "profile_card": "🖼 <b>Card:</b>",
        "profile_skins_count": "📦 <b>Total Owned Skins:</b> <b>{count} Items</b>",
        "profile_footer": "👇 <i>All currently equipped weapons and skins are listed below.</i>",
        "loadout_title": "🎒 <b>EQUIPPED WEAPONS & LOADOUT</b>",
        "charm_prefix": " (Buddy: {charm})",
        "loadout_footer": "✨ <i>Use '📦 Collection Book' to view all your owned weapon skins.</i>",
        "fetching_loadout": "🎒 <i>Fetching inventory and loadout from Riot servers...</i>",

        # Collection
        "fetching_skins": "📦 <i>Scanning all owned weapon skins...</i>",
        "no_skins": "⚠️ No owned weapon skins found for this account.",
        "skins_header": "📦 <b>ALL OWNED SKINS</b> (Total: <b>{count} Items</b>)",
        "skins_footer": "✨ <i>Tap below to view currently equipped weapons.</i>",
        "btn_view_loadout": "🎒 Equipped Loadout",
        "btn_view_skins": "📦 Full Skin Collection",

        # Wallet
        "wallet_title": "💰 <b>VALORANT WALLET BALANCE</b>",
        "fetching_wallet": "💰 <i>Checking wallet balance...</i>",

        # Night Market
        "fetching_nightmarket": "🌙 <i>Checking Night Market...</i>",
        "nightmarket_inactive": (
            "🌙 <b>VALORANT NIGHT MARKET</b>\n──────────────────────\n"
            "ℹ️ <b>Night Market is not currently active.</b>\n\n"
            "Riot Games opens the Night Market during specific promotional periods. "
            "Your discounted weapon skins will appear here when it begins."
        ),
        "nightmarket_title": "🌙 <b>YOUR VALORANT NIGHT MARKET</b>",

        # Accessory
        "fetching_accessory": "🟣 <i>Checking Accessory Store (Kingdom Credits)...</i>",
        "accessory_inactive": (
            "🟣 <b>VALORANT ACCESSORY STORE</b>\n──────────────────────\n"
            "ℹ️ No accessory store offers available at this time."
        ),
        "accessory_title": "🟣 <b>YOUR VALORANT ACCESSORY STORE</b>",

        # Notify
        "notify_title": "🔔 <b>03:01 Daily Store Notification:</b> {status}\n──────────────────────\n",
        "notify_on": "🟢 <b>ON</b>",
        "notify_off": "🔴 <b>OFF</b>",
        "notify_on_desc": "Your new daily store will be sent automatically every night at 03:01.",
        "notify_off_desc": "Automatic notifications disabled. You can view your store anytime using the buttons.",

        # Logout
        "logout_msg": (
            "🚪 <b>Riot Session Logged Out!</b>\n──────────────────────\n"
            "Your account has been unlinked and stored tokens safely deleted.\n\n"
            "Tap <b>🔑 Login / Token</b> whenever you wish to connect again."
        ),

        # Token command
        "token_instructions": (
            "🔑 <b>RIOT ACCOUNT LOGIN & TOKEN REFRESH</b>\n"
            "──────────────────────\n"
            "An official Riot Games session is required to fetch your store. "
            "You never enter your password into this bot!\n\n"
            "<b>Step-by-Step Instructions:</b>\n"
            "1️⃣ Tap <b>'🌐 Go to Riot Login Page'</b> below.\n"
            "2️⃣ Sign in with your username and password on the official Riot page (enter 2FA code if prompted).\n"
            "3️⃣ After logging in, you will be redirected to <code>playvalorant.com</code>.\n"
            "4️⃣ Copy the entire URL from your browser's address bar (<code>...#access_token=...</code>).\n"
            "5️⃣ <b>Paste and send that full link directly into this chat</b>.\n\n"
            "🔒 <b>Security & Privacy:</b>\n"
            "• Your credentials remain on Riot's official servers.\n"
            "• Your session is strictly mapped to your Telegram Chat ID.\n"
            "• The message containing your token link is <b>automatically deleted</b> immediately after saving."
        ),
        "token_verifying": "⏳ <i>Verifying redirect URL and linking account...</i>",
        "token_success": (
            "✅ <b>Login Successful! Riot Account Linked.</b>\n"
            "──────────────────────\n"
            "👤 <b>Player:</b> <code>{player_name}</code>\n"
            "🌍 <b>Server (Shard):</b> <code>{shard}</code>\n"
            "──────────────────────\n"
            "🎉 You can now use any of the menu buttons below!"
        ),

        # Language selection
        "lang_select_title": "🌐 <b>Please select your language / Lütfen bir dil seçin:</b>",
        "lang_changed": "✅ Language successfully set to <b>English</b>. Menu and commands updated!",

        # Status
        "status_title": "⚙️ <b>BOT & SERVICE OPERATIONAL STATUS</b>",
        "status_active": "🟢 <b>Status:</b> Active and Running",
        "status_account": "👤 <b>Your Account:</b>",
        "status_notify": "🔔 <b>Daily Notification:</b>",
        "status_multi": "👥 <b>Multi-User Mode:</b>",
        "status_scheduler": "⏰ <b>Scheduler (Cron):</b> Daily at <code>03:01</code> (Europe/Istanbul)",
        "status_footer": "✨ <i>Bot runs 24/7 continuously in the background.</i>",

        # Start / Welcome
        "welcome_header": "👋 <b>Welcome to Valorant Assistant!</b>\n\n",
        "status_linked": "👤 <b>Linked Riot Account:</b> <code>{name}</code> [{shard}]\n\n",
        "status_unlinked": "⚠️ <b>Status:</b> No Riot account linked yet. (Tap <b>🔑 Login / Token</b> to get started)\n\n",
        "welcome_body": (
            "Track your Valorant daily store, wallet, inventory, and Night Market "
            "directly via Telegram without launching the game.\n\n"
            "👥 <b>Multi-User Support:</b>\n"
            "Every user connects their own Riot account independently. Your data and tokens "
            "are completely isolated and never mixed with others.\n\n"
            "📱 <b>Quick Menu Buttons:</b>\n"
            "🛒 <b>Daily Store:</b> 4 personalized weapon skins with VP costs\n"
            "🎒 <b>Inventory & Profile:</b> Equipped weapons, player card, and level\n"
            "💰 <b>Wallet Balance:</b> VP, Radianite (RP), and Kingdom Credits (KC)\n"
            "🟣 <b>Accessory Store:</b> Weekly KC cosmetic rotation\n"
            "🌙 <b>Night Market:</b> Personal discounts when the event is live\n"
            "📦 <b>Collection Book:</b> Complete list of all weapon skins on your account\n"
            "🔑 <b>Login / Token:</b> Securely link or refresh your Riot session\n"
            "🌐 <b>Language / Dil:</b> Turkish, English, Spanish, German\n\n"
            "⏰ <b>Daily Notification:</b> Automated store updates delivered every night at <b>03:01</b>."
        ),
        "fallback_msg": (
            "👋 <b>Valorant Assistant</b>\n\n"
            "Tap any button below to perform an action."
        ),
        "unauthorized_btn": "⚠️ You do not have permission to use this button.",
        "categories": {
            "EEquippableCategory::Melee": "🗡️ MELEE / KNIFE",
            "EEquippableCategory::Rifle": "🔫 RIFLES",
            "EEquippableCategory::Sniper": "🎯 SNIPER RIFLES",
            "EEquippableCategory::Sidearm": "🔫 SIDEARMS",
            "EEquippableCategory::SMG": "⚡ SMGS",
            "EEquippableCategory::Shotgun": "💣 SHOTGUNS",
            "EEquippableCategory::Heavy": "💥 HEAVY WEAPONS",
        }
    },

    "es": {
        # Buttons
        "btn_store": "🛒 Tienda Diaria",
        "btn_loadout": "🎒 Inventario & Perfil",
        "btn_wallet": "💰 Billetera",
        "btn_accessory": "🟣 Tienda de Accesorios",
        "btn_nightmarket": "🌙 Mercado Nocturno",
        "btn_skins": "📦 Colección de Skins",
        "btn_token": "🔑 Iniciar Sesión / Token",
        "btn_lang": "🌐 Idioma / Language",
        "btn_help": "ℹ️ ¿Cómo usar?",
        "btn_status": "⚙️ Estado del Bot",

        # Commands list for Telegram menu
        "commands": [
            ("tienda", "🛒 4 ofertas diarias, paquete destacado y precios"),
            ("inventario", "🎒 Armas equipadas, tarjeta y nivel de cuenta"),
            ("billetera", "💰 Balances de VP, Radianita (RP) y KC"),
            ("accesorios", "🟣 Tienda de Accesorios (Kingdom Credits)"),
            ("mercadonocturno", "🌙 Ofertas con descuento del Mercado Nocturno"),
            ("coleccion", "📦 Colección completa de skins en propiedad"),
            ("token", "🔑 Obtener enlace de login y actualizar token"),
            ("idioma", "🌐 Cambiar idioma / Change language"),
            ("notificaciones", "🔔 Activar/desactivar aviso diario a las 03:01"),
            ("salir", "🚪 Cerrar sesión y eliminar cuenta Riot vinculada"),
            ("ayuda", "ℹ️ Guía completa y modo de uso"),
            ("estado", "⚙️ Estado del bot y del programador"),
        ],

        # Messages
        "private_mode_msg": (
            "🔒 <b>Este bot se encuentra en modo privado.</b>\n\n"
            "Por favor, contacta con el administrador para solicitar acceso."
        ),
        "no_account_title": "⚠️ <b>¡No has vinculado ninguna cuenta de Riot!</b>\n──────────────────────\n",
        "no_account_text": (
            "Debes iniciar sesión con tu cuenta de Riot antes de consultar la tienda, saldo o inventario.\n\n"
            "👉 <b>¿Cómo vincularla?</b>\n"
            "1️⃣ Toca el botón <b>'🌐 Ir a la página de login de Riot'</b> abajo.\n"
            "2️⃣ Inicia sesión con tu usuario y contraseña en la web oficial.\n"
            "3️⃣ Copia la URL de redirección completa y pégala en este chat.\n\n"
            "🔒 <i>Tu contraseña nunca se guarda en el bot. Los datos están totalmente aislados.</i>"
        ),
        "btn_open_auth": "🌐 Ir a la página de login de Riot ↗️",
        "auth_expired_title": "⚠️ <b>¡Tu sesión de Riot ha caducado!</b>\n──────────────────────\n",
        "auth_expired_text": (
            "Riot Games cancela periódicamente las claves de sesión por motivos de seguridad.\n\n"
            "👉 <b>Solución rápida:</b>\n"
            "1. Toca el botón <b>'🌐 Ir a la página de login de Riot'</b>.\n"
            "2. Inicia sesión y pega de nuevo el enlace de redirección aquí.\n\n"
            "¡Tu sesión se renovará al instante!"
        ),
        "generic_error": (
            "❌ <b>Ocurrió un error en {context}:</b>\n<code>{error}</code>\n\n"
            "💡 <i>Si el problema continúa, renueva tu sesión con <b>🔑 Iniciar Sesión / Token</b>.</i>"
        ),
        "store_caption_header": "🛒 <b>TU TIENDA DIARIA DE VALORANT</b>",
        "server_shard": "🌍 <b>Servidor (Shard):</b>",
        "remaining_time": "⏱ <b>Tiempo restante:</b>",
        "time_renewing": "Renovando...",
        "time_format": "{hours} horas {minutes} minutos",
        "wallet_line": "💰 <b>Billetera:</b> 🪙 {vp} VP | 💠 {rp} RP | 🟣 {kc} KC",
        "featured_bundle": "📦 <b>Paquete Destacado:</b> {name} (🪙 {price} VP)",
        "accessory_line": "🟣 <b>Tienda de Accesorios:</b> {count} ofertas disponibles",
        "night_market_active": "🌙 <b>¡Mercado Nocturno Activo!</b> (Revisa tus descuentos)",
        "have_fun": "✨ <i>¡Buena suerte en tus partidas!</i>",
        "quick_actions": "💡 <i>Accesos rápidos:</i>",
        "no_store_items": "⚠️ No se encontraron artículos en tu tienda diaria.",
        "fetching_store": "🔍 <i>Obteniendo datos de la tienda desde los servidores de Riot...</i>",

        # Profile / Loadout
        "profile_title": "🎴 <b>PERFIL DE JUGADOR DE VALORANT</b>",
        "profile_player": "👤 <b>Jugador:</b>",
        "profile_level": "🎖 <b>Nivel de cuenta:</b>",
        "profile_title_tag": "🏷 <b>Título:</b>",
        "profile_not_set": "No especificado",
        "profile_card": "🖼 <b>Tarjeta:</b>",
        "profile_skins_count": "📦 <b>Skins en propiedad:</b> <b>{count} Unidades</b>",
        "profile_footer": "👇 <i>Armas y personalizaciones actualmente equipadas:</i>",
        "loadout_title": "🎒 <b>ARMAS EQUIPADAS & LOADOUT</b>",
        "charm_prefix": " (Amuleto: {charm})",
        "loadout_footer": "✨ <i>Pulsa '📦 Colección de Skins' para ver todas tus armas.</i>",
        "fetching_loadout": "🎒 <i>Consultando inventario en los servidores de Riot...</i>",

        # Collection
        "fetching_skins": "📦 <i>Escaneando todas las skins en propiedad...</i>",
        "no_skins": "⚠️ No se encontraron skins registradas en esta cuenta.",
        "skins_header": "📦 <b>TODAS LAS SKINS EN PROPIEDAD</b> (Total: <b>{count} Unidades</b>)",
        "skins_footer": "✨ <i>Toca el botón para ver las armas equipadas.</i>",
        "btn_view_loadout": "🎒 Armas Equipadas",
        "btn_view_skins": "📦 Colección Completa",

        # Wallet
        "wallet_title": "💰 <b>SALDO DE BILLETERA VALORANT</b>",
        "fetching_wallet": "💰 <i>Consultando saldo de la cuenta...</i>",

        # Night Market
        "fetching_nightmarket": "🌙 <i>Comprobando Mercado Nocturno...</i>",
        "nightmarket_inactive": (
            "🌙 <b>MERCADO NOCTURNO DE VALORANT</b>\n──────────────────────\n"
            "ℹ️ <b>El Mercado Nocturno no está activo actualmente.</b>\n\n"
            "Riot Games habilita este evento en periodos especiales. "
            "Tus armas con descuento aparecerán aquí en cuanto comience."
        ),
        "nightmarket_title": "🌙 <b>TU MERCADO NOCTURNO DE VALORANT</b>",

        # Accessory
        "fetching_accessory": "🟣 <i>Consultando Tienda de Accesorios...</i>",
        "accessory_inactive": (
            "🟣 <b>TIENDA DE ACCESORIOS DE VALORANT</b>\n──────────────────────\n"
            "ℹ️ No hay artículos de accesorios disponibles en este momento."
        ),
        "accessory_title": "🟣 <b>TU TIENDA DE ACCESORIOS</b>",

        # Notify
        "notify_title": "🔔 <b>Notificación diaria (03:01):</b> {status}\n──────────────────────\n",
        "notify_on": "🟢 <b>ACTIVADA</b>",
        "notify_off": "🔴 <b>DESACTIVADA</b>",
        "notify_on_desc": "Tu nueva tienda diaria se enviará automáticamente cada noche a las 03:01.",
        "notify_off_desc": "Avisos automáticos desactivados. Puedes consultar la tienda cuando quieras con los botones.",

        # Logout
        "logout_msg": (
            "🚪 <b>¡Sesión de Riot cerrada!</b>\n──────────────────────\n"
            "Se ha desvinculado tu cuenta y eliminado los tokens guardados de forma segura.\n\n"
            "Toca <b>🔑 Iniciar Sesión / Token</b> cuando quieras conectarte de nuevo."
        ),

        # Token command
        "token_instructions": (
            "🔑 <b>INICIO DE SESIÓN DE RIOT & RENOVACIÓN DE TOKEN</b>\n"
            "──────────────────────\n"
            "Se requiere una sesión oficial de Riot Games para ver tu tienda. "
            "¡Nunca escribes tu contraseña en este bot!\n\n"
            "<b>Pasos a seguir:</b>\n"
            "1️⃣ Toca el botón <b>'🌐 Ir a la página de login de Riot'</b> abajo.\n"
            "2️⃣ Inicia sesión en la página oficial (introduce el código 2FA si procede).\n"
            "3️⃣ Tras iniciar sesión, la página redirigirá a <code>playvalorant.com</code>.\n"
            "4️⃣ Copia toda la URL de la barra de direcciones (<code>...#access_token=...</code>).\n"
            "5️⃣ <b>Pega y envía ese enlace completo como mensaje en este chat</b>.\n\n"
            "🔒 <b>Seguridad y Privacidad:</b>\n"
            "• Tus credenciales nunca salen de los servidores oficiales de Riot.\n"
            "• Tu sesión se asocia únicamente a tu Telegram Chat ID.\n"
            "• El mensaje que contiene el enlace con el token se <b>elimina automáticamente</b> tras guardarse."
        ),
        "token_verifying": "⏳ <i>Verificando enlace y vinculando cuenta...</i>",
        "token_success": (
            "✅ <b>¡Inicio de sesión exitoso! Cuenta de Riot vinculada.</b>\n"
            "──────────────────────\n"
            "👤 <b>Jugador:</b> <code>{player_name}</code>\n"
            "🌍 <b>Servidor (Shard):</b> <code>{shard}</code>\n"
            "──────────────────────\n"
            "🎉 ¡Ya puedes usar cualquiera de los botones del menú!"
        ),

        # Language selection
        "lang_select_title": "🌐 <b>Selecciona tu idioma / Please select a language:</b>",
        "lang_changed": "✅ El idioma se ha configurado en <b>Español</b>. ¡Menú y comandos actualizados!",

        # Status
        "status_title": "⚙️ <b>ESTADO DE OPERACIÓN DEL BOT</b>",
        "status_active": "🟢 <b>Estado:</b> Activo y en ejecución",
        "status_account": "👤 <b>Tu Cuenta:</b>",
        "status_notify": "🔔 <b>Aviso diario:</b>",
        "status_multi": "👥 <b>Modo Multiusuario:</b>",
        "status_scheduler": "⏰ <b>Programador:</b> Todos los días a las <code>03:01</code> (Europe/Istanbul)",
        "status_footer": "✨ <i>El bot funciona 24/7 en segundo plano.</i>",

        # Start / Welcome
        "welcome_header": "👋 <b>¡Bienvenido al Asistente de Valorant!</b>\n\n",
        "status_linked": "👤 <b>Cuenta Riot vinculada:</b> <code>{name}</code> [{shard}]\n\n",
        "status_unlinked": "⚠️ <b>Estado:</b> No hay cuenta vinculada todavía. (Toca <b>🔑 Iniciar Sesión / Token</b>)\n\n",
        "welcome_body": (
            "Consulta tu tienda diaria de Valorant, billetera, inventario y Mercado Nocturno "
            "directamente desde Telegram sin abrir el juego.\n\n"
            "👥 <b>Soporte Multiusuario:</b>\n"
            "Cada usuario conecta su propia cuenta de forma independiente. Tus datos y tokens "
            "están totalmente protegidos e independientes de otros usuarios.\n\n"
            "📱 <b>Botones del Menú Rápido:</b>\n"
            "🛒 <b>Tienda Diaria:</b> 4 skins diarias con sus precios en VP\n"
            "🎒 <b>Inventario & Perfil:</b> Armas equipadas, tarjeta y nivel\n"
            "💰 <b>Billetera:</b> Saldos de VP, Radianita (RP) y Kingdom Credits (KC)\n"
            "🟣 <b>Tienda de Accesorios:</b> Rotación semanal de cosméticos por KC\n"
            "🌙 <b>Mercado Nocturno:</b> Descuentos personales en eventos activos\n"
            "📦 <b>Colección de Skins:</b> Listado completo de armas en tu cuenta\n"
            "🔑 <b>Iniciar Sesión / Token:</b> Vincular o renovar sesión de Riot\n"
            "🌐 <b>Idioma / Language:</b> Español, English, Türkçe, Deutsch\n\n"
            "⏰ <b>Aviso Automático:</b> Nuevas ofertas enviadas cada noche a las <b>03:01</b>."
        ),
        "fallback_msg": (
            "👋 <b>Asistente de Valorant</b>\n\n"
            "Toca cualquier botón abajo para realizar una acción."
        ),
        "unauthorized_btn": "⚠️ No tienes permiso para usar este botón.",
        "categories": {
            "EEquippableCategory::Melee": "🗡️ CUCHILLO / CUERPO A CUERPO",
            "EEquippableCategory::Rifle": "🔫 FUSILES",
            "EEquippableCategory::Sniper": "🎯 FUSILES DE FRANCOTIRADOR",
            "EEquippableCategory::Sidearm": "🔫 PISTOLAS",
            "EEquippableCategory::SMG": "⚡ SUBFUSILES",
            "EEquippableCategory::Shotgun": "💣 ESCOPETAS",
            "EEquippableCategory::Heavy": "💥 AMETRALLADORAS PESADAS",
        }
    },

    "de": {
        # Buttons
        "btn_store": "🛒 Täglicher Shop",
        "btn_loadout": "🎒 Ausrüstung & Profil",
        "btn_wallet": "💰 Guthaben",
        "btn_accessory": "🟣 Zubehör-Shop",
        "btn_nightmarket": "🌙 Nachtmarkt",
        "btn_skins": "📦 Skin-Sammlung",
        "btn_token": "🔑 Login / Token",
        "btn_lang": "🌐 Sprache / Language",
        "btn_help": "ℹ️ Anleitung",
        "btn_status": "⚙️ Bot-Status",

        # Commands list for Telegram menu
        "commands": [
            ("shop", "🛒 4 tägliche Angebote, Bundle und VP-Preise"),
            ("ausruestung", "🎒 Ausgerüstete Waffen, Spielerkarte und Level"),
            ("guthaben", "💰 VP-, Radianit- (RP) und KC-Guthaben"),
            ("zubehoer", "🟣 Kingdom Credits Zubehör-Shop"),
            ("nachtmarkt", "🌙 Rabattierte Angebote aus dem Nachtmarkt"),
            ("sammlung", "📦 Gesamte Sammlung aller eigenen Skins"),
            ("token", "🔑 Login-Link erhalten & Riot-Token erneuern"),
            ("sprache", "🌐 Sprache ändern / Change language"),
            ("benachrichtigung", "🔔 03:01 tägliche Shop-Benachrichtigung umschalten"),
            ("abmelden", "🚪 Verknüpftes Riot-Konto sicher abmelden"),
            ("hilfe", "ℹ️ Bedienungsanleitung und Hilfe"),
            ("status", "⚙️ Betriebsstatus von Bot & Scheduler"),
        ],

        # Messages
        "private_mode_msg": (
            "🔒 <b>Dieser Bot befindet sich derzeit im Privatmodus.</b>\n\n"
            "Bitte wende dich an den Administrator, um Zugriff zu erhalten."
        ),
        "no_account_title": "⚠️ <b>Noch kein Riot-Konto verknüpft!</b>\n──────────────────────\n",
        "no_account_text": (
            "Du musst dein Riot-Konto verbinden, um Shop, Guthaben oder Ausrüstung einsehen zu können.\n\n"
            "👉 <b>So verbindest du dein Konto:</b>\n"
            "1️⃣ Tippe unten auf <b>'🌐 Zur Riot-Loginseite'</b>.\n"
            "2️⃣ Melde dich auf der offiziellen Riot-Seite mit deinen Daten an.\n"
            "3️⃣ Kopiere die vollständige Weiterleitungs-URL und sende sie in diesen Chat.\n\n"
            "🔒 <i>Dein Passwort wird niemals im Bot gespeichert. Alle Daten sind vollständig isoliert.</i>"
        ),
        "btn_open_auth": "🌐 Zur Riot-Loginseite ↗️",
        "auth_expired_title": "⚠️ <b>Riot-Sitzung abgelaufen!</b>\n──────────────────────\n",
        "auth_expired_text": (
            "Riot Games beendet Autorisierungsschlüssel regelmäßig aus Sicherheitsgründen.\n\n"
            "👉 <b>Schnelle Lösung:</b>\n"
            "1. Tippe unten auf <b>'🌐 Zur Riot-Loginseite'</b>.\n"
            "2. Melde dich an und sende den Weiterleitungslink in diesen Chat.\n\n"
            "Deine Sitzung wird sofort aktualisiert!"
        ),
        "generic_error": (
            "❌ <b>Fehler aufgetreten bei {context}:</b>\n<code>{error}</code>\n\n"
            "💡 <i>Falls das Problem weiterhin besteht, erneuere deine Sitzung über <b>🔑 Login / Token</b>.</i>"
        ),
        "store_caption_header": "🛒 <b>DEIN TÄGLICHER VALORANT-SHOP</b>",
        "server_shard": "🌍 <b>Server (Shard):</b>",
        "remaining_time": "⏱ <b>Verbleibende Zeit:</b>",
        "time_renewing": "Wird aktualisiert...",
        "time_format": "{hours} Stunden {minutes} Minuten",
        "wallet_line": "💰 <b>Guthaben:</b> 🪙 {vp} VP | 💠 {rp} RP | 🟣 {kc} KC",
        "featured_bundle": "📦 <b>Vorgestelltes Paket:</b> {name} (🪙 {price} VP)",
        "accessory_line": "🟣 <b>Zubehör-Shop:</b> {count} Angebote verfügbar",
        "night_market_active": "🌙 <b>Nachtmarkt ist aktiv!</b> (Rabatte verfügbar)",
        "have_fun": "✨ <i>Viel Spaß im Spiel!</i>",
        "quick_actions": "💡 <i>Schnellaktionen:</i>",
        "no_store_items": "⚠️ Keine Artikel im täglichen Shop gefunden.",
        "fetching_store": "🔍 <i>Shop-Daten werden von den Riot-Servern abgerufen...</i>",

        # Profile / Loadout
        "profile_title": "🎴 <b>VALORANT SPIELERPROFIL</b>",
        "profile_player": "👤 <b>Spieler:</b>",
        "profile_level": "🎖 <b>Konto-Level:</b>",
        "profile_title_tag": "🏷 <b>Titel:</b>",
        "profile_not_set": "Nicht angegeben",
        "profile_card": "🖼 <b>Karte:</b>",
        "profile_skins_count": "📦 <b>Eigene Skins insgesamt:</b> <b>{count} Stück</b>",
        "profile_footer": "👇 <i>Aktuell ausgerüstete Waffen und Skins:</i>",
        "loadout_title": "🎒 <b>AUSGERÜSTETE WAFFEN & LOADOUT</b>",
        "charm_prefix": " (Talisman: {charm})",
        "loadout_footer": "✨ <i>Nutze '📦 Skin-Sammlung', um alle deine Skins zu sehen.</i>",
        "fetching_loadout": "🎒 <i>Ausrüstungsdaten werden von den Riot-Servern geladen...</i>",

        # Collection
        "fetching_skins": "📦 <i>Alle eigenen Skins werden gescannt...</i>",
        "no_skins": "⚠️ Keine Waffen-Skins für dieses Konto gefunden.",
        "skins_header": "📦 <b>ALLE EIGENEN SKINS</b> (Gesamt: <b>{count} Stück</b>)",
        "skins_footer": "✨ <i>Tippe auf den Button, um ausgerüstete Waffen anzuzeigen.</i>",
        "btn_view_loadout": "🎒 Ausrüstung anzeigen",
        "btn_view_skins": "📦 Gesamte Sammlung",

        # Wallet
        "wallet_title": "💰 <b>VALORANT GUTHABEN-ÜBERSICHT</b>",
        "fetching_wallet": "💰 <i>Guthaben wird abgefragt...</i>",

        # Night Market
        "fetching_nightmarket": "🌙 <i>Nachtmarkt wird geprüft...</i>",
        "nightmarket_inactive": (
            "🌙 <b>VALORANT NACHTMARKT</b>\n──────────────────────\n"
            "ℹ️ <b>Der Nachtmarkt ist derzeit nicht aktiv.</b>\n\n"
            "Riot Games aktiviert den Nachtmarkt nur zu speziellen Events. "
            "Deine reduzierten Skins werden hier angezeigt, sobald das Event startet."
        ),
        "nightmarket_title": "🌙 <b>DEIN VALORANT NACHTMARKT</b>",

        # Accessory
        "fetching_accessory": "🟣 <i>Zubehör-Shop wird geprüft...</i>",
        "accessory_inactive": (
            "🟣 <b>VALORANT ZUBEHÖR-SHOP</b>\n──────────────────────\n"
            "ℹ️ Derzeit sind keine Zubehör-Angebote verfügbar."
        ),
        "accessory_title": "🟣 <b>DEIN VALORANT ZUBEHÖR-SHOP</b>",

        # Notify
        "notify_title": "🔔 <b>03:01 Shop-Benachrichtigung:</b> {status}\n──────────────────────\n",
        "notify_on": "🟢 <b>AKTIV</b>",
        "notify_off": "🔴 <b>INAKTIV</b>",
        "notify_on_desc": "Dein neuer Shop wird jeden Morgen automatisch um 03:01 gesendet.",
        "notify_off_desc": "Automatische Benachrichtigung deaktiviert. Du kannst den Shop jederzeit manuell abrufen.",

        # Logout
        "logout_msg": (
            "🚪 <b>Riot-Sitzung abgemeldet!</b>\n──────────────────────\n"
            "Dein Konto wurde getrennt und gespeicherte Tokens sicher gelöscht.\n\n"
            "Tippe auf <b>🔑 Login / Token</b>, um dich jederzeit wieder zu verbinden."
        ),

        # Token command
        "token_instructions": (
            "🔑 <b>RIOT-LOGIN & TOKEN-AKTUALISIERUNG</b>\n"
            "──────────────────────\n"
            "Für den Shop-Abruf wird eine offizielle Riot Games-Sitzung benötigt. "
            "Dein Passwort gibst du niemals in diesen Bot ein!\n\n"
            "<b>Schritt-für-Schritt-Anleitung:</b>\n"
            "1️⃣ Tippe unten auf <b>'🌐 Zur Riot-Loginseite'</b>.\n"
            "2️⃣ Melde dich auf der offiziellen Seite an (2FA-Code eingeben falls aktiv).\n"
            "3️⃣ Nach der Anmeldung wirst du zu <code>playvalorant.com</code> weitergeleitet.\n"
            "4️⃣ Kopiere den gesamten Link aus der Adresszeile (<code>...#access_token=...</code>).\n"
            "5️⃣ <b>Sende diesen Link direkt als Nachricht in diesen Chat</b>.\n\n"
            "🔒 <b>Sicherheit & Datenschutz:</b>\n"
            "• Deine Zugangsdaten verbleiben sicher bei Riot Games.\n"
            "• Deine Sitzung ist strikt an deine Telegram Chat-ID gekoppelt.\n"
            "• Die Nachricht mit dem Token-Link wird nach dem Speichern <b>sofort gelöscht</b>."
        ),
        "token_verifying": "⏳ <i>Weiterleitungs-URL wird geprüft und Konto verknüpft...</i>",
        "token_success": (
            "✅ <b>Anmeldung erfolgreich! Riot-Konto verknüpft.</b>\n"
            "──────────────────────\n"
            "👤 <b>Spieler:</b> <code>{player_name}</code>\n"
            "🌍 <b>Server (Shard):</b> <code>{shard}</code>\n"
            "──────────────────────\n"
            "🎉 Du kannst ab jetzt alle Menü-Buttons nutzen!"
        ),

        # Language selection
        "lang_select_title": "🌐 <b>Bitte wähle deine Sprache / Please select a language:</b>",
        "lang_changed": "✅ Sprache erfolgreich auf <b>Deutsch</b> geändert. Menü und Befehle wurden aktualisiert!",

        # Status
        "status_title": "⚙️ <b>BOT & DIENST STATUS</b>",
        "status_active": "🟢 <b>Status:</b> Aktiv und läuft",
        "status_account": "👤 <b>Dein Konto:</b>",
        "status_notify": "🔔 <b>Tägliche Benachrichtigung:</b>",
        "status_multi": "👥 <b>Mehrbenutzer-Modus:</b>",
        "status_scheduler": "⏰ <b>Zeitplaner:</b> Täglich um <code>03:01</code> (Europe/Istanbul)",
        "status_footer": "✨ <i>Der Bot läuft rund um die Uhr im Hintergrund.</i>",

        # Start / Welcome
        "welcome_header": "👋 <b>Willkommen beim Valorant-Assistenten!</b>\n\n",
        "status_linked": "👤 <b>Verknüpftes Riot-Konto:</b> <code>{name}</code> [{shard}]\n\n",
        "status_unlinked": "⚠️ <b>Status:</b> Noch kein Konto verknüpft. (Tippe auf <b>🔑 Login / Token</b>)\n\n",
        "welcome_body": (
            "Verfolge deinen täglichen Shop, dein Guthaben, Inventar und den Nachtmarkt "
            "bequem über Telegram, ohne das Spiel zu starten.\n\n"
            "👥 <b>Mehrbenutzer-Unterstützung:</b>\n"
            "Jeder Nutzer verbindet sein eigenes Konto völlig unabhängig. Alle Daten und Tokens "
            "sind strikt voneinander getrennt.\n\n"
            "📱 <b>Schnellzugriff über Menü-Buttons:</b>\n"
            "🛒 <b>Täglicher Shop:</b> 4 persönliche Waffen-Skins mit VP-Preisen\n"
            "🎒 <b>Ausrüstung & Profil:</b> Ausgerüstete Waffen, Karte und Level\n"
            "💰 <b>Guthaben:</b> VP, Radianit (RP) und Kingdom Credits (KC)\n"
            "🟣 <b>Zubehör-Shop:</b> Wöchentliche Accessoires gegen KC\n"
            "🌙 <b>Nachtmarkt:</b> Exklusive Rabatte bei aktivem Event\n"
            "📦 <b>Skin-Sammlung:</b> Vollständige Sammlung aller Skins im Konto\n"
            "🔑 <b>Login / Token:</b> Riot-Sitzung sicher verbinden / erneuern\n"
            "🌐 <b>Sprache / Language:</b> Deutsch, English, Español, Türkçe\n\n"
            "⏰ <b>Tägliche Benachrichtigung:</b> Neue Angebote werden jede Nacht um <b>03:01</b> gesendet."
        ),
        "fallback_msg": (
            "👋 <b>Valorant-Assistent</b>\n\n"
            "Tippe unten auf einen Button, um eine Aktion auszuführen."
        ),
        "unauthorized_btn": "⚠️ Du hast keine Berechtigung, diesen Button zu nutzen.",
        "categories": {
            "EEquippableCategory::Melee": "🗡️ NAHKAMPF / MESSER",
            "EEquippableCategory::Rifle": "🔫 STURMGEWEHRE",
            "EEquippableCategory::Sniper": "🎯 SCHARFSCHÜTZENGEWEHRE",
            "EEquippableCategory::Sidearm": "🔫 PISTOLEN",
            "EEquippableCategory::SMG": "⚡ MASCHINENPISTOLEN (MP)",
            "EEquippableCategory::Shotgun": "💣 SCHROTFLINTEN",
            "EEquippableCategory::Heavy": "💥 SCHWERE WAFFEN",
        }
    }
}


def get_text(lang: str, key: str, **kwargs) -> str:
    """Belirtilen dil ve anahtara göre metni döndürür."""
    if lang not in STRINGS:
        lang = DEFAULT_LANGUAGE
    template = STRINGS[lang].get(key, STRINGS[DEFAULT_LANGUAGE].get(key, ""))
    if kwargs and isinstance(template, str):
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template


def get_api_language(lang: str) -> str:
    """Valorant API için dil kodunu döndürür (tr-TR, en-US, es-ES, de-DE)."""
    return SUPPORTED_LANGUAGES.get(lang, SUPPORTED_LANGUAGES[DEFAULT_LANGUAGE])["api_lang"]


def get_bot_commands(lang: str) -> List[BotCommand]:
    """Telegram '/' menüsü için yerelleştirilmiş komut listesi döndürür."""
    if lang not in STRINGS:
        lang = DEFAULT_LANGUAGE
    cmds = STRINGS[lang].get("commands", STRINGS[DEFAULT_LANGUAGE]["commands"])
    return [BotCommand(cmd, desc) for cmd, desc in cmds]
