import logging

from django.contrib.auth import get_user_model
from django.db import DatabaseError, OperationalError
from django.db.models.signals import pre_save
from django.urls import reverse

from .models import Producto, PagoNuevo, Pedido, Pqr, Compra, Cliente, Promocion, Notification

logger = logging.getLogger(__name__)

User = get_user_model()

# python
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from customlogin.models import UserRole


def safe_create_notification(**kwargs):
    """Crea una notificación de forma segura: captura errores de DB (p.e. columna faltante)"""
    try:
        Notification.objects.create(**kwargs)
    except (OperationalError, DatabaseError) as e:
        # Loguear y continuar; así no rompes la operación principal si la tabla no está sincronizada
        logger.exception("No se pudo crear Notification (ignorado): %s", e)
    except Exception as e:
        # Otros errores también se registran para análisis posterior
        logger.exception("Error al crear Notification: %s", e)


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
    # construir URLs seguras
    try:
        producto_list_url = reverse('apl_euphoria:producto_lista')
    except Exception:
        producto_list_url = '/productos/'
    try:
        producto_edit_url = reverse('apl_euphoria:producto_editar', kwargs={'pk': instance.id_producto})
    except Exception:
        producto_edit_url = ''

    if created:
        url = f"{producto_list_url}?highlight_pk={instance.id_producto}&highlight_model=Producto"
        safe_create_notification(user=None, title=f"Producto agregado: {instance.nombre}",
                                 message=f"Nuevo producto agregado: {instance.nombre}", level='info',
                                 icon='fa-sharp fa-solid fa-cart-shopping', url=url)
    else:
        old = getattr(instance, '_old', None)
        if old:
            # Stock bajo
            try:
                if instance.stock != old.stock and instance.stock <= 5:
                    url = f"{producto_list_url}?highlight_pk={instance.id_producto}&highlight_model=Producto"
                    safe_create_notification(user=None, title=f"Stock bajo: {instance.nombre}",
                                             message=f"Stock actual: {instance.stock}", level='warning',
                                             icon='fa-sharp fa-solid fa-triangle-exclamation', url=url)
            except Exception:
                pass
            # Precio cambiado
            try:
                if instance.precio != old.precio:
                    url = producto_edit_url or f"{producto_list_url}?highlight_pk={instance.id_producto}&highlight_model=Producto"
                    safe_create_notification(user=None, title=f"Precio actualizado: {instance.nombre}",
                                             message=f"Precio anterior: {old.precio} - Nuevo: {instance.precio}",
                                             level='info', icon='fa-sharp fa-solid fa-tag', url=url)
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
    # URLs
    try:
        pago_hist_url = reverse('apl_euphoria:pago_historial', kwargs={'venta_id': instance.venta.id_venta})
    except Exception:
        pago_hist_url = f"/pago/historial/{instance.venta.id_venta}/"

    if created:
        safe_create_notification(user=None, title=f"Pago registrado (venta #{instance.venta.id_venta})",
                                 message=f"Pago de {instance.monto_total} registrado.", level='info',
                                 icon='fa-sharp fa-solid fa-credit-card', url=pago_hist_url)
    else:
        old = getattr(instance, '_old', None)
        if old and instance.estado != old.estado:
            if instance.estado == 'CO' or instance.estado == 'COMPLETADO' or instance.estado == 'COMPLETADO':
                # Pago completado
                # Notificar al cliente si tiene user
                user = getattr(instance.cliente, 'user', None)
                venta_url = ''
                try:
                    venta_url = reverse('apl_euphoria:venta_editar', kwargs={'id_venta': instance.venta.id_venta})
                except Exception:
                    venta_url = f"/ventas/{instance.venta.id_venta}/editar/"

                if user:
                    safe_create_notification(user=user, title=f"Pago recibido",
                                             message=f"Tu pago de {instance.monto_total} fue confirmado.",
                                             level='success', icon='fa-sharp fa-solid fa-check', url=venta_url)
                safe_create_notification(user=None, title=f"Pago completado (venta #{instance.venta.id_venta})",
                                         message=f"Pago de {instance.monto_total} completado.", level='success',
                                         icon='fa-sharp fa-solid fa-check', url=venta_url)
            else:
                url = pago_hist_url
                safe_create_notification(user=None, title=f"Cambio estado pago (venta #{instance.venta.id_venta})",
                                         message=f"Nuevo estado: {instance.get_estado_display() if hasattr(instance, 'get_estado_display') else instance.estado}",
                                         level='info', icon='fa-sharp fa-solid fa-circle-info', url=url)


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
    try:
        pedido_edit = reverse('apl_euphoria:pedido_editar', kwargs={'pk': instance.id_pedido})
    except Exception:
        pedido_edit = f"/pedidos/{instance.id_pedido}/editar/"

    try:
        pedido_list = reverse('apl_euphoria:pedido_lista')
    except Exception:
        pedido_list = '/pedidos/'

    if created:
        safe_create_notification(user=None, title=f"Nuevo pedido #{instance.id_pedido}",
                                 message=f"Pedido creado para cliente {instance.id_cliente}", level='info',
                                 icon='fa-sharp fa-solid fa-bag-shopping',
                                 url=f"{pedido_list}?highlight_pk={instance.id_pedido}&highlight_model=Pedido")
    else:
        old = getattr(instance, '_old', None)
        if old and instance.estado != old.estado:
            safe_create_notification(user=None,
                                     title=f"Pedido #{instance.id_pedido} - {dict(Pedido.ESTADO_CHOICES).get(instance.estado, instance.estado)}",
                                     message=f"Estado cambiado: {dict(Pedido.ESTADO_CHOICES).get(old.estado, old.estado)} → {dict(Pedido.ESTADO_CHOICES).get(instance.estado, instance.estado)}",
                                     level='info', icon='fa-sharp fa-solid fa-truck-fast', url=pedido_edit)


# PQR: nuevo
@receiver(post_save, sender=Pqr)
def pqr_post_save(sender, instance, created, **kwargs):
    try:
        pqr_list = reverse('apl_euphoria:pqr_lista')
    except Exception:
        pqr_list = '/pqrs/'
    if created:
        try:
            # Usar pk (funciona tanto para id como id_pqr)
            pqr_id = getattr(instance, 'id_pqr', instance.pk)
            safe_create_notification(user=None, title=f"Nuevo PQR: {instance.nombre}",
                                     message=f"PQR recibido de {instance.correo_cliente}", level='info',
                                     icon='fa-sharp fa-solid fa-envelope',
                                     url=f"{pqr_list}?highlight_pk={pqr_id}&highlight_model=Pqr")
        except Exception as e:
            logger.exception(f"Error al crear notificación para PQR: {e}")


# Compra: nuevo
@receiver(post_save, sender=Compra)
def compra_post_save(sender, instance, created, **kwargs):
    try:
        compra_list = reverse('apl_euphoria:compra_lista')
    except Exception:
        compra_list = '/compras/'
    if created:
        safe_create_notification(user=None, title=f"Compra registrada #{instance.id_compra}",
                                 message=f"Compra a proveedor {instance.proveedor.nombre_Empresa} registrada.",
                                 level='info', icon='fa-sharp fa-solid fa-truck-fast',
                                 url=f"{compra_list}?highlight_pk={instance.id_compra}&highlight_model=Compra")


# Cliente: nuevo cliente registrado
@receiver(post_save, sender=Cliente)
def cliente_post_save(sender, instance, created, **kwargs):
    try:
        cliente_list = reverse('apl_euphoria:cliente_lista')
    except Exception:
        cliente_list = '/clientes/'

    if created:
        user = getattr(instance, 'user', None)
        safe_create_notification(user=None,
                                 title=f"Nuevo cliente: {instance.nombre_completo or instance.user.username}",
                                 message=f"Cliente registrado: {instance.nombre_completo or instance.user.username}",
                                 level='info', icon='fa-sharp fa-solid fa-user-plus',
                                 url=f"{cliente_list}?highlight_pk={instance.id_cliente}&highlight_model=Cliente")
        # Notification personal de bienvenida
        if user:
            try:
                perfil_url = reverse('customlogin:perfil')
            except Exception:
                perfil_url = ''
            safe_create_notification(user=user, title="Bienvenido a Euphoria",
                                     message="Gracias por registrarte. Explora nuestras promociones.", level='success',
                                     icon='fa-sharp fa-solid fa-heart', url=perfil_url)


# Promocion: notificar cuando se crea o esté próxima a iniciarse
@receiver(post_save, sender=Promocion)
def promocion_post_save(sender, instance, created, **kwargs):
    try:
        promocion_list = reverse('apl_euphoria:promocion_lista')
    except Exception:
        promocion_list = '/promociones/'
    if created:
        safe_create_notification(user=None, title=f"Nueva promoción", message=f"{instance.descripcion[:80]}",
                                 level='success', icon='fa-sharp fa-solid fa-tag',
                                 url=f"{promocion_list}?highlight_pk={instance.id_promocion}&highlight_model=Promocion")
    else:
        # si tiene fechas, avisar cuando esté activa (no programado aquí)
        pass
