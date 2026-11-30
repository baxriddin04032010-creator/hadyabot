import asyncio
import logging
import os
import sqlite3
from aiohttp import web
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup

# -------------------- SOZLAMALAR --------------------
BOT_TOKEN = "9119546087:AAHqyFMOsO2KwI2wFDuHydetxxbmVXX873A"
CHANNEL_ID = "@kgckgkkkggk"        # Yoki -1001234567890
CHANNEL_URL = "https://t.me/kgckgkkkggk"
GIFT_FILE_PATH = "IMG_20261107_161130_1794147206574.jpg"             # Shu papkadagi sovg'a fayli nomi

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# -------------------- SQLITE BAZA --------------------
def init_db():
    conn = sqlite3.connect("bot_database.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            promo_code TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS promo_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE,
            is_used INTEGER DEFAULT 0
        )
    """)
    sample_codes = [("GIFT-2026-A1",), ("GIFT-2026-B2",), ("GIFT-2026-C3",)]
    cursor.executemany("INSERT OR IGNORE INTO promo_codes (code) VALUES (?)", sample_codes)
    conn.commit()
    conn.close()

# -------------------- OBUNA TEKSHIRUVI --------------------
async def is_subscribed(user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        return member.status in {"creator", "administrator", "member"}
    except Exception as e:
        logging.error(f"Obunani tekshirishda xato: {e}")
        return False

def get_subscribe_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Kanalga o‘tish", url=CHANNEL_URL)],
            [InlineKeyboardButton(text="✅ Obunani tekshirish", callback_data="check_sub")],
        ]
    )

def get_main_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎁 Promo-kod olish", callback_data="get_promo")],
            [InlineKeyboardButton(text="📁 Faylni yuklab olish", callback_data="get_file")],
        ]
    )

async def ensure_subscribed(callback: types.CallbackQuery) -> bool:
    if not await is_subscribed(callback.from_user.id):
        await callback.answer("Avval kanalga obuna bo‘ling!", show_alert=True)
        await callback.message.answer(
            "⚠️ Sovg‘ani olish uchun avval kanalga obuna bo‘ling:",
            reply_markup=get_subscribe_keyboard()
        )
        return False
    return True

# -------------------- HANDLERLAR --------------------
@dp.message(CommandStart())
async def start_handler(message: types.Message):
    conn = sqlite3.connect("bot_database.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)",
        (message.from_user.id, message.from_user.username)
    )
    conn.commit()
    conn.close()

    await message.answer(
        f"Assalomu alaykum, {message.from_user.first_name}!\n"
        f"Sovg‘ani olish uchun pastdagi tugmalardan birini tanlang:",
        reply_markup=get_main_keyboard()
    )

@dp.callback_query(F.data == "check_sub")
async def check_sub_handler(callback: types.CallbackQuery):
    if await is_subscribed(callback.from_user.id):
        await callback.answer("Obuna tasdiqlandi! 🎉")
        await callback.message.delete()
        await callback.message.answer(
            "Rahmat! Endi sovg‘ani olishingiz mumkin:",
            reply_markup=get_main_keyboard()
        )
    else:
        await callback.answer("❌ Hali kanalga obuna bo‘lmagansiz!", show_alert=True)

@dp.callback_query(F.data == "get_promo")
async def get_promo_handler(callback: types.CallbackQuery):
    if not await ensure_subscribed(callback):
        return

    user_id = callback.from_user.id
    conn = sqlite3.connect("bot_database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT promo_code FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    if row and row[0]:
        await callback.answer("Siz allaqachon promo-kod olgansiz!", show_alert=True)
        await callback.message.answer(f"Sizning promo-kodingiz: `{row[0]}`", parse_mode="Markdown")
        conn.close()
        return

    cursor.execute("SELECT id, code FROM promo_codes WHERE is_used = 0 LIMIT 1")
    promo = cursor.fetchone()
    if promo:
        promo_id, code = promo
        cursor.execute("UPDATE promo_codes SET is_used = 1 WHERE id = ?", (promo_id,))
        cursor.execute("UPDATE users SET promo_code = ? WHERE user_id = ?", (code, user_id))
        conn.commit()
        await callback.answer("Promo-kod berildi!")
        await callback.message.answer(f"🎉 Tabriklaymiz! Promo-kodingiz:\n\n`{code}`", parse_mode="Markdown")
    else:
        await callback.answer("Promo-kodlar tugadi!", show_alert=True)
        await callback.message.answer("Hozircha promo-kodlar qolmadi.")

    conn.close()

@dp.callback_query(F.data == "get_file")
async def get_file_handler(callback: types.CallbackQuery):
    if not await ensure_subscribed(callback):
        return

    await callback.answer("Fayl yuborilmoqda...")
    try:
        doc = FSInputFile(GIFT_FILE_PATH, filename="Sovga_Fayli.pdf")
        await callback.message.answer_document(document=doc, caption="🎁 Mana sizning sovg‘a faylingiz!")
    except FileNotFoundError:
        await callback.message.answer("❌ Fayl topilmadi. `sample.pdf` faylini papkaga joylang.")

# -------------------- ISHGA TUSHIRISH --------------------
async def health_check(request):
    return web.Response(text="Bot is running!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()
    await start_web_server()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
    
