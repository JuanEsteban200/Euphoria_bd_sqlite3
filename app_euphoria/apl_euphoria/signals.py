from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.db import IntegrityError
from .models import Cliente


@receiver(post_save, sender=User)
def crear_o_actualizar_cliente(sender, instance, created, **kwargs):
    """
    Crear o actualizar un Cliente cada vez que se crea o actualiza un User.
    """
    if created:
        try:
            Cliente.objects.create(
                user=instance,
                Tipo_documento='',
                numero_documento=f"TEMP-{instance.id}",
                numero_telefono=''
            )
            print(f"✅ Cliente creado automáticamente para usuario: {instance.username}")

        except IntegrityError as e:
            print(f"❌ Error de integridad al crear cliente: {e}")

    else:
        # Usuario actualizado → sincronizar nombre si cambia
        try:
            cliente = instance.cliente
            nuevo_nombre = instance.get_full_name() or instance.username

            if cliente.nombre_completo != nuevo_nombre:
                cliente.nombre_completo = nuevo_nombre
                cliente.save()
                print(f"🔄 Cliente actualizado para usuario: {instance.username}")

        except Cliente.DoesNotExist:
            # Si no existe cliente, intentar crearlo
            Cliente.objects.create(
                user=instance,
                nombre_completo=instance.get_full_name() or instance.username,
                Tipo_documento='',
                numero_documento=f"TEMP-{instance.id}",
                numero_telefono=''
            )
            print(f"🆕 Cliente recreado para usuario: {instance.username}")
