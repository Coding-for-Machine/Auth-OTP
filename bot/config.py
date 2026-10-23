
from decouple import config

# Telegram
TOKEN = config("TOKEN")

# API
API_HOST = config("API_HOST", default="0.0.0.0")
API_PORT = config("API_PORT", cast=int, default=8080)

# Database
DB_HOST = config("DB_HOST")
DB_PORT = config("DB_PORT", cast=int, default=5432)
DB_USER = config("DB_USER")
DB_PASSWORD = config("DB_PASSWORD")
DB_DATABASE = config("DB_DATABASE")
DB_SSL = config("DB_SSL", cast=bool, default=False)

# CORS
CORS_ALLOW_ORIGINS = config("CORS_ALLOW_ORIGINS", default="*")
CORS_ALLOW_METHODS = config(
    "CORS_ALLOW_METHODS",
    default="GET,POST,OPTIONS",
)
CORS_ALLOW_HEADERS = config(
    "CORS_ALLOW_HEADERS",
    default="Content-Type,Authorization",
)
CORS_MAX_AGE = config("CORS_MAX_AGE", cast=int, default=600)

# Rate limit
RATE_LIMIT_REQUESTS = config(
    "RATE_LIMIT_REQUESTS", cast=int, default=5
)
RATE_LIMIT_WINDOW = config(
    "RATE_LIMIT_WINDOW", cast=int, default=10
)

# OTP
OTP_TTL = config("OTP_TTL", cast=int, default=60)
OTP_MAX_ATTEMPTS = config(
    "OTP_MAX_ATTEMPTS", cast=int, default=3
)
OTP_ATTEMPT_WINDOW = config(
    "OTP_ATTEMPT_WINDOW", cast=int, default=60
)

# Application
LOG_LEVEL = config("LOG_LEVEL", default="INFO")
DROP_PENDING_UPDATES = config(
    "DROP_PENDING_UPDATES", cast=bool, default=True
)



SECRET_KEY = config("SECRET_KEY")
JWT_ALGORITHM = config("JWT_ALGORITHM", default="HS256")
TOKEN_LIFETIME_DAYS = config(
    "TOKEN_LIFETIME_DAYS",
    default=365,
    cast=int,
)

REDIS_HOST = config("REDIS_HOST", default="redis_server")
REDIS_PORT = config("REDIS_PORT", default=6379, cast=int)
REDIS_PASSWORD = config("REDIS_PASSWORD", default=None)
REDIS_SOCKET_CONNECT_TIMEOUT = config(
    "REDIS_SOCKET_CONNECT_TIMEOUT", default=5, cast=int
)
REDIS_SOCKET_TIMEOUT = config(
    "REDIS_SOCKET_TIMEOUT", default=5, cast=int
)
