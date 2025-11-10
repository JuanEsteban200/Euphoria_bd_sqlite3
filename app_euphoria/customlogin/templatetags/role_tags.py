from django import template
from customlogin.models import UserRole

register = template.Library()


@register.filter(name='has_role')
def has_role(user, role):
    """
    Verifica si un usuario tiene un rol específico

    Uso en template:
        {% if request.user|has_role:"ADMIN" %}
            <!-- Contenido solo para admins -->
        {% endif %}
    """
    try:
        return user.role.role == role
    except AttributeError:
        return False


@register.filter(name='is_admin')
def is_admin(user):
    """
    Verifica si un usuario es administrador

    Uso en template:
        {% if request.user|is_admin %}
            <!-- Contenido solo para admins -->
        {% endif %}
    """
    try:
        return user.role.is_admin()
    except AttributeError:
        return False


@register.filter(name='is_vendedor')
def is_vendedor(user):
    """
    Verifica si un usuario es vendedor

    Uso en template:
        {% if request.user|is_vendedor %}
            <!-- Contenido solo para vendedores -->
        {% endif %}
    """
    try:
        return user.role.is_vendedor()
    except AttributeError:
        return False


@register.filter(name='is_cliente')
def is_cliente(user):
    """
    Verifica si un usuario es cliente

    Uso en template:
        {% if request.user|is_cliente %}
            <!-- Contenido solo para clientes -->
        {% endif %}
    """
    try:
        return user.role.is_cliente()
    except AttributeError:
        return False


@register.filter(name='is_proveedor')
def is_proveedor(user):
    """
    Verifica si un usuario es proveedor

    Uso en template:
        {% if request.user|is_proveedor %}
            <!-- Contenido solo para proveedores -->
        {% endif %}
    """
    try:
        return user.role.is_proveedor()
    except AttributeError:
        return False


@register.filter(name='get_role_display')
def get_role_display(user):
    """
    Obtiene el nombre del rol del usuario

    Uso en template:
        {{ request.user|get_role_display }}
    """
    try:
        return user.role.get_role_display()
    except AttributeError:
        return 'Sin rol'


@register.simple_tag
def user_has_any_role(user, *roles):
    """
    Verifica si un usuario tiene cualquiera de los roles especificados

    Uso en template:
        {% user_has_any_role request.user "ADMIN" "VENDEDOR" as can_edit %}
        {% if can_edit %}
            <!-- Contenido para admins o vendedores -->
        {% endif %}
    """
    try:
        return user.role.role in roles
    except AttributeError:
        return False

