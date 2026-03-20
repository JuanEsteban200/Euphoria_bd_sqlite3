from .base import *

DEBUG = False

# WhiteNoise: no fallar si faltan .map u otros archivos referenciados
WHITENOISE_MANIFEST_STRICT = False

# Seguridad: nada de '*'
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "").split(",")

# Seguridad para producción
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "1") == "1"

# CSRF con dominio
CSRF_TRUSTED_ORIGINS = os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",")

# HSTS (opcional pero recomendado)
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv("SECURE_HSTS_INCLUDE_SUBDOMAINS", "0") == "1"
SECURE_HSTS_PRELOAD = os.getenv("SECURE_HSTS_PRELOAD", "0") == "1"
