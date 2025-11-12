# signals.py - VERSIÓN SIN DUPLICADOS Y CORREGIDA
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.db import IntegrityError
from .models import Cliente, Administrador, Vendedor


@receiver(post_save, sender=Cliente)
def crear_o_actualizar_cliente(sender, instance, created, **kwargs):
    """
    Crear o actualizar cliente cuando se crea/modifica un usuario
    NO crear cliente para:
    - Superusuarios o staff
    - Usuarios que YA tienen perfil de Administrador
    - Usuarios que YA tienen perfil de Vendedor
    """
    # 1. No crear nada para superusuarios o staff
    if instance.is_superuser or instance.is_staff:
        return

    # 2. Verificar si ya tiene perfil de Administrador
    if hasattr(instance, 'administrador'):
        print(f"ℹ️ Usuario {instance.username} ya tiene perfil de Administrador - NO se crea/actualiza Cliente")
        return

    # 3. Verificar si ya tiene perfil de Vendedor
    if hasattr(instance, 'vendedor'):
        print(f"ℹ️ Usuario {instance.username} ya tiene perfil de Vendedor - NO se crea/actualiza Cliente")
        return

    if created:
        try:
            # 🔥 USAR get_or_create en vez de create para evitar duplicados
            cliente, fue_creado = Cliente.objects.get_or_create(
                user=instance,
                defaults={
                    'nombre_completo': instance.get_full_name() or instance.username,
                    'Tipo_documento': '',
                    'numero_documento': f"TEMP-{instance.id}",
                    'numero_telefono': ''
                }
            )

            if fue_creado:
                print(f"✅ Cliente creado para usuario: {instance.username}")
            else:
                print(f"ℹ️ Cliente ya existía para usuario: {instance.username}")

        except IntegrityError as e:
            print(f"❌ Error de integridad al crear cliente: {e}")
        except Exception as e:
            print(f"❌ Error inesperado creando cliente: {e}")

    else:
        # Usuario actualizado → sincronizar datos del cliente (si existe)
        try:
            cliente = instance.cliente
            cliente_actualizado = False

            nuevo_nombre = instance.get_full_name() or instance.username
            if not cliente.nombre_completo or cliente.nombre_completo == instance.username:
                cliente.nombre_completo = nuevo_nombre
                cliente_actualizado = True

            if cliente_actualizado:
                cliente.save()
                print(f"✅ Cliente actualizado para usuario: {instance.username}")

        except Cliente.DoesNotExist:
            # Si no existe cliente Y no tiene otros perfiles, crearlo con get_or_create
            try:
                cliente, fue_creado = Cliente.objects.get_or_create(
                    user=instance,
                    defaults={
                        'nombre_completo': instance.get_full_name() or instance.username,
                        'Tipo_documento': '',
                        'numero_documento': f"TEMP-{instance.id}",
                        'numero_telefono': ''
                    }
                )

                if fue_creado:
                    print(f"✅ Cliente creado (recuperación) para usuario: {instance.username}")
                else:
                    print(f"ℹ️ Cliente encontrado en recuperación: {instance.username}")

            except IntegrityError as e:
                print(f"❌ No se pudo crear cliente en recuperación: {e}")


# --- Scripts de utilidad (ejecutar manualmente en shell) ---

def limpiar_clientes_duplicados():
    """
    Elimina duplicados de Cliente por user, manteniendo solo el más antiguo.
    Usar en shell:
    >>> from apl_euphoria.signals import limpiar_clientes_duplicados
    >>> limpiar_clientes_duplicados()
    """
    from django.db.models import Count

    print("\n🔍 Buscando usuarios con múltiples clientes...")

    # Encontrar users con más de un Cliente
    users_duplicados = (
        Cliente.objects
        .values('user')
        .annotate(count=Count('user'))
        .filter(count__gt=1, user__isnull=False)
    )

    total_eliminados = 0

    for item in users_duplicados:
        user_id = item['user']
        user = User.objects.get(id=user_id)
        clientes = Cliente.objects.filter(user=user).order_by('fecha_registro')

        print(f"\n👤 Usuario: {user.username} ({user.email})")
        print(f"   📊 Total de clientes: {clientes.count()}")

        # Mantener el más antiguo
        principal = clientes.first()
        print(f"   ✅ Manteniendo Cliente ID {principal.id_cliente} (creado: {principal.fecha_registro})")

        # Eliminar los demás
        duplicados = clientes.exclude(id_cliente=principal.id_cliente)
        count = duplicados.count()

        for dup in duplicados:
            print(f"   🗑️  Eliminando Cliente ID {dup.id_cliente}")
            dup.delete()

        total_eliminados += count

    if total_eliminados == 0:
        print("\n✅ No se encontraron duplicados. Base de datos limpia!")
    else:
        print(f"\n🎉 Limpieza completada! Eliminados {total_eliminados} clientes duplicados.")

    return total_eliminados


def limpiar_clientes_incorrectos():
    """
    Elimina registros de Cliente que pertenecen a usuarios con perfil de Administrador o Vendedor.
    Usar en shell:
    >>> from apl_euphoria.signals import limpiar_clientes_incorrectos
    >>> limpiar_clientes_incorrectos()
    """
    eliminados = 0

    # Buscar Clientes cuyos usuarios tienen perfil de Administrador
    clientes_admin = Cliente.objects.filter(user__administrador__isnull=False)
    count_admin = clientes_admin.count()
    if count_admin > 0:
        print(f"\n🔴 Encontrados {count_admin} Clientes con perfil de Administrador")
        for cliente in clientes_admin:
            print(f"   🗑️ Eliminando Cliente ID {cliente.id_cliente} (User: {cliente.user.username})")
            cliente.delete()
            eliminados += count_admin

    # Buscar Clientes cuyos usuarios tienen perfil de Vendedor
    clientes_vendedor = Cliente.objects.filter(user__vendedor__isnull=False)
    count_vendedor = clientes_vendedor.count()
    if count_vendedor > 0:
        print(f"\n🔵 Encontrados {count_vendedor} Clientes con perfil de Vendedor")
        for cliente in clientes_vendedor:
            print(f"   🗑️ Eliminando Cliente ID {cliente.id_cliente} (User: {cliente.user.username})")
            cliente.delete()
            eliminados += count_vendedor

    if eliminados == 0:
        print("\n✅ No se encontraron Clientes incorrectos. Todo está bien.")
    else:
        print(f"\n🎉 Limpieza completada! Eliminados {eliminados} Clientes incorrectos.")

    return eliminados


def verificar_integridad_clientes():
    """
    Revisa inconsistencias entre User y Cliente/Administrador/Vendedor
    """
    from django.db.models import Count

    # Usuarios sin ningún perfil
    usuarios_sin_perfil = User.objects.filter(
        cliente__isnull=True,
        administrador__isnull=True,
        vendedor__isnull=True
    ).exclude(is_superuser=True).exclude(is_staff=True)

    # Clientes que tienen otros perfiles (ERROR)
    clientes_con_admin = Cliente.objects.filter(user__administrador__isnull=False)
    clientes_con_vendedor = Cliente.objects.filter(user__vendedor__isnull=False)

    # Clientes sin usuario
    clientes_sin_usuario = Cliente.objects.filter(user__isnull=True)

    # 🔥 NUEVO: Users con múltiples clientes
    users_con_duplicados = (
        Cliente.objects
        .values('user')
        .annotate(count=Count('user'))
        .filter(count__gt=1, user__isnull=False)
    )

    print("=" * 60)
    print("📊 REPORTE DE INTEGRIDAD DE PERFILES")
    print("=" * 60)
    print(f"👤 Usuarios sin ningún perfil: {usuarios_sin_perfil.count()}")
    print(f"❌ Clientes que también son Administradores: {clientes_con_admin.count()}")
    print(f"❌ Clientes que también son Vendedores: {clientes_con_vendedor.count()}")
    print(f"📋 Clientes sin usuario: {clientes_sin_usuario.count()}")
    print(f"🔄 Usuarios con múltiples clientes: {users_con_duplicados.count()}")
    print("=" * 60)

    return {
        "usuarios_sin_perfil": usuarios_sin_perfil.count(),
        "clientes_con_admin": clientes_con_admin.count(),
        "clientes_con_vendedor": clientes_con_vendedor.count(),
        "clientes_sin_usuario": clientes_sin_usuario.count(),
        "users_con_duplicados": users_con_duplicados.count()
    }
