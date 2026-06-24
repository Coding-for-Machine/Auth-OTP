# api.py
import ssl
import time
import logging
import asyncio
from typing import Any

from aiohttp import web
from pydantic import BaseModel, field_validator, ValidationError
from tortoise import Tortoise
from decouple import config

from utils.jwt_ import create_token, verify_token
from utils.cache import get_cache, set_cache
from utils.database import Session, User

logger = logging.getLogger(__name__)

# Pydantic sxema
class OTPSchema(BaseModel):
    otp_code: str

    @field_validator("otp_code")
    @classmethod
    def otp_must_be_six_digits(cls, v: str) -> str:
        if not v.isdigit() or len(v) != 6:
            raise ValueError("OTP 6 xonali raqam bo'lishi kerak")
        return v


# Middleware-lar
@web.middleware
async def cors_middleware(request: web.Request, handler: Any) -> web.Response:
    if request.method == "OPTIONS":
        return web.Response(
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type, Authorization",
            }
        )
    response = await handler(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    return response


@web.middleware
async def rate_limit_middleware(request: web.Request, handler: Any) -> web.Response:
    ip = request.remote or "unknown"
    key = f"rate:{ip}:{request.path}:{request.method}"
    count, expire_at = get_cache(key)
    now = time.time()

    if count is None:
        set_cache(key, 1, 10)
    elif count >= 5:
        return web.json_response({"error": "Too many requests"}, status=429)
    else:
        set_cache(key, count + 1, max(1, int(expire_at - now)))

    return await handler(request)


# Himoyalangan yo'llar
_PROTECTED_PATHS = {"/api/user", "/api/verify"}


@web.middleware
async def auth_middleware(request: web.Request, handler: Any) -> web.Response:
    if request.path not in _PROTECTED_PATHS:
        return await handler(request)

    auth_header = request.headers.get("Authorization", "")
    parts = auth_header.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":
        return web.json_response({"error": "Token kerak"}, status=401)

    token = parts[1]
    payload = await verify_token(token)
    if payload is None:
        return web.json_response({"error": "Token noto'g'ri yoki eskirgan"}, status=401)
    telegram_id = payload.get("telegram_id")
    request["telegram_id"] = telegram_id
    return await handler(request)



# Handler-lar
async def health_check(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok"})


async def otp_login(request: web.Request) -> web.Response:
    try:
        body = await request.json()
    except Exception:
        return web.json_response({"error": "JSON formatda yuborilishi kerak"}, status=400)

    try:
        payload = OTPSchema(**body)
    except ValidationError as exc:
        return web.json_response({"error": exc.errors()}, status=422)

    otp = payload.otp_code
    ip = request.remote or "unknown"

    # --- OTP urinishlar cheklovi ---
    otp_attempt_key = f"otp_attempt:{ip}:{otp}"
    attempts, expire_at = get_cache(otp_attempt_key)
    now = time.time()

    if attempts is None:
        set_cache(otp_attempt_key, 1, 60)
    elif attempts >= 3:
        return web.json_response({"error": "OTP uchun juda ko'p urinish"}, status=429)
    else:
        set_cache(otp_attempt_key, attempts + 1, max(1, int(expire_at - now)))

    # 1. KESH TEKSHIRUV: Endi keshdan 'telegram_id' chiqadi!
    telegram_id, _ = get_cache(otp)
    if telegram_id is None:
        return web.json_response({"error": "OTP eskirgan yoki noto'g'ri"}, status=400)

    # 2. BAZADAN TEKSHIRUV: telegram_id orqali foydalanuvchini topamiz
    user = await User.get_or_none(telegram_id=telegram_id)
    if user is None:
        return web.json_response({"error": "Foydalanuvchi topilmadi"}, status=400)

    # 3. SESSUYANU OLISH: User FK orqali uning OneToOne sessiyasini yuklaymiz
    session = await Session.get_or_none(user_id=user.id)
    if session is None:
        return web.json_response({"error": "Sessiya topilmadi"}, status=400)

    jwt_token, _ = get_cache(f"jwt:{telegram_id}")
    if not jwt_token:
        iat, jwt_token, exp = create_token(user.telegram_id)
        session.iat = iat
        session.exp = exp
        await session.save()

    return web.json_response({
        "token": jwt_token,
        "user": {
            "user_id": user.telegram_id,
            "username": user.username,
            "phone": user.phone,
            "full_name": user.full_name,
            "last_login": str(session.last_login),
        },
    })


async def get_user(request: web.Request) -> web.Response:
    user = await User.get(telegram_id=request["telegram_id"])
    try:
        session = await Session.get_or_none(user_id=user.id)
        last_login = str(session.last_login) if session else None
    except Exception:
        last_login = None

    return web.json_response({
        "user": {
            "user_id": user.telegram_id,
            "username": user.username,
            "phone": user.phone,
            "full_name": user.full_name,
            "last_login": last_login,
        }
    })


async def verify(request: web.Request) -> web.Response:
    return web.Response(status=200)


# App xizmati
app = web.Application(
    middlewares=[cors_middleware, rate_limit_middleware, auth_middleware]
)

app.add_routes([
    web.get("/", health_check),
    web.post("/api/login", otp_login),
    web.get("/api/user", get_user),
    web.get("/api/verify", verify),
])

# DB ulanish qismi
async def init_db() -> None:
    is_ssl = config("DB_SSL", cast=bool, default=False)
    ssl_ctx = ssl.create_default_context() if is_ssl else False

    await Tortoise.init(
        config={
            "connections": {
                "default": {
                    "engine": "tortoise.backends.asyncpg",
                    "credentials": {
                        "host": config("DB_HOST"),
                        "port": int(config("DB_PORT", default=5432)),
                        "user": config("DB_USER"),
                        "password": config("DB_PASSWORD"),
                        "database": config("DB_DATABASE"),
                        "ssl": ssl_ctx, # 🌟 False bo'lsa mahalliy dockerda SSL talab qilmaydi
                    },
                }
            
            },
            "apps": {
                "models": {
                    "models": ["utils.database"],
                    "default_connection": "default",
                }
            },
        }
    )
    # Jadvallarni bazada avtomat hosil qilish
    await Tortoise.generate_schemas()
