from tortoise import fields, models

class User(models.Model):
    id = fields.BigIntField(pk=True)
    username = fields.CharField(max_length=150, unique=True, null=True)
    telegram_id = fields.BigIntField(unique=True, db_index=True)
    phone = fields.CharField(max_length=20, null=True, unique=True)
    full_name = fields.CharField(max_length=500, null=True)
    is_active = fields.BooleanField(default=True)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "users"


class Session(models.Model):
    id = fields.BigIntField(pk=True)
    # Bitta qurilma cheklovi uchun OneToOneField shart!
    user = fields.OneToOneField("models.User", related_name="session", on_delete=fields.CASCADE)
    
    # BU KALIT HAM JWT REVERSE UCHUN, HAM TOTP KEY (2FA) VAZIFASINI BAJARADI:
    secret_key = fields.CharField(max_length=150, unique=True, db_index=True)
    
    iat = fields.BigIntField(help_text="Token yaratilgan vaqt (Unix Timestamp)")
    exp = fields.BigIntField(help_text="Token tugash vaqti (Unix Timestamp)")
    
    created_at = fields.DatetimeField(auto_now_add=True)
    last_login = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "sessions"
