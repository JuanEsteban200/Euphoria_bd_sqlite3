"""
middleware/security.py
Middleware de seguridad adicional para Euphoria:
 - Limita intentos de login fallidos por IP (rate limiting básico con caché de Django).
 - Añade headers de seguridad en cada respuesta.
"""
import logging
from django.core.cache import cache
from django.http import HttpResponseForbidden
from django.conf import settings

logger = logging.getLogger(__name__)

# Límite de intentos fallidos de login antes de bloquear (por IP)
LOGIN_FAIL_LIMIT = getattr(settings, 'LOGIN_FAIL_LIMIT', 10)
# Tiempo de bloqueo en segundos (5 minutos)
LOGIN_BLOCK_SECONDS = getattr(settings, 'LOGIN_BLOCK_SECONDS', 300)


class LoginRateLimitMiddleware:
    """
    Bloquea una IP que falla el login más de LOGIN_FAIL_LIMIT veces
    en los últimos LOGIN_BLOCK_SECONDS segundos.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Solo aplica a peticiones POST al endpoint de login
        if request.method == 'POST' and self._es_login(request):
            ip = self._get_ip(request)
            cache_key = f'login_fail_{ip}'
            intentos = cache.get(cache_key, 0)

            if intentos >= LOGIN_FAIL_LIMIT:
                logger.warning("IP bloqueada por demasiados intentos fallidos: %s", ip)
                return HttpResponseForbidden(
                    "Demasiados intentos fallidos. Por favor espera 5 minutos antes de intentar de nuevo."
                )

        response = self.get_response(request)

        # Registrar login fallido (si la respuesta redirige a login o devuelve 200 con error)
        if request.method == 'POST' and self._es_login(request):
            if not request.user.is_authenticated:
                ip = self._get_ip(request)
                cache_key = f'login_fail_{ip}'
                intentos = cache.get(cache_key, 0)
                cache.set(cache_key, intentos + 1, LOGIN_BLOCK_SECONDS)

        return response

    def _es_login(self, request):
        """Detecta si la petición es al endpoint de login."""
        path = request.path.rstrip('/')
        login_paths = [
            '/accounts/login',
            '/login',
            '/customlogin/login',
            '/account/login',
        ]
        return any(path.endswith(p) for p in login_paths)

    def _get_ip(self, request):
        """Obtiene la IP real del cliente (considera proxies)."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '0.0.0.0')


class SecurityHeadersMiddleware:
    """
    Agrega headers de seguridad adicionales a todas las respuestas.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Previene que el navegador ejecute scripts en PDFs / respuestas desconocidas
        if 'Content-Type' not in response:
            response['X-Content-Type-Options'] = 'nosniff'

        # Referrer Policy: no enviar el URL completo a sitios externos
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        # Permisos del navegador: restringe acceso a cámara, micrófono, etc.
        response['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'

        return response

