# signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Cliente

@receiver(post_save, sender=User)
def crear_o_actualizar_cliente(sender, instance, created, **kwargs):
    """
    Crear o actualizar cliente cuando se crea/modifica un usuario
    """
    if created:
        # Crear nuevo cliente
        Cliente.objects.create(
            user=instance,
            username=instance.username,
            email=instance.email,
            password=instance.password,
            nombre_completo=instance.get_full_name() or instance.username,
            Tipo_documento='',
            numero_documento=f"TEMP-{instance.id}",
            numero_telefono=''
        )
        print(f"✅ Cliente creado para usuario: {instance.username}")
    else:
        # Actualizar cliente existente
        try:
            cliente = Cliente.objects.get(user=instance)
            cliente.email = instance.email
            cliente.username = instance.username
            cliente.password = instance.password
            # Actualizar nombre si está vacío o es temporal
            if not cliente.nombre_completo or cliente.nombre_completo == instance.username:
                cliente.nombre_completo = instance.get_full_name() or instance.username
            cliente.save()
            print(f"✅ Cliente actualizado para usuario: {instance.username}")
        except Cliente.DoesNotExist:
            # Si no existe cliente, crearlo
            Cliente.objects.create(
                user=instance,
                username=instance.username,
                email=instance.email,
                password=instance.password,
                nombre_completo=instance.get_full_name() or instance.username,
                Tipo_documento='',
                numero_documento=f"TEMP-{instance.id}",
                numero_telefono=''
            )
            print(f"✅ Cliente creado (recuperación) para usuario: {instance.username}")
        except Exception as e:
            print(f"❌ Error actualizando cliente: {e}")


# Método alternativo: Sincronizar desde el modelo Cliente
@receiver(post_save, sender=Cliente)
def sincronizar_user_data(sender, instance, **kwargs):
    """
    Asegurar que los datos del User y Cliente estén sincronizados
    """
    if instance.user:
        # Actualizar User si es necesario
        user_updated = False
        
        if instance.user.email != instance.email:
            instance.user.email = instance.email
            user_updated = True
            
        if instance.user.username != instance.username:
            instance.user.username = instance.username
            user_updated = True
            
        if user_updated:
            instance.user.save()
            print(f"🔄 Usuario sincronizado: {instance.user.username}")


# Script de reparación (ejecutar una sola vez)
def reparar_clientes_sin_email():
    """
    Función para reparar clientes existentes que no tengan email sincronizado
    Ejecutar en shell: python manage.py shell
    >>> from tu_app.signals import reparar_clientes_sin_email
    >>> reparar_clientes_sin_email()
    """
    clientes_sin_email = Cliente.objects.filter(email__isnull=True) | Cliente.objects.filter(email='')
    
    for cliente in clientes_sin_email:
        if cliente.user and cliente.user.email:
            cliente.email = cliente.user.email
            cliente.username = cliente.user.username
            cliente.nombre_completo = cliente.user.get_full_name() or cliente.user.username
            cliente.save()
            print(f"✅ Reparado cliente: {cliente.user.username} -> {cliente.user.email}")
    
    print(f"🎉 Reparación completada. {clientes_sin_email.count()} clientes actualizados.")


# IMPORTANTE: Verificar que las señales estén registradas
# En apps.py de tu aplicación: