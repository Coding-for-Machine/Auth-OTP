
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
from tortoise import Tortoise

import api
from config import (
    TOKEN,
    API_HOST,
    API_PORT,
    LOG_LEVEL,
    DROP_PENDING_UPDATES,
    OTP_TTL,
)
from utils.database import User
from utils.otp_session import create_or_get_session
from utils.cache import init_redis, close_redis


# =====================================================
# Logging
# =====================================================

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)

bot = Bot(token=TOKEN)
dp = Dispatcher()


# =====================================================
# Keyboard
# =====================================================

contact_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(
                text="📱 Telefon raqamni yuborish",
                request_contact=True,
            )
        ]
    ],
    resize_keyboard=True,
    one_time_keyboard=True,
)


# =====================================================
# OTP helpers
# =====================================================

async def send_otp(message: Message, otp_code: str) -> None:
    first_name = (
        message.from_user.first_name
        if message.from_user
        else "foydalanuvchi"
    )

    text = (
        f"✅ Salom, <b>{first_name}</b>!\n\n"
        f"🔑 Sizning OTP kodingiz: <code>{otp_code}</code>\n\n"
        f"⏳ Kod <b>{OTP_TTL} soniya</b> amal qiladi.\n"
        "❗ Iltimos, bu kodni hech kimga bermang."
    )

    await message.answer(text, parse_mode=ParseMode.HTML)


async def reply_cached_otp(message: Message) -> None:
    await message.answer(
        "⚠️ Siz uchun avval yaratilgan OTP kodi mavjud.\n"
        "⏳ Avval yuborilgan koddan foydalaning.",
    )


# =====================================================
# /start
# =====================================================

@dp.message(Command("start"))
async def start_handler(message: Message) -> None:
    await message.answer(
        "👋 Salom! Ro‘yxatdan o‘tish uchun telefon raqamingizni yuboring 👇",
        reply_markup=contact_keyboard,
    )


# =====================================================
# Contact handler
# =====================================================

@dp.message(lambda message: message.contact is not None)
async def contact_handler(message: Message) -> None:
    if message.from_user is None or message.contact is None:
        return

    # Faqat foydalanuvchining o'z kontaktini qabul qilamiz.
    if message.contact.user_id != message.from_user.id:
        await message.answer(
            "Iltimos, boshqa odamning emas, o‘z telefon raqamingizni yuboring.",
            reply_markup=contact_keyboard,
        )
        return

    telegram_id = message.from_user.id
    phone = message.contact.phone_number
    username = message.from_user.username or f"user{telegram_id}"

    full_name = (
        f"{message.contact.first_name or ''} "
        f"{message.contact.last_name or ''}"
    ).strip()

    user, created = await User.get_or_create(
        telegram_id=telegram_id,
        defaults={
            "phone": phone,
            "full_name": full_name,
            "username": username,
        },
    )

    if not created:
        user.phone = phone
        user.full_name = full_name
        user.username = username
        await user.save()

        await message.answer(
            f"👋 Salom, <b>{full_name}</b>!\n"
            "Siz avval ro‘yxatdan o‘tgansiz.\n"
            "🔑 Kirish uchun /login buyrug‘ini bosing.",
            parse_mode=ParseMode.HTML,
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    await create_or_get_session(telegram_id)

    # Funksiya qaytargan OTP va kesh holatini olamiz.
    _, otp_code, _, is_cached = await create_or_get_session(telegram_id)

    await message.answer(
        "🎉 Ro‘yxatdan o‘tish muvaffaqiyatli yakunlandi!",
        reply_markup=ReplyKeyboardRemove(),
    )

    if is_cached:
        await reply_cached_otp(message)
    else:
        await send_otp(message, otp_code)


# =====================================================
# /login
# =====================================================

@dp.message(Command("login"))
async def login_handler(message: Message) -> None:
    if message.from_user is None:
        return

    telegram_id = message.from_user.id
    user = await User.get_or_none(telegram_id=telegram_id)

    if user is None:
        await message.answer(
            "⚠️ Siz hali ro‘yxatdan o‘tmagansiz.\n"
            "❗ Avval /start buyrug‘i orqali ro‘yxatdan o‘ting.",
        )
        return

    if not user.is_active:
        await message.answer("⛔ Hisobingiz bloklangan.")
        return

    _, otp_code, _, is_cached = await create_or_get_session(telegram_id)

    if is_cached:
        await reply_cached_otp(message)
    else:
        await send_otp(message, otp_code)


# =====================================================
# Application lifecycle
# =====================================================

async def main() -> None:
    redis_initialized = False
    runner = None

    try:
        await bot.delete_webhook(
            drop_pending_updates=DROP_PENDING_UPDATES,
        )
        logger.info("Webhook sozlandi.")

        await api.init_db()
        await init_redis()
        redis_initialized = True

        runner = web.AppRunner(api.app)
        await runner.setup()

        site = web.TCPSite(
            runner,
            host=API_HOST,
            port=API_PORT,
        )
        await site.start()

        logger.info(
            "API server ishga tushdi: %s:%s",
            API_HOST,
            API_PORT,
        )

        logger.info("Bot polling boshlandi.")
        await dp.start_polling(bot)

    finally:
        logger.info("Ilova to‘xtatilmoqda...")

        if runner is not None:
            await runner.cleanup()

        if redis_initialized:
            await close_redis()

        await bot.session.close()
        await Tortoise.close_connections()

        logger.info("Ulanishlar yopildi.")


if __name__ == "__main__":
    asyncio.run(main())
