# signals.py - VERSIÓN CORREGIDA
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.db import IntegrityError
from .models import Cliente


@receiver(post_save, sender=User)
def crear_o_actualizar_cliente(sender, instance, created, **kwargs):
    """
    Crear o actualizar cliente cuando se crea/modifica un usuario
    NO crear cliente para superusuarios o staff (administradores)
    """
    if created:
        # NO crear cliente para superusuarios o staff
        if instance.is_superuser or instance.is_staff:
            print(f"⚠️ Usuario {instance.username} es superusuario/staff, NO se crea Cliente")
            return

        try:
            # Evitar duplicados por email
            cliente_existente = Cliente.objects.filter(email=instance.email).first()

            if cliente_existente:
                # Si ya existe, vincular con el usuario si no lo tiene
                if not cliente_existente.user:
                    cliente_existente.user = instance
                    cliente_existente.username = instance.username
                    cliente_existente.save()
                    print(f"🔗 Cliente existente vinculado a usuario: {instance.username}")
                else:
                    print(f"⚠️ Ya existe cliente con email {instance.email}, no se crea duplicado")
                return

            # Crear cliente nuevo
            Cliente.objects.create(
                user=instance,
                username=instance.username,
                email=instance.email,
                nombre_completo=instance.get_full_name() or instance.username,
                Tipo_documento='',
                numero_documento=f"TEMP-{instance.id}",
                numero_telefono=''
            )
            print(f"✅ Cliente creado para usuario: {instance.username}")

        except IntegrityError as e:
            print(f"❌ Error de integridad al crear cliente: {e}")

        except Exception as e:
            print(f"❌ Error inesperado creando cliente: {e}")

    else:
        # NO sincronizar cliente para superusuarios o staff
        if instance.is_superuser or instance.is_staff:
            return

        # Usuario actualizado → sincronizar datos del cliente
        try:
            cliente = instance.cliente
            cliente_actualizado = False

            if cliente.email != instance.email:
                otro = Cliente.objects.filter(email=instance.email).exclude(user=instance).first()
                if not otro:  # solo actualizar si el email no está tomado
                    cliente.email = instance.email
                    cliente_actualizado = True
                else:
                    print(f"⚠️ No se actualiza email {instance.email}, ya existe en otro cliente")

            if cliente.username != instance.username:
                cliente.username = instance.username
                cliente_actualizado = True

            nuevo_nombre = instance.get_full_name() or instance.username
            if not cliente.nombre_completo or cliente.nombre_completo == instance.username:
                cliente.nombre_completo = nuevo_nombre
                cliente_actualizado = True

            if cliente_actualizado:
                cliente.save()
                print(f"✅ Cliente actualizado para usuario: {instance.username}")

        except Cliente.DoesNotExist:
            # Si no existe cliente, intentar crearlo
            try:
                Cliente.objects.create(
                    user=instance,
                    username=instance.username,
                    email=instance.email,
                    nombre_completo=instance.get_full_name() or instance.username,
                    Tipo_documento='',
                    numero_documento=f"TEMP-{instance.id}",
                    numero_telefono=''
                )
                print(f"✅ Cliente creado (recuperación) para usuario: {instance.username}")
            except IntegrityError as e:
                print(f"❌ No se pudo crear cliente en recuperación: {e}")


# 🚫 IMPORTANTE: No usar señal en Cliente → puede generar bucles
# @receiver(post_save, sender=Cliente)
# def sincronizar_user_data(...):  # ❌ NO USAR


# --- Scripts de utilidad (se ejecutan manualmente en shell) ---

def limpiar_clientes_duplicados():
    """
    Elimina duplicados de Cliente por email, manteniendo solo uno.
    Usar en shell:
    >>> from apl_euphoria.signals import limpiar_clientes_duplicados
    >>> limpiar_clientes_duplicados()
    """
    from django.db.models import Count

    emails_duplicados = Cliente.objects.values('email').annotate(
        count=Count('email')
    ).filter(count__gt=1, email__isnull=False).exclude(email='')

    for item in emails_duplicados:
        email = item['email']
        clientes = Cliente.objects.filter(email=email).order_by('fecha_registro')

        print(f"\n📧 Email duplicado: {email} (total {clientes.count()})")

        # Mantener el primero con user o el más antiguo
        principal = clientes.filter(user__isnull=False).first() or clientes.first()

        # Borrar el resto
        duplicados = clientes.exclude(id=principal.id)
        eliminados = duplicados.count()
        duplicados.delete()

        print(f"   ✅ Mantenido Cliente ID {principal.id}")
        print(f"   🗑️ Eliminados {eliminados} duplicados")

    print("\n🎉 Limpieza completada!")


def verificar_integridad_clientes():
    """
    Revisa inconsistencias entre User y Cliente
    """
    from django.contrib.auth.models import User
    from django.db.models import Count

    usuarios_sin_cliente = User.objects.filter(cliente__isnull=True)
    clientes_sin_usuario = Cliente.objects.filter(user__isnull=True)
    emails_duplicados = Cliente.objects.values('email').annotate(
        count=Count('email')
    ).filter(count__gt=1, email__isnull=False).exclude(email='')

    print(f"👤 Usuarios sin cliente: {usuarios_sin_cliente.count()}")
    print(f"📋 Clientes sin usuario: {clientes_sin_usuario.count()}")
    print(f"📧 Emails duplicados: {emails_duplicados.count()}")

    return {
        "usuarios_sin_cliente": usuarios_sin_cliente.count(),
        "clientes_sin_usuario": clientes_sin_usuario.count(),
        "emails_duplicados": emails_duplicados.count()
    }
