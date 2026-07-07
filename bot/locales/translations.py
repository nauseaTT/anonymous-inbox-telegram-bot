# Author: nauseatt
"""Persian / English translations for Anonymous Inbox v1.3.0."""

from __future__ import annotations

from typing import Any

TRANSLATIONS: dict[str, dict[str, str]] = {
    "start_welcome": {
        "fa": (
            "🎭 <b>به Anonymous Inbox خوش اومدی، {name}!</b>\n\n"
            "اینجا لینک اختصاصی ناشناس خودت رو می‌گیری، پیام ناشناس دریافت می‌کنی و به همون پیام‌ها هم ناشناس جواب می‌دی.\n\n"
            "از منوی حرفه‌ای زیر یکی از گزینه‌ها رو انتخاب کن 👇"
        ),
        "en": (
            "🎭 <b>Welcome to Anonymous Inbox, {name}!</b>\n\n"
            "Get your private anonymous link, receive anonymous messages, and reply back anonymously from the same chat.\n\n"
            "Choose an option from the premium menu below 👇"
        ),
    },
    "your_share_link": {
        "fa": (
            "🔗 <b>لینک اختصاصی ناشناس تو آماده‌ست</b>\n"
            "<code>{link}</code>\n\n"
            "این لینک رو هرجا منتشر کنی، بقیه می‌تونن کاملاً ناشناس بهت پیام بدن."
        ),
        "en": (
            "🔗 <b>Your anonymous share link is ready</b>\n"
            "<code>{link}</code>\n\n"
            "Share this link anywhere — people can message you anonymously."
        ),
    },
    "send_anon_prompt": {
        "fa": (
            "✍️ پیامت برای <b>{name}</b> رو بفرست.\n"
            "می‌تونی متن، عکس، ویدیو، ویس، موزیک، فایل یا استیکر ارسال کنی.\n\n"
            "برای خروج از این حالت: /cancel"
        ),
        "en": (
            "✍️ Send your message to <b>{name}</b>.\n"
            "You can send text, photo, video, voice, audio, document, or sticker.\n\n"
            "To exit this mode, send /cancel"
        ),
    },
    "message_sent": {
        "fa": "✅ پیام ناشناس با موفقیت ارسال شد. اگر خواستی، پیام بعدی رو هم همینجا بفرست.",
        "en": "✅ Anonymous message sent successfully. You can send another one right here.",
    },
    "you_got_message": {
        "fa": "📩 <b>یک پیام ناشناس جدید دریافت کردی</b>\n<i>برای جواب دادن، روی خود پیام ریپلای بزن یا از دکمه پاسخ استفاده کن.</i>",
        "en": "📩 <b>You received a new anonymous message</b>\n<i>Reply to the message directly or use the reply button.</i>",
    },
    "reply_sent_to_sender": {
        "fa": "💬 پاسخ ناشناس تو برای فرستنده ارسال شد.",
        "en": "💬 Your anonymous reply has been delivered to the sender.",
    },
    "you_got_reply": {
        "fa": "💬 <b>یک پاسخ ناشناس جدید دریافت کردی</b>",
        "en": "💬 <b>You received a new anonymous reply</b>",
    },
    "self_message_blocked": {
        "fa": "🙃 نمی‌تونی از لینک خودت به خودت پیام ناشناس بدی.",
        "en": "🙃 You can't send an anonymous message to yourself.",
    },
    "cancel_ok": {"fa": "❌ عملیات لغو شد.", "en": "❌ Operation cancelled."},
    "invalid_link": {
        "fa": "🚫 این لینک نامعتبره یا صاحب لینک دیگه در ربات وجود نداره.",
        "en": "🚫 This link is invalid or its owner no longer exists in the bot.",
    },
    "you_are_banned": {
        "fa": "🛑 دسترسی شما توسط مدیر محدود شده است.{reason}",
        "en": "🛑 Your access has been restricted by an admin.{reason}",
    },
    "blocked_by_recipient": {
        "fa": "🚫 این کاربر دریافت پیام از شما رو مسدود کرده.",
        "en": "🚫 This user has blocked messages from you.",
    },
    "rate_limited": {
        "fa": "⏳ خیلی سریع پیام می‌فرستی. چند ثانیه صبر کن و دوباره امتحان کن.",
        "en": "⏳ You're sending messages too fast. Wait a few seconds and try again.",
    },
    "unknown_command": {
        "fa": "🤔 این دستور شناخته نشد. /help رو بزن.",
        "en": "🤔 Unknown command. Try /help.",
    },
    "must_join_channels": {
        "fa": (
            "📢 <b>برای استفاده از ربات، ابتدا عضو کانال‌ها / گروه‌های زیر شو</b>\n\n"
            "بعد از عضویت روی دکمه <b>«✅ بررسی عضویت»</b> بزن."
        ),
        "en": (
            "📢 <b>To use the bot, join the channels / groups below first</b>\n\n"
            "After joining, tap <b>“✅ Verify”</b>."
        ),
    },
    "join_verified": {
        "fa": "✅ عضویت تأیید شد. حالا همه امکانات ربات برات فعاله.",
        "en": "✅ Membership verified. All bot features are now available to you.",
    },
    "join_not_verified": {
        "fa": "❌ هنوز عضو همه کانال‌های اجباری نشدی.",
        "en": "❌ You still haven't joined all required channels.",
    },
    "btn_my_link": {"fa": "🔗 لینک من", "en": "🔗 My link"},
    "btn_settings": {"fa": "⚙️ تنظیمات", "en": "⚙️ Settings"},
    "btn_help": {"fa": "❓ راهنما", "en": "❓ Help"},
    "btn_lang": {"fa": "🌐 زبان", "en": "🌐 Language"},
    "btn_admin": {"fa": "👑 پنل ادمین", "en": "👑 Admin panel"},
    "btn_referral": {"fa": "🎁 دعوت دوستان", "en": "🎁 Invite friends"},
    "btn_reply": {"fa": "💬 پاسخ", "en": "💬 Reply"},
    "btn_block": {"fa": "🚫 بلاک", "en": "🚫 Block"},
    "btn_seen": {"fa": "پیامتو دیدم 👀", "en": "Seen 👀"},
    "btn_seen_done": {"fa": "✅ دیده شد", "en": "✅ Seen"},
    "btn_reveal": {"fa": "👁 فرستنده", "en": "👁 Reveal"},
    "btn_back": {"fa": "🔙 بازگشت", "en": "🔙 Back"},
    "btn_verify": {"fa": "✅ بررسی عضویت", "en": "✅ Verify"},
    "btn_copy_link": {"fa": "📋 کپی لینک", "en": "📋 Copy link"},
    "btn_open_link": {"fa": "🚀 باز کردن لینک", "en": "🚀 Open link"},
    "btn_welcome_message": {"fa": "✍️ پیام خوش‌آمد", "en": "✍️ Welcome message"},
    "btn_stats": {"fa": "📊 آمار", "en": "📊 Stats"},
    "btn_broadcast": {"fa": "📢 همگانی", "en": "📢 Broadcast"},
    "btn_ban": {"fa": "🛑 بن کاربر", "en": "🛑 Ban user"},
    "btn_unban": {"fa": "✅ آن‌بن", "en": "✅ Unban"},
    "btn_sponsors": {"fa": "📣 جوین اجباری", "en": "📣 Forced join"},
    "btn_promo": {"fa": "🪄 دکمه تبلیغ", "en": "🪄 Promo button"},
    "btn_add_admin": {"fa": "➕ افزودن ادمین", "en": "➕ Add admin"},
    "btn_del_admin": {"fa": "➖ حذف ادمین", "en": "➖ Remove admin"},
    "btn_add": {"fa": "➕ افزودن", "en": "➕ Add"},
    "seen_notified_recipient": {
        "fa": "✅ به فرستنده اطلاع داده شد که پیامش رو دیدی.",
        "en": "✅ The sender has been notified that you saw the message.",
    },
    "seen_already": {"fa": "ℹ️ قبلاً این اعلان ارسال شده.", "en": "ℹ️ This notification was already sent."},
    "seen_notify_sender": {
        "fa": "👀 <b>گیرنده، پیام ناشناس تو رو دید.</b>",
        "en": "👀 <b>The recipient has seen your anonymous message.</b>",
    },
    "reveal_info": {
        "fa": (
            "👁 <b>اطلاعات فرستنده</b>\n\n"
            "🆔 شناسه عددی: <code>{tg_id}</code>\n"
            "👤 نام کامل: {full_name}\n"
            "🔗 یوزرنیم: {username}"
        ),
        "en": (
            "👁 <b>Sender information</b>\n\n"
            "🆔 Numeric ID: <code>{tg_id}</code>\n"
            "👤 Full name: {full_name}\n"
            "🔗 Username: {username}"
        ),
    },
    "settings_menu": {
        "fa": "⚙️ <b>تنظیمات حساب</b>\nتنظیم موردنظرت رو از منوی زیر انتخاب کن:",
        "en": "⚙️ <b>Account settings</b>\nChoose what you want to configure:",
    },
    "set_welcome_prompt": {
        "fa": (
            "✍️ پیام خوش‌آمد شخصی خودت رو بفرست.\n"
            "این متن قبل از ارسال پیام به فرستنده‌های ناشناس نمایش داده میشه.\n\n"
            "برای حذف پیام فعلی، فقط <code>-</code> بفرست."
        ),
        "en": (
            "✍️ Send your personal welcome message.\n"
            "This text will be shown to anonymous senders before they send a message.\n\n"
            "To remove the current message, send <code>-</code>."
        ),
    },
    "welcome_saved": {
        "fa": "✅ پیام خوش‌آمد با موفقیت ذخیره شد.",
        "en": "✅ Welcome message saved successfully.",
    },
    "lang_changed": {
        "fa": "🌐 زبان ربات روی فارسی تنظیم شد.",
        "en": "🌐 Bot language has been switched to English.",
    },
    "referral_info": {
        "fa": (
            "🎁 <b>سیستم دعوت دوستان</b>\n\n"
            "برای هر دوستی که با لینک تو ربات رو استارت کنه، <b>{reward} امتیاز</b> می‌گیری.\n\n"
            "🔗 لینک دعوتت:\n<code>{link}</code>\n\n"
            "👥 تعداد دعوت موفق: <b>{count}</b>\n"
            "⭐ امتیاز کل: <b>{points}</b>"
        ),
        "en": (
            "🎁 <b>Referral program</b>\n\n"
            "You earn <b>{reward} points</b> for every friend who starts the bot using your link.\n\n"
            "🔗 Your referral link:\n<code>{link}</code>\n\n"
            "👥 Successful invites: <b>{count}</b>\n"
            "⭐ Total points: <b>{points}</b>"
        ),
    },
    "admin_panel": {
        "fa": "👑 <b>پنل مدیریت حرفه‌ای</b>\nیکی از عملیات‌های زیر رو انتخاب کن:",
        "en": "👑 <b>Professional admin panel</b>\nChoose one of the actions below:",
    },
    "admin_stats": {
        "fa": (
            "📊 <b>آمار لحظه‌ای ربات</b>\n\n"
            "👥 کل کاربران: <b>{total_users}</b>\n"
            "🟢 فعال در ۲۴ ساعت اخیر: <b>{active_24h}</b>\n"
            "🛑 کاربران بن‌شده: <b>{banned_users}</b>\n"
            "📨 کل پیام‌های ناشناس: <b>{total_messages}</b>\n"
            "📅 پیام‌های امروز: <b>{messages_today}</b>"
        ),
        "en": (
            "📊 <b>Live bot statistics</b>\n\n"
            "👥 Total users: <b>{total_users}</b>\n"
            "🟢 Active in last 24h: <b>{active_24h}</b>\n"
            "🛑 Banned users: <b>{banned_users}</b>\n"
            "📨 Total anonymous messages: <b>{total_messages}</b>\n"
            "📅 Messages today: <b>{messages_today}</b>"
        ),
    },
    "admin_only": {"fa": "🔒 این بخش فقط برای ادمین‌هاست.", "en": "🔒 This section is for admins only."},
    "owner_only": {"fa": "👑 این بخش فقط برای مالک رباته.", "en": "👑 This section is for the bot owner only."},
    "broadcast_prompt": {
        "fa": "📢 پیام یا مدیایی که باید برای همه کاربران ارسال بشه رو بفرست.\nبرای لغو: /cancel",
        "en": "📢 Send the message or media you want to broadcast to all users.\nTo cancel: /cancel",
    },
    "broadcast_sending": {
        "fa": "📤 ارسال همگانی برای <b>{count}</b> کاربر شروع شد...",
        "en": "📤 Broadcast started for <b>{count}</b> users...",
    },
    "broadcast_done": {
        "fa": "✅ ارسال همگانی تمام شد.\n✔️ موفق: <b>{ok}</b>\n❌ ناموفق: <b>{fail}</b>",
        "en": "✅ Broadcast completed.\n✔️ Success: <b>{ok}</b>\n❌ Failed: <b>{fail}</b>",
    },
    "ask_user_id": {
        "fa": "🆔 شناسه عددی کاربر رو ارسال کن:",
        "en": "🆔 Send the user's numeric ID:",
    },
    "ask_ban_reason": {
        "fa": "📝 دلیل بن رو بفرست یا برای بن بدون دلیل <code>-</code> ارسال کن.",
        "en": "📝 Send the ban reason or send <code>-</code> for no reason.",
    },
    "user_banned": {"fa": "🛑 کاربر <code>{tg_id}</code> بن شد.", "en": "🛑 User <code>{tg_id}</code> has been banned."},
    "user_unbanned": {"fa": "✅ کاربر <code>{tg_id}</code> آن‌بن شد.", "en": "✅ User <code>{tg_id}</code> has been unbanned."},
    "admin_added": {"fa": "✅ کاربر <code>{tg_id}</code> ادمین شد.", "en": "✅ User <code>{tg_id}</code> was promoted to admin."},
    "admin_removed": {"fa": "✅ کاربر <code>{tg_id}</code> از ادمینی خارج شد.", "en": "✅ User <code>{tg_id}</code> was removed from admins."},
    "user_not_found": {"fa": "❌ کاربری با این شناسه پیدا نشد.", "en": "❌ No user found with this ID."},
    "sponsors_menu": {
        "fa": "📣 <b>مدیریت جوین اجباری</b>\nکانال‌های فعال یا غیرفعال رو از همینجا مدیریت کن.",
        "en": "📣 <b>Forced-join management</b>\nManage active and inactive channels from here.",
    },
    "add_sponsor_prompt": {
        "fa": (
            "➕ یوزرنیم یا chat_id کانال / گروه رو بفرست.\n"
            "مثال:\n<code>@mychannel</code>\n<code>-1001234567890</code>\n\n"
            "<b>نکته:</b> ربات باید در آن کانال یا گروه ادمین باشد."
        ),
        "en": (
            "➕ Send the username or chat_id of the channel / group.\n"
            "Examples:\n<code>@mychannel</code>\n<code>-1001234567890</code>\n\n"
            "<b>Note:</b> the bot must be an admin there."
        ),
    },
    "sponsor_added": {"fa": "✅ کانال یا گروه با موفقیت اضافه شد.", "en": "✅ Channel or group added successfully."},
    "sponsor_exists": {"fa": "ℹ️ این کانال یا گروه از قبل در لیست جوین اجباری وجود دارد.", "en": "ℹ️ This channel or group is already in the forced-join list."},
    "sponsor_invalid": {"fa": "❌ کانال یا گروه پیدا نشد یا ربات به آن دسترسی ندارد.", "en": "❌ Channel or group not found, or the bot cannot access it."},
    "sponsor_bot_not_admin": {"fa": "❌ برای کار کردن جوین اجباری، ربات باید در آن کانال یا گروه ادمین باشد.", "en": "❌ For forced join to work, the bot must be an admin in that channel or group."},
    "sponsor_missing_join_link": {"fa": "❌ این کانال یا گروه لینک جوین معتبر ندارد. آن را عمومی کنید یا برای ربات لینک دعوت معتبر در دسترس باشد.", "en": "❌ This channel or group does not have a valid join link. Make it public or ensure the bot can access a valid invite link."},
    "sponsor_removed": {"fa": "🗑 مورد انتخاب‌شده حذف شد.", "en": "🗑 Selected item removed."},
    "set_promo_text_prompt": {
        "fa": (
            "✍️ متن دکمه تبلیغ زیر پیام‌ها رو بفرست.\n"
            "این دکمه زیر تمام پیام‌های ناشناس نمایش داده میشه.\n\n"
            "برای غیرفعال‌سازی تبلیغ: <code>-</code>"
        ),
        "en": (
            "✍️ Send the promo button text shown below anonymous messages.\n"
            "This button will appear below every anonymous message.\n\n"
            "To disable the promo: <code>-</code>"
        ),
    },
    "set_promo_url_prompt": {
        "fa": (
            "🔗 حالا لینک تبلیغ رو بفرست.\n"
            "لینک باید با <code>http://</code> یا <code>https://</code> شروع بشه.\n\n"
            "برای لغو: /cancel"
        ),
        "en": (
            "🔗 Now send the promo URL.\n"
            "It must start with <code>http://</code> or <code>https://</code>.\n\n"
            "To cancel: /cancel"
        ),
    },
    "promo_saved": {
        "fa": "✅ دکمه تبلیغ ذخیره شد و از این به بعد زیر پیام‌های ناشناس نمایش داده میشه.",
        "en": "✅ Promo button saved and will now appear below anonymous messages.",
    },
    "promo_cleared": {"fa": "🗑 دکمه تبلیغ غیرفعال شد.", "en": "🗑 Promo button disabled."},
    "promo_invalid_url": {
        "fa": "❌ لینک نامعتبره. فقط http و https مجاز هستند.",
        "en": "❌ Invalid URL. Only http and https are allowed.",
    },
    "help_text": {
        "fa": (
            "❓ <b>راهنمای Anonymous Inbox</b>\n\n"
            "🔹 /start — ورود به منوی اصلی\n"
            "🔹 /link — دریافت لینک ناشناس اختصاصی\n"
            "🔹 /language — تغییر زبان\n"
            "🔹 /cancel — خروج از عملیات فعلی\n"
            "🔹 /admin — پنل مدیریت (فقط ادمین‌ها)\n\n"
            "<b>نحوه استفاده:</b>\n"
            "1) لینک خودت رو از بخش لینک من بگیر.\n"
            "2) لینکت رو منتشر کن.\n"
            "3) دیگران از طریق همون لینک بهت ناشناس پیام می‌دن.\n"
            "4) برای جواب دادن، روی پیام ریپلای بزن یا دکمه پاسخ رو لمس کن."
        ),
        "en": (
            "❓ <b>Anonymous Inbox Guide</b>\n\n"
            "🔹 /start — open the main menu\n"
            "🔹 /link — get your personal anonymous link\n"
            "🔹 /language — change language\n"
            "🔹 /cancel — exit current flow\n"
            "🔹 /admin — admin panel (admins only)\n\n"
            "<b>How it works:</b>\n"
            "1) Get your link from My Link.\n"
            "2) Share it anywhere you want.\n"
            "3) People use that link to send you anonymous messages.\n"
            "4) Reply directly from the same chat using Reply or the reply button."
        ),
    },
    "owner_badge_appended": {
        "fa": "\n\n👑 <i>این پیام برای مالک ربات ارسال شده</i>",
        "en": "\n\n👑 <i>This message was sent to the bot owner</i>",
    },
    "btn_rotate_link": {"fa": "♻️ تجدید لینک", "en": "♻️ Rotate link"},
    "btn_blocklist": {"fa": "🚫 لیست بلاک", "en": "🚫 Block list"},
    "link_rotated": {
        "fa": (
            "♻️ <b>لینک ناشناس جدید برات ساخته شد.</b>\n"
            "<code>{link}</code>\n\n"
            "حالا لینک قبلی دیگه کار نمی‌کنه ⚠️"
        ),
        "en": (
            "♻️ <b>A fresh anonymous link was generated for you.</b>\n"
            "<code>{link}</code>\n\n"
            "The old link is no longer valid ⚠️"
        ),
    },
    "blocklist_empty": {
        "fa": "✨ فعلاً کسی رو بلاک نکردی.",
        "en": "✨ Your block list is empty.",
    },
    "blocklist_header": {
        "fa": "🚫 <b>لیست کاربران بلاک شده</b>\nتعداد: <b>{count}</b>",
        "en": "🚫 <b>Blocked users</b>\nTotal: <b>{count}</b>",
    },
    "btn_unblock": {"fa": "✅ رفع بلاک", "en": "✅ Unblock"},
    "user_unblocked": {
        "fa": "✅ کاربر از لیست بلاک تو حذف شد.",
        "en": "✅ The user has been removed from your block list.",
    },
    "stats_quick": {
        "fa": (
            "📊 <b>آمار سریع</b>\n"
            "👥 کاربران: <b>{total_users}</b> | فعال 24س: <b>{active_24h}</b>\n"
            "📨 پیام‌ها: <b>{total_messages}</b> | امروز: <b>{messages_today}</b>"
        ),
        "en": (
            "📊 <b>Quick stats</b>\n"
            "👥 Users: <b>{total_users}</b> | Active 24h: <b>{active_24h}</b>\n"
            "📨 Messages: <b>{total_messages}</b> | Today: <b>{messages_today}</b>"
        ),
    },
    "userinfo_usage": {
        "fa": "🔍 استفاده: <code>/userinfo &lt;tg_id&gt;</code>",
        "en": "🔍 Usage: <code>/userinfo &lt;tg_id&gt;</code>",
    },
    "userinfo_report": {
        "fa": (
            "🔍 <b>پروفایل کاربر</b>\n\n"
            "🆔 <code>{tg_id}</code>\n"
            "👤 {full_name}\n"
            "🔗 {username}\n"
            "🌐 زبان: {user_language}\n"
            "👑 ادمین: {is_admin} | مالک: {is_owner}\n"
            "🔞 بن‌شده: {is_banned}\n"
            "📤 ارسال‌شده: <b>{sent}</b> | 📥 دریافت‌شده: <b>{received}</b>\n"
            "📅 عضویت: <code>{created_at}</code>\n"
            "🟢 آخرین فعالیت: <code>{last_active}</code>"
        ),
        "en": (
            "🔍 <b>User profile</b>\n\n"
            "🆔 <code>{tg_id}</code>\n"
            "👤 {full_name}\n"
            "🔗 {username}\n"
            "🌐 Language: {user_language}\n"
            "👑 Admin: {is_admin} | Owner: {is_owner}\n"
            "🔞 Banned: {is_banned}\n"
            "📤 Sent: <b>{sent}</b> | 📥 Received: <b>{received}</b>\n"
            "📅 Joined: <code>{created_at}</code>\n"
            "🟢 Last active: <code>{last_active}</code>"
        ),
    },
}


def t(key: str, lang: str = "fa", **kwargs: Any) -> str:
    entry = TRANSLATIONS.get(key, {})
    text = entry.get(lang) or entry.get("fa") or key
    if kwargs:
        try:
            text = text.format(**kwargs)
        except Exception:
            pass
    return text
