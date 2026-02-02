"""
Utilidades para la gestión de permisos y grupos según roles de usuario.

Este módulo proporciona funciones para asignar automáticamente grupos de permisos
a los usuarios según su rol (ADMIN, VENDEDOR, CLIENTE, PROVEEDOR).
"""
from django.contrib.auth.models import Group, User
from typing import Optional
import logging

logger = logging.getLogger(__name__)


# Mapeo de roles a nombres de grupos de Django
ROLE_TO_GROUP = {
    'ADMIN': 'Administrador_group',
    'VENDEDOR': 'Vendedor_group',
    'CLIENTE': 'Cliente_group',
    'PROVEEDOR': 'Proveedor_group',
}


def asignar_grupo_por_rol(user: User, rol: str) -> Optional[Group]:
    """
    Asigna el grupo de permisos correspondiente al usuario según su rol.

    Args:
        user: Usuario de Django al que se le asignará el grupo
        rol: Rol del usuario ('ADMIN', 'VENDEDOR', 'CLIENTE', 'PROVEEDOR')

    Returns:
        Group: El grupo asignado, o None si no se pudo asignar

    Example:
        >>> user = User.objects.get(username='juan')
        >>> grupo = asignar_grupo_por_rol(user, 'ADMIN')
        >>> print(grupo.name)
        'Administrador_group'
    """
    nombre_grupo = ROLE_TO_GROUP.get(rol.upper())

    if not nombre_grupo:
        logger.warning(f"Rol '{rol}' no tiene grupo asociado")
        return None

    try:
        # Obtener o crear el grupo
        grupo, created = Group.objects.get_or_create(name=nombre_grupo)

        if created:
            logger.info(f"Grupo '{nombre_grupo}' creado automáticamente")

        # Limpiar grupos anteriores del usuario
        user.groups.clear()

        # Asignar el nuevo grupo
        user.groups.add(grupo)

        logger.info(f"Usuario '{user.username}' asignado al grupo '{nombre_grupo}'")

        return grupo

    except Exception as e:
        logger.error(f"Error al asignar grupo a usuario '{user.username}': {e}")
        return None


def obtener_grupo_por_rol(rol: str) -> Optional[Group]:
    """
    Obtiene el grupo de Django correspondiente a un rol.

    Args:
        rol: Rol del usuario ('ADMIN', 'VENDEDOR', 'CLIENTE', 'PROVEEDOR')

    Returns:
        Group: El grupo correspondiente, o None si no existe
    """
    nombre_grupo = ROLE_TO_GROUP.get(rol.upper())

    if not nombre_grupo:
        return None

    try:
        return Group.objects.get(name=nombre_grupo)
    except Group.DoesNotExist:
        logger.warning(f"Grupo '{nombre_grupo}' no existe en la base de datos")
        return None


def sincronizar_permisos_usuario(user: User) -> bool:
    """
    Sincroniza los permisos del usuario según su rol actual en UserRole.

    Args:
        user: Usuario de Django a sincronizar

    Returns:
        bool: True si se sincronizó correctamente, False en caso contrario
    """
    try:
        from customlogin.models import UserRole

        # Obtener el rol del usuario
        user_role = UserRole.objects.filter(user=user).first()

        if not user_role:
            logger.warning(f"Usuario '{user.username}' no tiene UserRole asignado")
            return False

        # Asignar el grupo correspondiente
        grupo = asignar_grupo_por_rol(user, user_role.role)

        return grupo is not None

    except Exception as e:
        logger.error(f"Error al sincronizar permisos para usuario '{user.username}': {e}")
        return False


def verificar_permisos_usuario(user: User) -> dict:
    """
    Verifica el estado de los permisos de un usuario.

    Args:
        user: Usuario de Django a verificar

    Returns:
        dict: Diccionario con información sobre los permisos del usuario
    """
    try:
        from customlogin.models import UserRole

        user_role = UserRole.objects.filter(user=user).first()
        grupos = list(user.groups.values_list('name', flat=True))
        permisos_count = user.user_permissions.count()
        permisos_grupo_count = sum(g.permissions.count() for g in user.groups.all())

        return {
            'username': user.username,
            'rol': user_role.role if user_role else 'SIN_ROL',
            'grupos': grupos,
            'permisos_directos': permisos_count,
            'permisos_por_grupo': permisos_grupo_count,
            'permisos_totales': permisos_count + permisos_grupo_count,
            'es_staff': user.is_staff,
            'es_superuser': user.is_superuser,
        }

    except Exception as e:
        logger.error(f"Error al verificar permisos de usuario '{user.username}': {e}")
        return {}


def actualizar_permisos_todos_usuarios():
    """
    Actualiza los permisos de todos los usuarios según sus roles.
    Útil para ejecutar después de cargar los grupos desde grupospermisos.json

    Returns:
        dict: Resumen de la actualización
    """
    from customlogin.models import UserRole

    resultados = {
        'exitosos': 0,
        'fallidos': 0,
        'sin_rol': 0,
        'detalles': []
    }

    for user_role in UserRole.objects.select_related('user').all():
        user = user_role.user

        if user_role.role == 'SIN_ROL':
            resultados['sin_rol'] += 1
            continue

        exito = sincronizar_permisos_usuario(user)

        if exito:
            resultados['exitosos'] += 1
            resultados['detalles'].append(f"✅ {user.username} → {user_role.role}")
        else:
            resultados['fallidos'] += 1
            resultados['detalles'].append(f"❌ {user.username} → Error")

    logger.info(
        f"Actualización completada: {resultados['exitosos']} exitosos, "
        f"{resultados['fallidos']} fallidos, {resultados['sin_rol']} sin rol"
    )

    return resultados
