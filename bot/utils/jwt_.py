"""
JWT yaratish va tekshirish moduli.

create_token  — yangi token yaratadi.
verify_token  — tokenni decode qilib, bazaviy sessiya bilan solishtiradi.
"""

import time
import datetime
from typing import Optional

import jwt
from decouple import config

from utils.database import User, Session

SECRET_KEY: str = config("SECRET_KEY")
ALGORITHM = "HS256"
TOKEN_LIFETIME_DAYS = 365


def create_token(telegram_id: int) -> tuple[int, str, int]:
    """
    Yangi JWT yaratadi.

    Args:
        telegram_id: Telegram foydalanuvchi ID raqami.

    Returns:
        (iat, jwt_token, exp) — Unix timestamp (int) va token (str).
    """
    now = datetime.datetime.now(datetime.timezone.utc)
    iat = int(now.timestamp())
    exp = iat + TOKEN_LIFETIME_DAYS * 24 * 3600

    payload = {
        "telegram_id": telegram_id,
        "iat": iat,
        "exp": exp,
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return iat, token, exp


async def verify_token(token: str) -> Optional[dict]:
    """
    JWT tokenni tekshiradi.

    Tekshiruv bosqichlari:
        1. Tokenni decode qiladi (imzo + exp).
        2. Foydalanuvchi bazada mavjud va faolligini tekshiradi.
        3. Sessiya mavjudligini tekshiradi.
        4. Token ``iat`` bazaviy ``iat`` dan kichik emasligini tekshiradi.
        5. Sessiya ``exp`` vaqti hali o'tmaganini tekshiradi.

    Args:
        token: JWT token qatori.

    Returns:
        Payload dict yoki None (muvaffaqiyatsiz tekshiruv).
    """
    try:
        data: dict = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

    telegram_id: Optional[int] = data.get("telegram_id")
    token_iat: Optional[int] = data.get("iat")
    token_exp: Optional[int] = data.get("exp")

    # 1. Foydalanuvchini tekshirish
    user = await User.get_or_none(telegram_id=telegram_id)
    if user is None or not user.is_active:
        return None

    # 2. Sessiyani tekshirish
    session = await Session.get_or_none(user_id=user.id)
    if session is None:
        return None

    now_ts = int(time.time())

    # 3. Token eski token emasmi (iat solishtirish)
    if token_iat is not None and token_iat < session.iat:
        return None

    # 4. Token muddati
    if token_exp is not None and token_exp < now_ts:
        return None

    # 5. Bazadagi sessiya muddati
    if session.exp < now_ts:
        await session.delete()
        return None

    return data