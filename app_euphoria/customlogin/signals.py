"""
Signals centralizados para la aplicación customlogin.
Maneja la creación automática de roles y perfiles de cliente.
"""
import traceback
import django.db.models.signals
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.db import transaction

from allauth.account.signals import user_signed_up

from customlogin.models import UserRole


# ============================================
# FUNCIONES AUXILIARES
# ============================================

def ensure_user_role(user, role="CLIENTE"):
    user_role, created = UserRole.objects.get_or_create(user=user)

    # Si ya tiene rol Asignado → NO lo cambies
    if user_role.role != "SIN_ROL":
        return user_role

    # Si no tiene rol → asignar nuevo
    user_role.role = role
    user_role.save()
    return user_role


def ensure_cliente_profile(user):
    """
    🔒 CORREGIDO: Asegura que exista un perfil Cliente vinculado al user.
    NO crea perfil si el usuario es ADMIN o VENDEDOR.
    """
    print(f"🔍 [ensure_cliente_profile] INICIO - user: {user}")

    if user is None:
        print(f"❌ [ensure_cliente_profile] ERROR: user es None!")
        return None

    print(f"🔍 [ensure_cliente_profile] User ID: {user.id}, Username: {user.username}")

    # 🔒 VALIDACIÓN CRÍTICA: Verificar rol actual antes de crear cliente
    try:
        existing_role = UserRole.objects.get(user=user)
        print(f"🔍 [ensure_cliente_profile] Rol existente: {existing_role.role}")

        # Si el usuario es ADMIN o VENDEDOR → NO crear perfil de cliente
        if existing_role.role in ['ADMIN', 'VENDEDOR']:
            print(f"⛔ [ensure_cliente_profile] Usuario es {existing_role.role} → NO se crea cliente")
            return None

    except UserRole.DoesNotExist:
        print(f"🔍 [ensure_cliente_profile] No tiene UserRole, asignando CLIENTE...")
        # Solo si no tiene rol, asignar CLIENTE
        ensure_user_role(user, 'CLIENTE')

    from apl_euphoria.models import Cliente, Vendedor, Administrador

    # 🔒 Verificar si ya tiene perfil de Vendedor o Administrador
    if Vendedor.objects.filter(user=user).exists():
        print(f"⛔ [ensure_cliente_profile] Usuario ya tiene perfil de Vendedor → NO se crea cliente")
        return None

    if Administrador.objects.filter(user=user).exists():
        print(f"⛔ [ensure_cliente_profile] Usuario ya tiene perfil de Administrador → NO se crea cliente")
        return None

    # Verificar si ya existe un cliente
    existing_cliente = Cliente.objects.filter(user=user).first()
    if existing_cliente:
        print(f"✅ [ensure_cliente_profile] Cliente existente encontrado: ID={existing_cliente.id_cliente}")
        return existing_cliente

    print(f"🔍 [ensure_cliente_profile] No existe cliente previo, se creará nuevo")

    try:
        cliente, created = Cliente.objects.get_or_create(
            user=user,
            defaults={
                'nombre_completo': user.get_full_name() or user.username,
                'Tipo_documento': 'CC',
                'numero_documento': f"TEMP-{user.id}",
                'numero_telefono': '',
            }
        )

        if created:
            print(f"✅ [ensure_cliente_profile] Perfil Cliente CREADO - ID: {cliente.id_cliente}")
        else:
            print(f"🔍 [ensure_cliente_profile] Cliente existente: ID={cliente.id_cliente} (no se creó nuevo)")

        print(f"🔍 [ensure_cliente_profile] FIN - Retornando cliente ID: {cliente.id_cliente}")
        return cliente

    except Exception as e:
        print(f"❌ [ensure_cliente_profile] ERROR: {e}")
        traceback.print_exc()
        raise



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
    print(f"=" * 50)
    print(f"🔔 [on_user_signed_up] SIGNAL ACTIVADO!")
    print(f"🔔 [on_user_signed_up] Usuario: {user.username} (ID: {user.id})")
    print(f"🔔 [on_user_signed_up] Email: {user.email}")
    print(f"🔔 [on_user_signed_up] kwargs: {kwargs}")

    try:
        with transaction.atomic():
            # Asignar rol de cliente
            print(f"🔔 [on_user_signed_up] Llamando ensure_user_role...")
            role = ensure_user_role(user, 'CLIENTE')
            print(f"🔔 [on_user_signed_up] Rol asignado: {role}")

            # Crear perfil de cliente
            print(f"🔔 [on_user_signed_up] Llamando ensure_cliente_profile...")
            cliente = ensure_cliente_profile(user)
            print(f"🔔 [on_user_signed_up] Cliente creado/encontrado: {cliente}")

        print(f"✅ [on_user_signed_up] Registro completo para {user.username}")

        # Verificación final
        from customlogin.models import UserRole as UR
        final_role = UR.objects.filter(user=user).first()
        print(f"✅ [on_user_signed_up] Verificación final - Rol en BD: {final_role.role if final_role else 'NO EXISTE!'}")

    except Exception as e:
        print(f"❌ [on_user_signed_up] ERROR: {e}")
        traceback.print_exc()


# ============================================
# SIGNAL: CREACIÓN DE USUARIO DESDE ADMIN
# ============================================

@receiver(django.db.models.signals.post_save, sender=User)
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


# ============================================
# SIGNAL: ASIGNACIÓN AUTOMÁTICA DE GRUPOS POR ROL
# ============================================

@receiver(django.db.models.signals.post_save, sender=UserRole)
def asignar_grupo_permisos_por_rol(sender, instance, created, **kwargs):
    """
    Signal que asigna automáticamente el grupo de permisos correspondiente
    cuando se crea o actualiza un UserRole.

    Este signal se ejecuta después de guardar un UserRole y asigna al usuario
    al grupo de Django correspondiente según su rol (ADMIN, VENDEDOR, CLIENTE, etc.)
    """
    print(f"🔐 [asignar_grupo_permisos] Signal activado para usuario: {instance.user.username}")
    print(f"🔐 [asignar_grupo_permisos] Rol: {instance.role}")

    try:
        # Importar la función de utilidades
        from apl_euphoria.permissions_utils import asignar_grupo_por_rol

        # Asignar el grupo correspondiente al rol
        grupo = asignar_grupo_por_rol(instance.user, instance.role)

        if grupo:
            print(f"✅ [asignar_grupo_permisos] Grupo '{grupo.name}' asignado a {instance.user.username}")
        else:
            print(f"⚠️ [asignar_grupo_permisos] No se pudo asignar grupo para rol '{instance.role}'")

    except Exception as e:
        print(f"❌ [asignar_grupo_permisos] ERROR: {e}")
        traceback.print_exc()


