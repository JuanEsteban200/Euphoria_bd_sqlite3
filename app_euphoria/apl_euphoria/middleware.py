from django.http import HttpResponseForbidden
from django.shortcuts import redirect


class GestionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path or ''
        # Ajusta el prefijo según tus URLs reales
        if path.startswith('/gestion/'):
            user = getattr(request, 'user', None)
            allowed = (
                user
                and user.is_authenticated
                and (
                    user.is_superuser
                    or user.is_staff
                    or (
                        hasattr(user, 'userrole')
                        and getattr(user.userrole, 'role', None) in ('ADMIN', 'VENDEDOR')
                    )
                )
            )
            if not allowed:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return HttpResponseForbidden('Acceso denegado')
                return redirect('index')  # o reverse('login') según tus urls
        return self.get_response(request)