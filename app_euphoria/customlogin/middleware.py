from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages


class RoleRedirectMiddleware:
    """
    Middleware para redirigir usuarios según su rol al acceder a ciertas rutas
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        return response


class InactiveUserMiddleware:
    """
    Middleware para prevenir que usuarios inactivos accedan al sistema
    """
    def __init__(self, get_response):
        self.get_response = get_response
        # URLs que no requieren verificación de rol activo
        self.exempt_urls = [
            reverse('customlogin:login'),
            reverse('customlogin:logout'),
            reverse('customlogin:registro'),
            '/admin/',
            '/static/',
            '/media/',
        ]

    def __call__(self, request):
        # Verificar si la URL está exenta
        if any(request.path.startswith(url) for url in self.exempt_urls):
            return self.get_response(request)

        # Verificar si el usuario está autenticado
        if request.user.is_authenticated:
            try:
                user_role = request.user.role

                # Si el rol está inactivo, cerrar sesión y redirigir
                if not user_role.is_active and not request.user.is_superuser:
                    messages.error(request, "Tu cuenta ha sido desactivada. Contacta al administrador.")
                    from django.contrib.auth import logout
                    logout(request)
                    return redirect('customlogin:login')
            except AttributeError:
                # El usuario no tiene rol asignado, permitir acceso pero mostrar advertencia
                if not request.user.is_superuser:
                    messages.warning(request, "No tienes un rol asignado. Algunas funciones pueden no estar disponibles.")

        response = self.get_response(request)
        return response

