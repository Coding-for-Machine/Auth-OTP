
import logging
from typing import Optional

import pyotp

from utils.cache import get_cache, set_cache
from utils.database import User, Session
from utils.jwt_ import create_token

logger = logging.getLogger(__name__)

OTP_INTERVAL = 60
OTP_CACHE_TTL = OTP_INTERVAL + 10
JWT_CACHE_TTL = OTP_CACHE_TTL + 10


async def create_or_get_session(
    telegram_id: int,
) -> tuple[Optional[User], Optional[str], Optional[str], bool]:
    try:
        user = await User.get_or_none(telegram_id=telegram_id)
    except Exception as e:
        logger.error("DB xatosi user olishda [telegram_id=%s]: %s", telegram_id, e)
        return None, None, None, False

    if user is None:
        logger.warning("User topilmadi [telegram_id=%s]", telegram_id)
        return None, None, None, False

    # Keshda OTP bormi?
    try:
        cached_otp, _ = await get_cache(f"otp_code:{telegram_id}")
        cached_token, _ = await get_cache(f"jwt:{telegram_id}")
        if cached_otp:
            return user, cached_otp, cached_token, True
    except Exception as e:
        logger.error("Kesh o'qishda xato [telegram_id=%s]: %s", telegram_id, e)
        # Kesh ishlamasa ham davom etamiz

    # Yangi OTP va JWT yaratish
    try:
        session = await Session.get_or_none(user_id=user.id)

        if session is None:
            secret = pyotp.random_base32()
            iat, jwt_token, exp = create_token(telegram_id=telegram_id)
            session = await Session.create(
                user_id=user.id,
                secret_key=secret,
                iat=iat,
                exp=exp,
                jwt_token=jwt_token,
            )
        else:
            secret = session.secret_key
            iat, jwt_token, exp = create_token(telegram_id=telegram_id)
            session.iat = iat
            session.exp = exp
            await session.save()

    except Exception as e:
        logger.error("Sessiya yaratishda xato [telegram_id=%s]: %s", telegram_id, e)
        return None, None, None, False

    try:
        totp = pyotp.TOTP(secret, interval=OTP_INTERVAL)
        otp_code: str = totp.now()

        await set_cache(otp_code, str(telegram_id), cache_time=OTP_INTERVAL)
        await set_cache(f"jwt:{telegram_id}", jwt_token, cache_time=JWT_CACHE_TTL)
        await set_cache(f"otp_code:{telegram_id}", otp_code, cache_time=OTP_CACHE_TTL)
    except Exception as e:
        logger.error("Keshga yozishda xato [telegram_id=%s]: %s", telegram_id, e)
        # Kesh xatosi — token hali ham qaytaramiz, faqat log qilamiz

    return user, otp_code, jwt_token, False

# """
# OTP sessiya menejeri.

# create_or_get_session — mavjud yoki yangi OTP + JWT sessiyasini qaytaradi.
# """

# import time
# import logging
# from typing import Optional

# import pyotp

# from utils.cache import get_cache, set_cache
# from utils.database import User, Session
# from utils.jwt_ import create_token

# logger = logging.getLogger(__name__)

# # TOTP kodi amal qilish muddati (sekund)
# OTP_INTERVAL = 60
# # Kesh TTL — OTP muddatidan biroz uzunroq
# OTP_CACHE_TTL = OTP_INTERVAL + 10
# JWT_CACHE_TTL = OTP_CACHE_TTL + 10


# async def create_or_get_session(
#     telegram_id: int,
# ) -> tuple[Optional[User], Optional[str], Optional[str], bool]:
#     user = await User.get_or_none(telegram_id=telegram_id)
#     if user is None:
#         logger.warning("create_or_get_session: user not found telegram_id=%s", telegram_id)
#         return None, None, None, False

#     # --- Keshda hali amal qiluvchi OTP bormi? ---
#     cached_token, expire_at = await get_cache(f"jwt:{telegram_id}")
#     cached_otp, otp_expire = await get_cache(f"otp_code:{telegram_id}")
#     if cached_otp and otp_expire and otp_expire > time.time():
#         return user, cached_otp, cached_token, True

#     # --- Yangi OTP va JWT yaratish ---
#     session = await Session.get_or_none(user_id=user.id)

#     if session is None:
#         # Birinchi marta: yangi secret va sessiya
#         secret = pyotp.random_base32()
#         iat, jwt_token, exp = create_token(telegram_id=telegram_id)
#         session = await Session.create(
#             user_id=user.id,
#             secret_key=secret,
#             iat=iat,
#             exp=exp,
#             jwt_token=jwt_token,
#         )
#     else:
#         # Mavjud sessiyadan secret olib, yangi JWT + OTP hosil qilish
#         secret = session.secret_key
#         iat, jwt_token, exp = create_token(telegram_id=telegram_id)
#         session.iat = iat
#         session.exp = exp
#         await session.save()

#     totp = pyotp.TOTP(secret, interval=OTP_INTERVAL)
#     otp_code: str = totp.now()

#     # OTP → telegram_id (API tamonidan tekshiriladi)
#     await set_cache(otp_code, telegram_id, cache_time=OTP_INTERVAL)
#     # telegram_id → jwt_token (tez olish uchun)
#     await set_cache(f"jwt:{telegram_id}", jwt_token, cache_time=JWT_CACHE_TTL)
#     # telegram_id → otp_code (takroriy so'rovni aniqlash uchun)
#     await set_cache(f"otp_code:{telegram_id}", otp_code, cache_time=OTP_CACHE_TTL)

#     return user, otp_code, jwt_token, False