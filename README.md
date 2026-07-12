# Auth-Service

![My Image](docs-image/image.png)
## Terminal orqali ishga tushirish

1. Virtual environment yaratish:
```bash
python3 -m venv  myenv
```
2. Virtual environmentni aktivlashtirish (Linux):
```bash
source myenv/bin/activate
```
3. Serverni ishga tushirish:
```bash
python3 bot/main.py
```

## Docker bilan ishlatish

1. Docker image yaratish:

```bash
docker build -t my-auth-server .
```

2. Docker image-ni run qilish:
```bash
docker run -it --name my-auth-server-container -p 8080:8080 my-auth-server
```

.env file yarating
```bash
# Telegram bot token
TOKEN=83VQ5WyqeLgA0mxtZ4jai0

# JWT / Secret key
SECRET_KEY=a-sits-long

# PostgreSQL
DB_HOST=ep-wintr.gwc.azure.neon.tech
BD_USER=neo_owner
DB_PASSWORD=mKtBk3aU
DB_DATABASE=db
```
## --Bot uchin foydalaning--
```bash
❤️‍🔥 💸 💯 🔥 🐳 🍉 🚀 😎 🫡 🫠
🫶 🫰 🫢 🫣 🫡 🫨 🦄 🦊 🐼 🐧
🌌 🌃 🌠 🪐 🌈 🌊 🌋 🌴 🌵 🌻
🍔 🍟 🌭 🍕 🍫 🍩 🍭 🍹 🍷 🥂
🥳 🤩 😍 🥰 😂 🤯 🤬 🤡 👻 💀
🤖 👾 🎃 🐉 🦖 🐲 🦕 🐢 🐙 🦑
⚡️ 🌟 ✨ 💫 🎇 🎆 🪄 🎉 🎊 🎀
🏆 🎯 🎮 🎲 🎰 🎪 🎭 🎨 🎼 🎤
🎧 🎹 🥁 🎺 🎻 🎷 🪕 🛸 🚁 🚂
🚗 🏍 🚤 ✈️ 🚀 🚢 🛶 ⛵️ 🚲 🛴
```
# Contest Platform — Complete Microservices Architecture

> **Main Platform + Auth OTP Microservice + Piston API v2**
> 
> Production-grade distributed system with multiple independent services

---

## 🏗️ System Architecture Overview

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        CLIENT (Web/Mobile/CLI)                          │
└──────────────────────────┬───────────────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ↓                  ↓                  ↓
┌──────────────────┐ ┌──────────────────┐ ┌──────────────┐
│  Frontend        │ │  Auth-OTP        │ │   Telegram   │
│  (Go Fiber)      │ │  Microservice    │ │   Bot API    │
│  Port: 3000      │ │  Port: 8080      │ │              │
└────────┬─────────┘ └────────┬─────────┘ └──────┬───────┘
         │                    │                   │
         │            ┌───────┴───────┐           │
         │            │               │           │
         ↓            ↓               ↓           ↓
    ┌─────────────────────────────────────────────────┐
    │        Main Contest API (Django Bolt)          │
    │              Port: 8000                        │
    │     /api/v1/* (All business logic)            │
    └─────────────────────────────────────────────────┘
         │                    │                  │
         ↓                    ↓                  ↓
    ┌──────────┐         ┌──────────┐      ┌──────────┐
    │PostgreSQL│         │  Redis   │      │  MinIO   │
    │ (8000)   │         │  (6379)  │      │  (9000)  │
    └──────────┘         └──────────┘      └──────────┘
         ↓
    ┌──────────────────────────────┐
    │   Piston Sandbox API v2      │
    │       Port: 2000             │
    │   (Code Execution Engine)    │
    └──────────────────────────────┘
```

---

## 🔐 Auth-OTP Microservice (@Coding-for-Machine/auth-otp)

### Architecture

```python
┌─────────────────────────────────────────────────────────────┐
│ Auth-OTP Service (Python - FastAPI + Aiogram)             │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─── Telegram Bot Layer (aiogram) ───┐                  │
│  │ • /start        → Contact register │                  │
│  │ • /login        → OTP request      │                  │
│  │ • contact_handler → User creation  │                  │
│  └────────────────────────────────────┘                  │
│           ↓                    ↓                          │
│  ┌─── OTP Session Manager ───────────────────────────┐   │
│  │ • create_or_get_session()                         │   │
│  │ • TOTP (Time-based OTP) generation               │   │
│  │ • JWT token creation                             │   │
│  │ • Cache management (Redis)                       │   │
│  └──────────────────────────────────────────────────┘   │
│           ↓                    ↓                          │
│  ┌─── API Routes (FastAPI) ──────────────────────────┐   │
│  │ POST /send-otp       → Generate & cache OTP      │   │
│  │ POST /verify-otp     → Verify & return JWT       │   │
│  │ GET  /verify         → Validate JWT token        │   │
│  │ POST /refresh-token  → Generate new JWT          │   │
│  └──────────────────────────────────────────────────┘   │
│           ↓                    ↓                          │
│  ┌─── Database & Cache ──────────────────────────────┐   │
│  │ • Tortoise ORM (PostgreSQL)                       │   │
│  │   └─ User, Session models                         │   │
│  │ • Redis (Cache Layer)                             │   │
│  │   └─ OTP codes, JWT tokens                        │   │
│  └──────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### File Structure

```
auth-otp/
├── bot/
│   ├── main.py                    # ⭐ Entry point (Telegram + API server)
│   ├── api.py                     # FastAPI app setup
│   ├── handlers.py                # API route handlers
│   ├── utils/
│   │   ├── database.py            # Tortoise ORM models (User, Session)
│   │   ├── cache.py               # Redis operations
│   │   ├── otp_session.py         # ⭐ OTP/JWT generation
│   │   └── jwt_.py                # JWT token creation
│   └── config/
│       └── settings.py            # Environment config
├── requirements.txt               # Dependencies
├── Dockerfile                     # Container build
├── docker-compose.yml             # Local development
└── .env                          # Configuration
```

### OTP Session Management (bot/utils/otp_session.py)

```python
"""
OTP Session Lifecycle:

1. User sends /start or /login via Telegram
2. create_or_get_session(telegram_id) called
3. Generate or retrieve User from database
4. Check Redis cache for existing OTP (within 60s)
   - If exists & valid: return cached (is_cached=True)
   - If expired: generate new
5. Create Session in PostgreSQL (stores JWT, OTP secret)
6. Generate TOTP (Time-based OTP) using pyotp
7. Cache OTP + JWT in Redis (TTL: 70s)
8. Return (user, otp_code, jwt_token, is_cached)
"""

async def create_or_get_session(
    telegram_id: int,
) -> tuple[Optional[User], Optional[str], Optional[str], bool]:
    
    # 1. Get user from database
    user = await User.get_or_none(telegram_id=telegram_id)
    if not user:
        logger.warning("User not found [telegram_id=%s]", telegram_id)
        return None, None, None, False
    
    # 2. Check Redis for cached OTP
    try:
        cached_otp, _ = await get_cache(f"otp_code:{telegram_id}")
        cached_token, _ = await get_cache(f"jwt:{telegram_id}")
        if cached_otp:
            return user, cached_otp, cached_token, True  # ← Return cached!
    except Exception as e:
        logger.error("Cache read error: %s", e)
    
    # 3. Get or create session in DB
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
    
    # 4. Generate TOTP (Time-based One-Time Password)
    totp = pyotp.TOTP(secret, interval=60)  # 60-second validity
    otp_code: str = totp.now()
    
    # 5. Cache in Redis
    await set_cache(otp_code, str(telegram_id), cache_time=60)
    await set_cache(f"jwt:{telegram_id}", jwt_token, cache_time=70)
    await set_cache(f"otp_code:{telegram_id}", otp_code, cache_time=70)
    
    return user, otp_code, jwt_token, False  # ← Fresh OTP generated
```

### API Routes (bot/handlers.py)

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Auth-OTP Microservice")

class SendOTPRequest(BaseModel):
    phone: str

class VerifyOTPRequest(BaseModel):
    phone: str
    otp_code: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 1. Send OTP (Microservice API)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.post("/api/v1/auth/send-otp/")
async def send_otp(request: SendOTPRequest):
    """
    Generate and send OTP to user
    
    Request:
    {
        "phone": "+998901234567"
    }
    
    Response (200):
    {
        "message": "OTP sent",
        "expires_in": 60,
        "otp_code": "123456"  # For testing/dev only
    }
    
    ⚠️ In production, remove otp_code from response!
    """
    user = await User.get_or_none(phone=request.phone)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user, otp_code, jwt_token, is_cached = await create_or_get_session(
        user.telegram_id
    )
    
    if is_cached:
        return {
            "message": "OTP still valid from previous request",
            "expires_in": 60
        }
    
    return {
        "message": "OTP sent",
        "expires_in": 60,
        "otp_code": otp_code  # Remove in production
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 2. Verify OTP (Microservice API)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.post("/api/v1/auth/verify-otp/")
async def verify_otp(request: VerifyOTPRequest):
    """
    Verify OTP and return JWT token
    
    Request:
    {
        "phone": "+998901234567",
        "otp_code": "123456"
    }
    
    Response (200):
    {
        "access_token": "eyJ0eXAiOiJKV1Q...",
        "refresh_token": "eyJ0eXAiOiJKV1Q...",
        "token_type": "Bearer",
        "expires_in": 900,
        "user": {
            "telegram_id": 123456789,
            "username": "user123",
            "phone": "+998901234567",
            "full_name": "John Doe"
        }
    }
    
    ❌ Error (400):
    {
        "error": "Invalid OTP",
        "message": "OTP code is incorrect or expired"
    }
    """
    # Find user
    user = await User.get_or_none(phone=request.phone)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get cached OTP
    cached_otp, _ = await get_cache(f"otp_code:{user.telegram_id}")
    
    if cached_otp != request.otp_code:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    
    # Get JWT from cache
    jwt_token, _ = await get_cache(f"jwt:{user.telegram_id}")
    
    # Clear OTP from cache (one-time use)
    await cache.delete(f"otp_code:{user.telegram_id}")
    
    return {
        "access_token": jwt_token,
        "token_type": "Bearer",
        "expires_in": 900,
        "user": {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "phone": user.phone,
            "full_name": user.full_name
        }
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 3. Verify Token (JWT validation)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/api/v1/auth/verify/")
async def verify_token(authorization: str = Header(None)):
    """
    Verify JWT token validity
    
    Request Header:
    Authorization: Bearer eyJ0eXAiOiJKV1Q...
    
    Response (200):
    {
        "valid": true,
        "telegram_id": 123456789,
        "exp": 1620000000
    }
    
    Response (401):
    {
        "error": "Invalid token"
    }
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid token format")
    
    token = authorization.split(" ")[1]
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return {
            "valid": True,
            "telegram_id": payload.get("telegram_id"),
            "exp": payload.get("exp")
        }
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 4. Health Check
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@app.get("/health/")
async def health_check():
    """Service health check endpoint"""
    return {
        "status": "healthy",
        "service": "auth-otp",
        "version": "1.0.0"
    }
```

### Telegram Bot Handlers (bot/main.py)

```python
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# /start command: Registration flow
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dp.message(Command("start"))
async def start_handler(message: Message) -> None:
    """
    /start command - Request user's phone number for registration
    
    Flow:
    1. Show keyboard with "Send Phone" button
    2. Wait for user to click button or send contact
    """
    await message.answer(
        "👋 Salom! Ro'yxatdan o'tish uchun telefon raqamingizni yuboring 👇",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[
                KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)
            ]],
            resize_keyboard=True,
            one_time_keyboard=True,
        ),
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Contact Handler: Create user + generate OTP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dp.message(lambda m: m.contact is not None)
async def contact_handler(message: Message) -> None:
    """
    Handle contact submission
    
    Logic:
    1. Extract phone, name, username
    2. Create or update User in database
    3. Generate OTP via create_or_get_session()
    4. Send OTP to user
    """
    telegram_id = message.from_user.id
    phone = message.contact.phone_number
    username = message.from_user.username or f"user{telegram_id}"
    full_name = (
        f"{message.contact.first_name or ''} {message.contact.last_name or ''}".strip()
    )
    
    # Create or update user
    user, created = await User.get_or_create(
        telegram_id=telegram_id,
        defaults={
            "phone": phone,
            "full_name": full_name,
            "username": username
        },
    )
    
    if not created:
        # User already exists - just update info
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
    
    # Generate OTP for new user
    user, otp_code, _, is_cached = await create_or_get_session(telegram_id)
    
    await message.answer("🎉", reply_markup=ReplyKeyboardRemove())
    
    if is_cached:
        await message.answer(
            "⚠️ Sizning OTP kodingiz o'zgarmagan.\n"
            "⏳ Iltimos, avval yuborilgan kodni ishlating.",
            parse_mode=ParseMode.HTML,
        )
    else:
        await message.answer(
            f"✅ Salom, <b>{message.from_user.first_name}</b>!\n\n"
            f"🔑 Sizning OTP kodingiz: <code>{otp_code}</code>\n\n"
            "⏳ Kod <b>1 daqiqa</b> ichida amal qiladi.\n"
            "❗ Iltimos, bu kodni <b>hech kimga</b> ko'rsatmang.",
            parse_mode=ParseMode.HTML,
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# /login command: Send OTP to existing user
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dp.message(Command("login"))
async def login_handler(message: Message) -> None:
    """
    /login command - Send OTP to user
    
    Logic:
    1. Check if user exists
    2. Generate OTP
    3. Send to user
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
        await message.answer(
            "⚠️ Sizning OTP kodingiz o'zgarmagan.\n"
            "⏳ Iltimos, avval yuborilgan kodni ishlating.",
            parse_mode=ParseMode.HTML,
        )
    else:
        await message.answer("💯")
        await message.answer(
            f"✅ Salom, <b>{message.from_user.first_name}</b>!\n\n"
            f"🔑 Sizning OTP kodingiz: <code>{otp_code}</code>\n\n"
            "⏳ Kod <b>1 daqiqa</b> ichida amal qiladi.",
            parse_mode=ParseMode.HTML,
        )
```

### Database Models (bot/utils/database.py)

```python
from tortoise import fields, Model

class User(Model):
    """User model stored in PostgreSQL"""
    id = fields.IntField(pk=True)
    
    # Authentication
    telegram_id = fields.BigIntField(unique=True, db_index=True)
    phone = fields.CharField(max_length=20, unique=True)
    username = fields.CharField(max_length=150, unique=True)
    full_name = fields.CharField(max_length=255, null=True)
    
    # Timestamps
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    
    # Status
    is_active = fields.BooleanField(default=True)
    
    class Meta:
        table = "users"


class Session(Model):
    """OTP Session model - stores JWT + OTP secret"""
    id = fields.IntField(pk=True)
    
    user = fields.ForeignKeyField("models.User", related_name="sessions")
    
    # TOTP Secret (base32 encoded)
    secret_key = fields.CharField(max_length=32)
    
    # JWT Token
    jwt_token = fields.TextField()
    
    # JWT timestamps
    iat = fields.IntField()  # Issued At
    exp = fields.IntField()  # Expiration
    
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    
    class Meta:
        table = "sessions"
```


## 📊 Service Communication Flow (Complete)

```
┌─────────────────────────────────────────────────────────────────────┐
│ Frontend (Web/Mobile)                                               │
└────────────────────────────┬────────────────────────────────────────┘
                             │
              ┌──────────────┴──────────────┐
              ↓                             ↓
        ┌──────────────┐           ┌──────────────┐
        │ Send OTP     │           │ Verify OTP   │
        │ Request      │           │ Request      │
        └──────┬───────┘           └──────┬───────┘
               │                         │
               ↓                         ↓
        ┌─────────────────────────────────────────────┐
        │ Contest API (Django)                        │
        │ /api/v1/auth/send-otp/                    │
        │ /api/v1/auth/verify-otp/                  │
        └─────────────┬───────────────────────────────┘
                      │
                      ↓
        ┌─────────────────────────────────────────────┐
        │ Auth-OTP Microservice                       │
        │ POST /api/v1/auth/send-otp/                │
        │ POST /api/v1/auth/verify-otp/              │
        │ GET  /api/v1/auth/verify/                  │
        └─────────────┬───────────────────────────────┘
                      │
        ┌─────────────┼─────────────┐
        ↓             ↓             ↓
    PostgreSQL    Redis       Telegram Bot
    (User/Session) (Cache)     (OTP Channel)
```

---

**Last Updated:** July 12, 2026  
**Version:** v2.5.0  
**Status:** Production Ready  
**Services:** 6 (Auth-OTP, Django API, Frontend, Piston, PostgreSQL, Redis)



