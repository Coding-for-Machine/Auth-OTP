FROM python:3.12.8-alpine3.20

# Python paketlarini toza va tez ishlashi uchun sozlamalar
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# 🌟 ENGMUHIM QADAM: asyncpg va C paketlarini yig'ish uchun Alpine tizimiga dependensiyalarni qo'shish
RUN apk add --no-cache --virtual .build-deps gcc musl-dev postgresql-dev \
    && apk add --no-cache libpq

COPY requirements.txt requirements.txt

# Pip yangilanadi va talablar o'rnatiladi
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

# Kompilyatsiyadan keyin ortiqcha build paketlarni o'chirib, konteyner hajmini kichraytiramiz
RUN apk del .build-deps

COPY . .

EXPOSE 8080

CMD ["python", "bot/main.py"]