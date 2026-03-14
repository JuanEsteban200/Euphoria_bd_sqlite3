from django.contrib.auth.mixins import PermissionRequiredMixin, LoginRequiredMixin
from django.shortcuts import redirect
from django.http import HttpRequest


class PermissionRedirectMixin(LoginRequiredMixin, PermissionRequiredMixin):
    """
    Mixin que combina LoginRequiredMixin + PermissionRequiredMixin.
    - Usuarios anónimos → redirigidos al login.
    - Usuarios autenticados sin permiso → redirigidos a la página anterior.
    """
    request: HttpRequest  # Anotación para que el IDE reconozca self.request

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            from django.conf import settings
            return redirect(settings.LOGIN_URL)
        # Usuario autenticado pero sin permiso → página anterior
        return redirect(self.request.META.get('HTTP_REFERER', '/'))
