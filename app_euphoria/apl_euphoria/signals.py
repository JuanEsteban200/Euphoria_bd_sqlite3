from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import Producto, PagoNuevo, Pedido, Pqr, Compra, Cliente, Promocion, Notification
from django.utils import timezone

User = get_user_model()

# Producto: detectar creación, cambio de stock o precio
@receiver(pre_save, sender=Producto)
def producto_pre_save(sender, instance, **kwargs):
    if instance.pk:
        try:
            instance._old = Producto.objects.get(pk=instance.pk)
        except Producto.DoesNotExist:
            instance._old = None

@receiver(post_save, sender=Producto)
def producto_post_save(sender, instance, created, **kwargs):
    if created:
        Notification.objects.create(user=None, title=f"Producto agregado: {instance.nombre}", message=f"Nuevo producto agregado: {instance.nombre}", level='info')
    else:
        old = getattr(instance, '_old', None)
        if old:
            # Stock bajo
            try:
                if instance.stock != old.stock and instance.stock <= 5:
                    Notification.objects.create(user=None, title=f"Stock bajo: {instance.nombre}", message=f"Stock actual: {instance.stock}", level='warning')
            except Exception:
                pass
            # Precio cambiado
            try:
                if instance.precio != old.precio:
                    Notification.objects.create(user=None, title=f"Precio actualizado: {instance.nombre}", message=f"Precio anterior: {old.precio} - Nuevo: {instance.precio}", level='info')
            except Exception:
                pass

# PagoNuevo: detectar creación y cambios de estado (ej. completado)
@receiver(pre_save, sender=PagoNuevo)
def pago_pre_save(sender, instance, **kwargs):
    if instance.pk:
        try:
            instance._old = PagoNuevo.objects.get(pk=instance.pk)
        except PagoNuevo.DoesNotExist:
            instance._old = None

@receiver(post_save, sender=PagoNuevo)
def pago_post_save(sender, instance, created, **kwargs):
    if created:
        Notification.objects.create(user=None, title=f"Pago registrado (venta #{instance.venta.id_venta})", message=f"Pago de {instance.monto_total} registrado.", level='info')
    else:
        old = getattr(instance, '_old', None)
        if old and instance.estado != old.estado:
            if instance.estado == 'CO' or instance.estado == 'COMPLETADO' or instance.estado == 'COMPLETADO':
                # Pago completado
                # Notificar al cliente si tiene user
                user = getattr(instance.cliente, 'user', None)
                if user:
                    Notification.objects.create(user=user, title=f"Pago recibido", message=f"Tu pago de {instance.monto_total} fue confirmado.", level='success')
                Notification.objects.create(user=None, title=f"Pago completado (venta #{instance.venta.id_venta})", message=f"Pago de {instance.monto_total} completado.", level='success')
            else:
                Notification.objects.create(user=None, title=f"Cambio estado pago (venta #{instance.venta.id_venta})", message=f"Nuevo estado: {instance.get_estado_display() if hasattr(instance, 'get_estado_display') else instance.estado}", level='info')

# Pedido: detectar cambios de estado
@receiver(pre_save, sender=Pedido)
def pedido_pre_save(sender, instance, **kwargs):
    if instance.pk:
        try:
            instance._old = Pedido.objects.get(pk=instance.pk)
        except Pedido.DoesNotExist:
            instance._old = None

@receiver(post_save, sender=Pedido)
def pedido_post_save(sender, instance, created, **kwargs):
    if created:
        Notification.objects.create(user=None, title=f"Nuevo pedido #{instance.id_pedido}", message=f"Pedido creado para cliente {instance.id_cliente}", level='info')
    else:
        old = getattr(instance, '_old', None)
        if old and instance.estado != old.estado:
            Notification.objects.create(user=None, title=f"Pedido #{instance.id_pedido} - {dict(Pedido.ESTADO_CHOICES).get(instance.estado, instance.estado)}", message=f"Estado cambiado: {dict(Pedido.ESTADO_CHOICES).get(old.estado, old.estado)} → {dict(Pedido.ESTADO_CHOICES).get(instance.estado, instance.estado)}", level='info')

# PQR: nuevo
@receiver(post_save, sender=Pqr)
def pqr_post_save(sender, instance, created, **kwargs):
    if created:
        Notification.objects.create(user=None, title=f"Nuevo PQR: {instance.nombre}", message=f"PQR recibido de {instance.correo_cliente}", level='info')

# Compra: nuevo
@receiver(post_save, sender=Compra)
def compra_post_save(sender, instance, created, **kwargs):
    if created:
        Notification.objects.create(user=None, title=f"Compra registrada #{instance.id_compra}", message=f"Compra a proveedor {instance.proveedor.nombre_Empresa} registrada.", level='info')

# Cliente: nuevo cliente registrado
@receiver(post_save, sender=Cliente)
def cliente_post_save(sender, instance, created, **kwargs):
    if created:
        user = getattr(instance, 'user', None)
        Notification.objects.create(user=None, title=f"Nuevo cliente: {instance.nombre_completo or instance.user.username}", message=f"Cliente registrado: {instance.nombre_completo or instance.user.username}", level='info')
        # Notification personal de bienvenida
        if user:
            Notification.objects.create(user=user, title="Bienvenido a Euphoria", message="Gracias por registrarte. Explora nuestras promociones.", level='success')

# Promocion: notificar cuando se crea o esté próxima a iniciarse
@receiver(post_save, sender=Promocion)
def promocion_post_save(sender, instance, created, **kwargs):
    if created:
        Notification.objects.create(user=None, title=f"Nueva promoción", message=f"{instance.descripcion[:80]}", level='success')
    else:
        # si tiene fechas, avisar cuando esté activa (no programado aquí)
        pass
