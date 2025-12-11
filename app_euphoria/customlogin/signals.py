"""
Signals centralizados para la aplicación customlogin.
Maneja la creación automática de roles y perfiles de cliente.
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.db import transaction

from allauth.account.signals import user_signed_up

from .models import UserRole


# ============================================
# FUNCIONES AUXILIARES
# ============================================

def ensure_user_role(user, role='CLIENTE'):
    """
    Asegura que el usuario tenga un rol asignado.
    Si no tiene rol, le asigna el rol especificado (CLIENTE por defecto).

    Args:
        user: Instancia de User
        role: Rol a asignar ('CLIENTE', 'VENDEDOR', 'ADMIN', 'PROVEEDOR')

    Returns:
        UserRole: La instancia del rol creada o existente
    """
    if user is None:
        return None

    role_obj, created = UserRole.objects.get_or_create(
        user=user,
        defaults={'role': role, 'is_active': True}
    )

    if created:
        print(f"✅ [customlogin] Rol {role} creado para usuario: {user.username}")

    return role_obj


def ensure_cliente_profile(user):
    """
    Crea el perfil Cliente si no existe.
    Solo usa campos que existen en el modelo Cliente de apl_euphoria.

    Args:
        user: Instancia de User

    Returns:
        Cliente: La instancia del cliente creada o existente
    """
    if user is None:
        return None

    # Importación tardía para evitar imports circulares
    from apl_euphoria.models import Cliente

    cliente, created = Cliente.objects.get_or_create(
        user=user,
        defaults={
            'nombre_completo': user.get_full_name() or user.username,
            'Tipo_documento': '',
            'numero_documento': f"TEMP-{user.id}",
            'numero_telefono': '',
        }
    )

    if created:
        print(f"✅ [customlogin] Perfil Cliente creado para usuario: {user.username}")

    return cliente


# ============================================
# SIGNAL: REGISTRO CON ALLAUTH (GOOGLE, ETC.)
# ============================================

@receiver(user_signed_up)
def on_user_signed_up(request, user, **kwargs):
    """
    Signal que se ejecuta cuando un usuario se registra con django-allauth.
    Esto incluye registro con Google, Facebook, etc.

    Asigna automáticamente el rol CLIENTE y crea el perfil.
    """
    print(f"🔔 [customlogin] Signal user_signed_up para: {user.username}")

    try:
        with transaction.atomic():
            # Asignar rol de cliente
            role = ensure_user_role(user, 'CLIENTE')

            # Crear perfil de cliente
            cliente = ensure_cliente_profile(user)

        print(f"✅ [customlogin] Registro completo para {user.username}")

    except Exception as e:
        print(f"❌ [customlogin] Error en on_user_signed_up: {e}")
        import traceback
        traceback.print_exc()


# ============================================
# SIGNAL: CREACIÓN DE USUARIO DESDE ADMIN
# ============================================

@receiver(post_save, sender=User)
def on_user_created(sender, instance, created, **kwargs):
    """
    Signal que se ejecuta cuando se crea un usuario desde el admin de Django.
    Solo crea rol para superusuarios/staff creados desde el admin.

    IMPORTANTE: Los registros normales manejan el rol desde la vista,
    por eso aquí solo manejamos superusuarios/staff.
    """
    if not created:
        return

    # Verificar si ya tiene rol (evitar duplicados)
    if UserRole.objects.filter(user=instance).exists():
        return

    # Solo asignar rol automático a superusuarios/staff
    if instance.is_superuser or instance.is_staff:
        UserRole.objects.create(user=instance, role='ADMIN', is_active=True)
        print(f"✅ [customlogin] Rol ADMIN creado para superusuario: {instance.username}")

