from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps


def role_required(allowed_roles):
    """
    Decorador para verificar que el usuario tenga uno de los roles permitidos

    Uso:
        @role_required(['ADMIN', 'VENDEDOR'])
        def mi_vista(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            try:
                user_role = request.user.role

                if not user_role.is_active:
                    messages.error(request, "Tu cuenta está inactiva. Contacta al administrador.")
                    return redirect('index')

                if user_role.role in allowed_roles:
                    return view_func(request, *args, **kwargs)
                else:
                    messages.error(request, "No tienes permisos para acceder a esta página.")
                    return redirect('index')
            except AttributeError:
                messages.error(request, "No tienes un rol asignado. Contacta al administrador.")
                return redirect('index')

        return _wrapped_view
    return decorator


def admin_required(view_func):
    """
    Decorador para requerir rol de Administrador

    Uso:
        @admin_required
        def mi_vista_admin(request):
            ...
    """
    return role_required(['ADMIN'])(view_func)


def vendedor_required(view_func):
    """
    Decorador para requerir rol de Vendedor

    Uso:
        @vendedor_required
        def mi_vista_vendedor(request):
            ...
    """
    return role_required(['VENDEDOR'])(view_func)


def cliente_required(view_func):
    """
    Decorador para requerir rol de Cliente

    Uso:
        @cliente_required
        def mi_vista_cliente(request):
            ...
    """
    return role_required(['CLIENTE'])(view_func)


def admin_or_vendedor_required(view_func):
    """
    Decorador para requerir rol de Administrador o Vendedor

    Uso:
        @admin_or_vendedor_required
        def mi_vista(request):
            ...
    """
    return role_required(['ADMIN', 'VENDEDOR'])(view_func)

