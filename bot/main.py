"""
Buyruqlar:
    /start  — ro'yxatdan o'tish (telefon raqamini so'rash)
    /login  — tizimga kirish (OTP yuborish)

Handlerlar:
    contact — foydalanuvchi kontaktini qayta ishlash
"""

import asyncio
import logging

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from decouple import config
from tortoise import Tortoise

import api
from utils.database import User
from utils.otp_session import create_or_get_session

# ─────────────────────────────────────────
# Sozlama
# ─────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

TOKEN: str = config("TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()

# ─────────────────────────────────────────
# Klaviatura
# ─────────────────────────────────────────

_contact_keyboard = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)]],
    resize_keyboard=True,
    one_time_keyboard=True,
)

# ─────────────────────────────────────────
# Yordamchi funksiyalar
# ─────────────────────────────────────────

async def _send_otp(message: Message, otp_code: str) -> None:
    """Foydalanuvchiga OTP kodini yuboradi."""
    text = (
        f"✅ Salom, <b>{message.from_user.first_name}</b>!\n\n"
        f"🔑 Sizning OTP kodingiz: <code>{otp_code}</code>\n\n"
        "⏳ Kod <b>1 daqiqa</b> ichida amal qiladi.\n"
        "❗ Iltimos, bu kodni <b>hech kimga</b> ko'rsatmang."
    )
    await message.answer(text, parse_mode=ParseMode.HTML)


async def _reply_cached_otp(message: Message) -> None:
    """Keshda mavjud OTP haqida xabar beradi."""
    await message.answer(
        "⚠️ Sizning OTP kodingiz o'zgarmagan.\n"
        "⏳ Iltimos, avval yuborilgan kodni ishlating.",
        parse_mode=ParseMode.HTML,
    )


# ─────────────────────────────────────────
# Handler-lar
# ─────────────────────────────────────────

@dp.message(Command("start"))
async def start_handler(message: Message) -> None:
    """
    /start — ro'yxatdan o'tish uchun telefon raqamini so'raydi.
    """
    await message.answer(
        "👋 Salom! Ro'yxatdan o'tish uchun telefon raqamingizni yuboring 👇",
        reply_markup=_contact_keyboard,
    )


@dp.message(lambda m: m.contact is not None)
async def contact_handler(message: Message) -> None:
    """
    Foydalanuvchi kontaktini qabul qiladi.

    - Yangi foydalanuvchi bo'lsa: yaratadi va OTP yuboradi.
    - Mavjud foydalanuvchi bo'lsa: /login ga yo'naltiradi.
    """
    telegram_id = message.from_user.id
    phone = message.contact.phone_number
    username = message.from_user.username or f"user{telegram_id}"
    full_name = (
        f"{message.contact.first_name or ''} {message.contact.last_name or ''}".strip()
    )

    user, created = await User.get_or_create(
        telegram_id=telegram_id,
        defaults={"phone": phone, "full_name": full_name, "username": username},
    )

    if not created:
        # Ma'lumotlarni yangilash
        user.phone = phone
        user.full_name = full_name
        user.username = username
        await user.save()
        await message.answer(
            f"👋 Salom, <b>{full_name}</b>! Siz allaqachon ro'yxatdan o'tgansiz.\n"
            "🔑 /login buyrug'ini bosing.",
            parse_mode=ParseMode.HTML,
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    user, otp_code, _, is_cached = await create_or_get_session(telegram_id)

    await message.answer("🎉", reply_markup=ReplyKeyboardRemove())
    if is_cached:
        await _reply_cached_otp(message)
    else:
        await _send_otp(message, otp_code)


@dp.message(Command("login"))
async def login_handler(message: Message) -> None:
    """
    /login — ro'yxatdan o'tgan foydalanuvchiga OTP yuboradi.
    """
    telegram_id = message.from_user.id
    user = await User.get_or_none(telegram_id=telegram_id)

    if user is None:
        await message.answer(
            "⚠️ Siz ro'yxatdan o'tmagansiz.\n"
            "❗ /start orqali ro'yxatdan o'ting.",
            parse_mode=ParseMode.HTML,
        )
        return

    user, otp_code, _, is_cached = await create_or_get_session(telegram_id)

    if is_cached:
        await _reply_cached_otp(message)
    else:
        await message.answer("💯")
        await _send_otp(message, otp_code)


# ─────────────────────────────────────────
# Ishga tushirish
# ─────────────────────────────────────────

async def main() -> None:
    # Webhook ni tozalaymiz — conflict bo'lmasligi uchun
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Webhook o'chirildi.")

    await api.init_db()

    from utils.cache import init_redis, close_redis
    await init_redis()

    runner = web.AppRunner(api.app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()
    logger.info("API server: http://0.0.0.0:8080")

    logger.info("Bot polling boshlandi...")
    polling_task = asyncio.create_task(dp.start_polling(bot))

    try:
        await polling_task
    finally:
        logger.info("To'xtatilmoqda...")
        await runner.cleanup()
        await close_redis()
        try:
            await bot.session.close()
        except Exception:
            pass
        await Tortoise.close_connections()
        logger.info("Barcha ulanishlar yopildi.")


if __name__ == "__main__":
    asyncio.run(main())