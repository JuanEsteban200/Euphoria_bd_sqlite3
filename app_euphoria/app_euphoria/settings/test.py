from .base import *

# ============================================================
# TEST SETTINGS
# ============================================================

# En tests usamos SQLite en memoria para no depender del servicio MySQL (host 'db').
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

