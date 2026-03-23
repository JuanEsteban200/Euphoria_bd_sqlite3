from .base import *
import os

DEBUG = False

# WhiteNoise (modo NO estricto para evitar 500)
STATICFILES_STORAGE = "whitenoise.storage.CompressedStaticFilesStorage"

# ========== CONFIGURACIÓN DE ARCHIVOS MEDIA Y STATIC ==========
# Archivos multimedia (imágenes subidas por usuarios)
MEDIA_URL = '/media/'
MEDIA_ROOT = '/app/media'

# Archivos estáticos (CSS, JS, etc.)
STATIC_URL = '/static/'
STATIC_ROOT = '/app/staticfiles'

# Hosts permitidos
ALLOWED_HOSTS = [
    "euphoria.artisandev.site",
    "www.euphoria.artisandev.site",

]

# Seguridad
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "1") == "1"

# CSRF
CSRF_TRUSTED_ORIGINS = [
    "https://euphoria.artisandev.site",
    "https://www.euphoria.artisandev.site"
]

# HSTS
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv("SECURE_HSTS_INCLUDE_SUBDOMAINS", "0") == "1"
SECURE_HSTS_PRELOAD = os.getenv("SECURE_HSTS_PRELOAD", "0") == "1"

RECAPTCHA_SITE_KEY = os.getenv("RECAPTCHA_SITE_KEY")
RECAPTCHA_SECRET_KEY = os.getenv("RECAPTCHA_SECRET_KEY")