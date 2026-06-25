import ssl
import time
import logging
from typing import Any

from aiohttp import web
from pydantic import BaseModel, model_validator, ValidationError
from tortoise import Tortoise
from tortoise.exceptions import OperationalError
from decouple import config

from utils.jwt_ import create_token, verify_token
from utils.cache import get_cache, set_cache, delete_cache
from utils.database import Session, User

logger = logging.getLogger(__name__)


# ── CORS sozlamalari (.env dan) ───────────────────────────────────

def _load_cors_config() -> dict:
    origins_raw = config("CORS_ALLOW_ORIGINS", default="*")
    origins = [o.strip() for o in origins_raw.split(",") if o.strip()]

    return {
        "origins": set(origins),
        "allow_all": "*" in origins,
        "methods": config("CORS_ALLOW_METHODS", default="GET, POST, OPTIONS"),
        "headers": config("CORS_ALLOW_HEADERS", default="Content-Type, Authorization"),
        "max_age": config("CORS_MAX_AGE", default="600"),
    }

_CORS = _load_cors_config()


# ── Pydantic schema ───────────────────────────────────────────────

class OTPSchema(BaseModel):
    otp: str

    @model_validator(mode="before")
    @classmethod
    def validate_entire_input(cls, data: any) -> any:
        # Agar yuborilgan ma'lumot dict bo'lmasa yoki otp kaliti bo'lmasa
        if not isinstance(data, dict) or "otp" not in data:
            raise ValueError("Yuborilgan ma'lumotlar formati noto'g'ri. 'otp' maydoni majburiy!")
        
        otp = str(data["otp"])
        # 6 xonali raqam ekanligini tekshirish
        if not otp.isdigit() or len(otp) != 6:
            raise ValueError("OTP kodi aniq 6 xonali raqam bo'lishi kerak!")
            
        return data
        

# ── Middleware-lar ────────────────────────────────────────────────

@web.middleware
async def error_middleware(request: web.Request, handler: Any) -> web.Response:
    try:
        return await handler(request)
    except web.HTTPException as e:
        return web.json_response({"error": e.reason}, status=e.status)
    except Exception as e:
        logger.exception("Kutilmagan xato [%s %s]: %s", request.method, request.path, e)
        return web.json_response({"error": "Ichki server xatosi"}, status=500)

@web.middleware
async def cors_middleware(request: web.Request, handler: Any) -> web.Response:
    origin = request.headers.get("Origin", "")

    # Origin ruxsatini tekshiramiz
    origin_allowed = _CORS["allow_all"] or origin in _CORS["origins"]
    allowed_origin = "*" if _CORS["allow_all"] else (origin if origin_allowed else "")

    if request.method == "OPTIONS":
        if not origin_allowed:
            return web.Response(status=403)
        return web.Response(
            status=204,
            headers={
                "Access-Control-Allow-Origin": allowed_origin,
                "Access-Control-Allow-Methods": _CORS["methods"],
                "Access-Control-Allow-Headers": _CORS["headers"],
                "Access-Control-Max-Age": _CORS["max_age"],
            },
        )

    response = await handler(request)

    if origin_allowed and allowed_origin:
        response.headers["Access-Control-Allow-Origin"] = allowed_origin
        response.headers["Access-Control-Allow-Methods"] = _CORS["methods"]
        response.headers["Access-Control-Allow-Headers"] = _CORS["headers"]

    return response


@web.middleware
async def rate_limit_middleware(request: web.Request, handler: Any) -> web.Response:
    try:
        ip = request.remote or "unknown"
        key = f"rate:{ip}:{request.path}:{request.method}"
        count, _ = await get_cache(key)

        if count is None:
            await set_cache(key, 1, 10)
        elif int(count) >= 5:
            return web.json_response({"error": "Too many requests"}, status=429)
        else:
            await set_cache(key, int(count) + 1, 10)
    except Exception as e:
        logger.error("Rate limit xatosi: %s", e)

    return await handler(request)


_PROTECTED_PATHS = {"/api/user", "/api/verify"}


@web.middleware
async def auth_middleware(request: web.Request, handler: Any) -> web.Response:
    if request.path not in _PROTECTED_PATHS:
        return await handler(request)

    auth_header = request.headers.get("Authorization", "")
    parts = auth_header.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":
        return web.json_response({"error": "Token kerak"}, status=401)

    try:
        payload = await verify_token(parts[1])
    except Exception as e:
        logger.error("Token tekshirishda xato: %s", e)
        return web.json_response({"error": "Token tekshirishda xato"}, status=401)

    if payload is None:
        return web.json_response({"error": "Token noto'g'ri yoki eskirgan"}, status=401)

    request["telegram_id"] = payload.get("telegram_id")
    return await handler(request)


# ── Handler-lar ───────────────────────────────────────────────────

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
        # exc.errors() ro'yxatidan birinchi xato elementini xavfsiz ajratib olamiz
        errors = exc.errors()
        if errors and isinstance(errors, list):
            error_msg = errors[0].get("msg", "Validatsiya xatosi yuz berdi")
        else:
            error_msg = "Kiritilgan ma'lumotlar noto'g'ri"
            
        # Pydantic qo'shadigan ortiqcha prefiksni chiroyli tozalaymiz
        if error_msg.startswith("Value error, "):
            error_msg = error_msg.replace("Value error, ", "")
            
        return web.json_response({"error": error_msg}, status=422)


    otp = payload.otp
    ip = request.remote or "unknown"

    try:
        otp_attempt_key = f"otp_attempt:{ip}:{otp}"
        attempts, _ = await get_cache(otp_attempt_key)

        if attempts is None:
            await set_cache(otp_attempt_key, 1, 60)
        elif int(attempts) >= 3:
            return web.json_response({"error": "OTP uchun juda ko'p urinish"}, status=429)
        else:
            await set_cache(otp_attempt_key, int(attempts) + 1, 60)
    except Exception as e:
        logger.error("OTP attempt kesh xatosi: %s", e)

    try:
        telegram_id, _ = await get_cache(otp)
    except Exception as e:
        logger.error("OTP kesh o'qishda xato: %s", e)
        return web.json_response({"error": "Ichki xato, qayta urinib ko'ring"}, status=500)

    if telegram_id is None:
        return web.json_response({"error": "OTP eskirgan yoki noto'g'ri"}, status=400)

    try:
        user = await User.get_or_none(telegram_id=telegram_id)
        if user is None:
            return web.json_response({"error": "Foydalanuvchi topilmadi"}, status=404)

        if not user.is_active:
            return web.json_response({"error": "Foydalanuvchi bloklangan"}, status=403)

        session = await Session.get_or_none(user_id=user.id)
        if session is None:
            return web.json_response({"error": "Sessiya topilmadi"}, status=404)
    except OperationalError as e:
        logger.error("DB xatosi: %s", e)
        return web.json_response({"error": "Ma'lumotlar bazasi xatosi"}, status=503)
    except Exception as e:
        logger.error("Kutilmagan DB xatosi: %s", e)
        return web.json_response({"error": "Ichki xato"}, status=500)

    try:
        jwt_token, _ = await get_cache(f"jwt:{telegram_id}")
        if not jwt_token:
            iat, jwt_token, exp = create_token(user.telegram_id)
            session.iat = iat
            session.exp = exp
            await session.save()
    except Exception as e:
        logger.error("JWT yaratishda xato: %s", e)
        return web.json_response({"error": "Token yaratishda xato"}, status=500)

    try:
        await delete_cache(otp, otp_attempt_key, f"jwt:{telegram_id}", f"otp_code:{telegram_id}")
    except Exception as e:
        logger.error("Kesh tozalashda xato: %s", e)

    return web.json_response({
        "t": jwt_token,
        "u": {
            "id": user.telegram_id,
            "u": user.username,
            "p": user.phone,
            "f": user.full_name,
            "l": str(session.last_login),
        },
    })


async def get_user(request: web.Request) -> web.Response:
    try:
        user = await User.get_or_none(telegram_id=request["telegram_id"])
        if user is None:
            return web.json_response({"error": "Foydalanuvchi topilmadi"}, status=404)

        session = await Session.get_or_none(user_id=user.id)
        last_login = str(session.last_login) if session else None

    except OperationalError as e:
        logger.error("DB xatosi get_user: %s", e)
        return web.json_response({"error": "Ma'lumotlar bazasi xatosi"}, status=503)
    except Exception as e:
        logger.error("get_user xatosi: %s", e)
        return web.json_response({"error": "Ichki xato"}, status=500)

    return web.json_response({
            "id": user.telegram_id,
            "u": user.username,
            "p": user.phone,
            "f": user.full_name,
            "l": last_login,
    })


async def verify(request: web.Request) -> web.Response:
    return web.Response(status=200)


# ── App ───────────────────────────────────────────────────────────

app = web.Application(
    middlewares=[
        error_middleware,
        cors_middleware,
        rate_limit_middleware,
        auth_middleware,
    ]
)

app.add_routes([
    web.get("/", health_check),
    web.post("/api/login", otp_login),
    web.get("/api/user", get_user),
    web.get("/api/verify", verify),
])


# ── DB ────────────────────────────────────────────────────────────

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
                        "ssl": ssl_ctx,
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
    await Tortoise.generate_schemas()