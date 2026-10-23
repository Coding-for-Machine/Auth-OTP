"""
JWT yaratish va tekshirish moduli.

create_token — yangi token yaratadi.
verify_token — tokenni decode qilib, bazaviy sessiya bilan solishtiradi.
"""

import time
import datetime
from typing import Optional

import jwt

from config import SECRET_KEY, JWT_ALGORITHM, TOKEN_LIFETIME_DAYS
from utils.database import User, Session


def create_token(telegram_id: int) -> tuple[int, str, int]:
    """
    Yangi JWT yaratadi.

    Returns:
        (iat, jwt_token, exp) — Unix timestamp va token.
    """
    now = datetime.datetime.now(datetime.timezone.utc)
    iat = int(now.timestamp())
    exp = iat + TOKEN_LIFETIME_DAYS * 24 * 3600

    payload = {
        "telegram_id": telegram_id,
        "iat": iat,
        "exp": exp,
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    return iat, token, exp


async def verify_token(token: str) -> Optional[dict]:
    """
    JWT tokenni tekshiradi.

    Tekshiruvlar:
        1. Token imzosi va muddati.
        2. Foydalanuvchining mavjudligi va faolligi.
        3. Sessiyaning mavjudligi.
        4. Token iat qiymati sessiya iat qiymatidan eski emasligi.
        5. Sessiya muddati tugamaganligi.
    """
    try:
        data: dict = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
        )
    except jwt.InvalidTokenError:
        return None

    telegram_id = data.get("telegram_id")
    token_iat = data.get("iat")

    # Foydalanuvchini tekshirish
    user = await User.get_or_none(telegram_id=telegram_id)
    if user is None or not user.is_active:
        return None

    # Sessiyani tekshirish
    session = await Session.get_or_none(user_id=user.id)
    if session is None:
        return None

    now_ts = int(time.time())

    # Token sessiyadagidan eski emasligini tekshirish
    if token_iat is None or token_iat < session.iat:
        return None

    # Sessiya muddati
    if session.exp <= now_ts:
        await session.delete()
        return None

    return data
