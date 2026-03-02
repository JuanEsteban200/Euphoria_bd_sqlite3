# apl_euphoria/Views/pedidos/views.py
from django.views.generic import ListView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, get_object_or_404
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.db import transaction
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q, Sum, F, Count
from django.db.models.functions import Coalesce
from decimal import Decimal
import json
import logging
from django.utils import timezone
from dal import autocomplete
from dal.autocomplete import Select2QuerySetView
from django.views import View
from django.urls import reverse
from apl_euphoria.models import Venta, DetalleVenta, Factura
from django.template.loader import render_to_string
from io import BytesIO
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags
from django.conf import settings
from xhtml2pdf import pisa
import time
import os
from apl_euphoria.Views.ventas.views import crear_pago_desde_pedido

from apl_euphoria.models import Cliente, Vendedor, MetodoPago, Estado, Producto
from carrito.models import PedidoCarrito, DetallePedidoCarrito
from carrito.forms import PedidoCarritoAdminForm

logger = logging.getLogger(__name__)


def render_to_pdf(template_src, context_dict={}):
    template = render_to_string(template_src, context_dict)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(template.encode("UTF-8")), result)
    if not pdf.err:
        return result.getvalue()
    return None


class DecimalEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


# ==================================================================
# VERIFICAR STOCK — endpoint AJAX
# ==================================================================
@login_required
def verificar_stock_pedido(request, pk):
    """
    Verifica si todos los productos del pedido tienen stock suficiente.
    Devuelve JSON: ok=True si hay stock, o lista de problemas.
    Acepta GET (usa datos en DB) o POST con JSON {"detalles": [{"producto": id, "cantidad": n}, ...]} para validar contra
    la lista enviada por el cliente (útil cuando el usuario eliminó productos en la UI pero aún no guardó en servidor).
    """
    pedido = get_object_or_404(PedidoCarrito, pk=pk)
    problemas = []

    # Si viene un POST con detalles en JSON, validar contra esos datos en vez de la DB
    detalles_a_validar = None
    if request.method == 'POST':
        try:
            payload = json.loads(request.body.decode('utf-8') or '{}')
            detalles_a_validar = payload.get('detalles')
        except Exception:
            detalles_a_validar = None

    if detalles_a_validar is None:
        # Validación tradicional usando los detalles almacenados en DB
        for detalle in pedido.detalles.select_related('producto').all():
            disponible = detalle.producto.cantidades
            if disponible < detalle.cantidad:
                problemas.append({
                    'producto': detalle.producto.nombre,
                    'solicitado': detalle.cantidad,
                    'disponible': disponible,
                    'detalle_id': detalle.id,
                })
    else:
        # Validar contra la lista enviada por el cliente
        for item in detalles_a_validar:
            try:
                prod_id = item.get('producto')
                solicitado = int(item.get('cantidad', 0))
            except Exception:
                continue
            try:
                producto = Producto.objects.get(id_producto=prod_id)
                disponible = producto.cantidades
                nombre = producto.nombre
            except Producto.DoesNotExist:
                disponible = 0
                nombre = f'Producto ({prod_id})'

            if disponible < solicitado:
                problemas.append({
                    'producto': nombre,
                    'solicitado': solicitado,
                    'disponible': disponible,
                    'detalle_id': None,
                })

    if problemas:
        return JsonResponse({'ok': False, 'problemas': problemas})
    return JsonResponse({'ok': True})


# ==================================================================
# ⭐ NUEVO: ELIMINAR PRODUCTOS SIN STOCK Y APROBAR — Opción B
# ==================================================================
@login_required
def eliminar_productos_sin_stock(request, pk):
    """
    Opción B: elimina los detalles del pedido cuyos productos no tienen
    stock suficiente, descuenta stock de los que sí tienen, recalcula
    el total y marca el pedido como 'pagado'.
    """
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'Método no permitido'}, status=405)

    pedido = get_object_or_404(PedidoCarrito, pk=pk)

    if pedido.estado_pago == 'pagado':
        return JsonResponse({'ok': False, 'error': 'El pedido ya está pagado'}, status=400)

    try:
        with transaction.atomic():
            eliminados_nombres = []
            detalles_ok = []

            # Clasificar: sin stock vs con stock
            for detalle in pedido.detalles.select_related('producto').all():
                if detalle.producto.cantidades < detalle.cantidad:
                    eliminados_nombres.append(detalle.producto.nombre)
                    detalle.delete()
                else:
                    detalles_ok.append(detalle)

            if not detalles_ok:
                return JsonResponse({
                    'ok': False,
                    'error': 'Todos los productos del pedido están sin stock. No se puede aprobar.'
                }, status=400)

            # Descontar stock de los productos con stock OK y calcular nuevo total
            nuevo_total = Decimal('0.00')
            for detalle in detalles_ok:
                detalle.producto.cantidades -= detalle.cantidad
                detalle.producto.save(update_fields=['cantidades'])
                subtotal = detalle.subtotal or (detalle.cantidad * detalle.precio_unitario)
                nuevo_total += subtotal

            # Actualizar pedido
            pedido.total = nuevo_total
            pedido.estado_pago = 'pagado'

            # Aplicar campos editables enviados desde el formulario
            for campo in ['estado_envio', 'notas', 'empresa_envio', 'numero_guia']:
                valor = request.POST.get(campo)
                if valor is not None:
                    setattr(pedido, campo, valor)

            pedido.save()

            # Programar la generación de factura después del commit, sin notificar al usuario
            def _generar_factura_post_commit():
                try:
                    generar_factura_automatica_pedido(pedido, request=None, notify=False)
                except Exception as e:
                    logger.exception(f"Error al generar factura post-commit (eliminar_sin_stock): {e}")

            transaction.on_commit(_generar_factura_post_commit)

            # Pago post-commit
            def _crear_pago_post_commit():
                try:
                    import django.contrib.messages as messages_mod
                    _noop = lambda *a, **k: None
                    orig_s = messages_mod.success
                    orig_i = messages_mod.info
                    orig_w = messages_mod.warning
                    messages_mod.success = messages_mod.info = messages_mod.warning = _noop
                    try:
                        crear_pago_desde_pedido(pedido, request)
                    finally:
                        messages_mod.success = orig_s
                        messages_mod.info = orig_i
                        messages_mod.warning = orig_w
                except Exception as e:
                    logger.exception(f"Error creando pago post-commit (eliminar_sin_stock): {e}")

            transaction.on_commit(_crear_pago_post_commit)

        redirect_url = reverse('apl_euphoria:pedido_lista')

        return JsonResponse({
            'ok': True,
            'mensaje': f'Se eliminaron {len(eliminados_nombres)} producto(s) sin stock y el pedido fue aprobado.',
            'eliminados': len(eliminados_nombres),
            'eliminados_nombres': eliminados_nombres,
            'nuevo_total': float(nuevo_total),
            'redirect_url': redirect_url,
        })

    except Exception as e:
        logger.exception(f"Error en eliminar_productos_sin_stock para pedido {pk}: {e}")
        return JsonResponse({'ok': False, 'error': str(e)}, status=500)



# ==================================================================
# CORREO DE ACTUALIZACIÓN AL CLIENTE
# ==================================================================
def _enviar_correo_actualizacion_pedido(pedido, request=None):
    """
    Envía correo al cliente cuando cambia estado_envio, guía o empresa.
    Usa correo_enviado_con_factura.html y adjunta PDF si existe.
    """
    try:
        # Email destino
        email_destino = getattr(pedido, 'email', '') or ''
        if not email_destino:
            cliente = getattr(pedido, 'cliente', None)
            if cliente:
                user = getattr(cliente, 'user', None)
                email_destino = (getattr(user, 'email', '') or
                                 getattr(cliente, 'email', '') or '')
        if not email_destino:
            logger.warning(f"Pedido #{pedido.id}: sin email, no se envía correo.")
            return False

        # Asunto según estado
        estado_envio = getattr(pedido, 'estado_envio', '') or ''
        estado_pago  = getattr(pedido, 'estado_pago',  '') or ''
        if estado_envio == 'entregado':
            asunto = f"✅ Tu pedido #{pedido.numero_pedido} fue entregado - EUPHORIA"
        elif estado_envio in ('enviado', 'en_transito'):
            asunto = f"📦 Tu pedido #{pedido.numero_pedido} ya va en camino - EUPHORIA"
        elif estado_envio == 'cancelado':
            asunto = f"❌ Tu pedido #{pedido.numero_pedido} fue cancelado - EUPHORIA"
        elif estado_pago == 'pagado':
            asunto = f"✅ Pago confirmado para tu pedido #{pedido.numero_pedido} - EUPHORIA"
        else:
            asunto = f"📋 Actualización de tu pedido #{pedido.numero_pedido} - EUPHORIA"

        # Renderizar con el template oficial (P mayúscula — Docker/Linux)
        context = {
            'pedido':        pedido,
            'detalles':      pedido.detalles.select_related('producto').all(),
            'es_reenvio':    False,
            'es_envio_guia': True,
            'now':           timezone.now(),
        }
        html_correo = render_to_string('Pedidos/correo_enviado_con_factura.html', context)
        texto_plano = strip_tags(html_correo)

        msg = EmailMultiAlternatives(
            subject=asunto,
            body=texto_plano,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[email_destino],
        )
        msg.attach_alternative(html_correo, "text/html")

        # Adjuntar PDF si existe factura para este pedido
        pdf_adjuntado = False
        try:
            venta = Venta.objects.filter(id_pedido_web=pedido).first()
            if venta:
                from apl_euphoria.views import generar_factura_pedido_web_pdf_bytes
                pdf_bytes = generar_factura_pedido_web_pdf_bytes(venta.id_venta)
                if pdf_bytes:
                    msg.attach(f"Factura_{pedido.numero_pedido}.pdf", pdf_bytes, 'application/pdf')
                    pdf_adjuntado = True
        except Exception as pdf_err:
            logger.warning(f"No se pudo adjuntar PDF: {pdf_err}")

        msg.send(fail_silently=False)

        if getattr(pedido, 'numero_guia', None):
            PedidoCarrito.objects.filter(pk=pedido.pk).update(guia_enviada=True)

        logger.info(
            f"Correo {'con PDF' if pdf_adjuntado else 'sin PDF'} enviado "
            f"a {email_destino} — pedido #{pedido.numero_pedido}"
        )
        if request:
            messages.success(request, f'✅ Correo enviado a {email_destino}')
        return True

    except Exception as e:
        logger.exception(f"Error correo actualización pedido #{getattr(pedido,'id','?')}: {e}")
        if request:
            messages.warning(request, f'⚠️ No se pudo enviar correo al cliente: {e}')
        return False


# ==================================================================
# GENERAR FACTURA AUTOMÁTICA PARA PEDIDOS
# ==================================================================
def generar_factura_automatica_pedido(pedido, request=None, notify=True):
    try:
        venta_asociada = Venta.objects.filter(id_pedido_web=pedido).first()
        if not venta_asociada:
            venta_asociada = Venta.objects.create(
                id_vendedor=None,
                id_cliente=getattr(pedido, 'cliente', None),
                metodo_pago=getattr(pedido, 'metodo_pago', ''),
                total=getattr(pedido, 'total', Decimal('0.00')),
                fecha=timezone.now().date(),
                estado_pago='PA',
                id_pedido_web=pedido
            )
            pedido.venta_generada = True
            pedido.save(update_fields=['venta_generada'])

        factura_existente = Factura.objects.select_related(
            'venta', 'venta__id_pedido_web', 'venta__id_cliente', 'venta__id_cliente__user'
        ).filter(venta=venta_asociada).first()
        if factura_existente:
            # Factura ya existe — actualizar total si cambió y enviar correo igual
            try:
                total_pedido = getattr(pedido, 'total', Decimal('0.00'))
                if getattr(factura_existente, 'total', Decimal('0.00')) != total_pedido:
                    factura_existente.total = total_pedido
                    factura_existente.subtotal = total_pedido
                    factura_existente.save(update_fields=['total', 'subtotal'])
            except Exception:
                logger.exception('Error actualizando factura existente')
            # Enviar correo (enviar_factura_pedido_web_por_email rastrea el email si está vacío)
            try:
                from apl_euphoria.Views.facturas.views import enviar_factura_pedido_web_por_email
                enviar_factura_pedido_web_por_email(factura_existente, request=request, es_reenvio=False)
            except Exception as e:
                logger.exception(f"Error enviando correo factura existente: {e}")
            return factura_existente

        cliente = getattr(pedido, 'cliente', None)
        nombre_cliente = cliente.nombre_completo if cliente else getattr(pedido, 'nombre_completo', 'Cliente no registrado')
        email = None
        if hasattr(pedido, 'email') and pedido.email:
            email = pedido.email
        elif cliente:
            email = getattr(cliente, 'email', None) or getattr(getattr(cliente, 'user', None), 'email', None)

        identificacion = ''
        if cliente:
            identificacion = getattr(cliente, 'identificacion', '') or getattr(cliente, 'numero_documento', '') or ''

        total_pedido = getattr(pedido, 'total', Decimal('0.00'))
        subtotal = (total_pedido / Decimal('1.19')) if total_pedido else Decimal('0.00')
        impuesto = total_pedido - subtotal

        ultima_factura = Factura.objects.order_by('-id_factura').first()
        if ultima_factura and getattr(ultima_factura, 'numero_factura', None):
            try:
                ultimo_numero = int(ultima_factura.numero_factura.split('-')[-1])
                nuevo_numero = f"FACT-{ultimo_numero + 1:04d}"
            except Exception:
                nuevo_numero = f"FACT-{Factura.objects.count() + 1:04d}"
        else:
            nuevo_numero = "FACT-0001"

        factura = Factura.objects.create(
            venta=venta_asociada,
            numero_factura=nuevo_numero,
            nombre_cliente=nombre_cliente,
            identificacion=identificacion,
            email=email,
            subtotal=subtotal,
            impuesto=impuesto,
            total=total_pedido,
            fecha_emision=timezone.now(),
            estado='completada'
        )

        def _enviar_factura_post_commit():
            try:
                if factura.email:
                    from apl_euphoria.Views.facturas.views import enviar_factura_pedido_web_por_email
                    enviar_factura_pedido_web_por_email(factura, request=request, es_reenvio=False)
            except Exception as e:
                logger.exception(f"Error enviando factura por correo tras commit: {e}")

        transaction.on_commit(_enviar_factura_post_commit)

        if notify and request:
            messages.info(request, f'Factura {nuevo_numero} generada automáticamente para pedido #{pedido.id}')

        return factura

    except Exception as e:
        logger.exception(f"Error al generar factura automática para pedido {getattr(pedido, 'id', 'N/A')}: {e}")
        if request:
            messages.error(request, f'Error al generar factura automática para pedido: {str(e)}')
        return None


# ==================================================================
# LISTADO
# ==================================================================
class PedidoListView(LoginRequiredMixin, ListView):
    model = PedidoCarrito
    template_name = "Pedidos/listar_pedidos.html"
    context_object_name = 'pedidos'
    paginate_by = 10

    def get_paginate_by(self, queryset):
        per_page = self.request.GET.get('per_page', '10')
        try:
            return int(per_page)
        except ValueError:
            return 10

    def get_queryset(self):
        queryset = PedidoCarrito.objects.select_related('cliente').prefetch_related('detalles__producto')

        visibilidad = self.request.GET.get('visibilidad')
        if visibilidad == 'inactivos':
            queryset = queryset.filter(activo=False)
        elif visibilidad == 'todos':
            pass
        else:
            queryset = queryset.filter(activo=True)

        fecha_inicio = self.request.GET.get('fecha_inicio')
        fecha_fin = self.request.GET.get('fecha_fin')

        if fecha_inicio:
            try:
                if '-' in fecha_inicio:
                    year, month, day = map(int, fecha_inicio.split('-'))
                elif '/' in fecha_inicio:
                    day, month, year = map(int, fecha_inicio.split('/'))
                else:
                    raise ValueError("Formato de fecha no reconocido")
                from_date = timezone.make_aware(timezone.datetime(year, month, day, 0, 0, 0), timezone.get_current_timezone())
                queryset = queryset.filter(fecha_creacion__gte=from_date)
            except (ValueError, TypeError, AttributeError):
                pass

        if fecha_fin:
            try:
                if '-' in fecha_fin:
                    year, month, day = map(int, fecha_fin.split('-'))
                elif '/' in fecha_fin:
                    day, month, year = map(int, fecha_fin.split('/'))
                else:
                    raise ValueError("Formato de fecha no reconocido")
                to_date = timezone.make_aware(timezone.datetime(year, month, day, 23, 59, 59), timezone.get_current_timezone())
                queryset = queryset.filter(fecha_creacion__lte=to_date)
            except (ValueError, TypeError, AttributeError):
                pass

        estado = self.request.GET.get('estado')
        if estado:
            mapping = {
                'pendiente': 'pendiente',
                'en_transito': ['en_proceso', 'en_camino', 'en_transito'],
                'entregado': 'entregado',
                'devuelto': 'devuelto',
                'cancelado': 'cancelado',
            }
            valor = mapping.get(estado)
            if isinstance(valor, list):
                queryset = queryset.filter(estado_envio__in=valor)
            elif valor:
                queryset = queryset.filter(estado_envio=valor)

        estado_pago = self.request.GET.get('estado_pago')
        if estado_pago:
            queryset = queryset.filter(estado_pago=estado_pago)

        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                Q(id__icontains=q) |
                Q(cliente__nombre_completo__icontains=q) |
                Q(telefono__icontains=q) |
                Q(email__icontains=q) |
                Q(empresa_envio__icontains=q) |
                Q(numero_guia__icontains=q) |
                Q(metodo_pago__icontains=q)
            )

        return queryset.annotate(
            cantidad_items=Count('detalles'),
            total_calculado=Coalesce(Sum(F('detalles__cantidad') * F('detalles__precio_unitario')), Decimal('0.00'))
        ).order_by('-fecha_creacion')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Gestión de Pedidos'

        pedidos_enriquecidos = []
        for pedido in context['pedidos']:
            total = getattr(pedido, 'total_calculado', pedido.total or Decimal('0.00'))
            pedidos_enriquecidos.append({
                'pedido': pedido,
                'total': float(total),
                'cantidad_items': getattr(pedido, 'cantidad_items', 0),
            })
        context['pedidos'] = pedidos_enriquecidos

        todos = PedidoCarrito.objects.all()
        context['estadisticas'] = {
            'pendiente': todos.filter(estado_envio='pendiente').count(),
            'en_transito': todos.filter(estado_envio__in=['en_proceso', 'en_camino', 'en_transito']).count(),
            'entregado': todos.filter(estado_envio='entregado').count(),
            'devuelto': todos.filter(estado_envio='devuelto').count(),
            'cancelado': todos.filter(estado_envio='cancelado').count(),
        }

        context['filter_estado_seleccionado'] = self.request.GET.get('estado', '')
        context['filter_estado_pago_seleccionado'] = self.request.GET.get('estado_pago', '')
        context['filter_q'] = self.request.GET.get('q', '')
        context['per_page'] = self.request.GET.get('per_page', '10')

        fecha_inicio = self.request.GET.get('fecha_inicio', '')
        fecha_fin = self.request.GET.get('fecha_fin', '')

        context['fecha_inicio_formateada'] = fecha_inicio
        context['fecha_fin_formateada'] = fecha_fin

        if fecha_inicio and '/' in fecha_inicio:
            try:
                day, month, year = map(int, fecha_inicio.split('/'))
                context['fecha_inicio_formateada'] = f"{year:04d}-{month:02d}-{day:02d}"
            except Exception:
                pass

        if fecha_fin and '/' in fecha_fin:
            try:
                day, month, year = map(int, fecha_fin.split('/'))
                context['fecha_fin_formateada'] = f"{year:04d}-{month:02d}-{day:02d}"
            except Exception:
                pass

        if any([self.request.GET.get(f) for f in ['estado', 'estado_pago', 'fecha_inicio', 'fecha_fin']]):
            context['filtros_aplicados'] = True

        return context


# ==================================================================
# DETALLE
# ==================================================================
class PedidoDetailView(LoginRequiredMixin, DetailView):
    model = PedidoCarrito
    template_name = "Pedidos/detalle_pedido.html"
    context_object_name = 'pedido'
    pk_url_kwarg = 'pk'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Pedido #{self.object.id}'
        context['detalles'] = self.object.detalles.select_related('producto').all()
        context['total'] = self.object.total or Decimal('0.00')
        return context


# ==================================================================
# EDITAR PEDIDO
# ==================================================================
class PedidoCarritoUpdateView(LoginRequiredMixin, UpdateView):
    model = PedidoCarrito
    form_class = PedidoCarritoAdminForm
    template_name = "Pedidos/editar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar Pedido #{self.object.id}'

        productos = Producto.objects.filter(cantidades__gt=0).values('id_producto', 'nombre', 'precio', 'cantidades')
        context['productos'] = json.dumps([{
            'id_producto': p['id_producto'],
            'nombre': p['nombre'],
            'precio': float(p['precio']),
            'stock': p['cantidades']
        } for p in productos], cls=DecimalEncoder)

        if self.object.pk:
            detalles = self.object.detalles.all().select_related('producto')
            context['detalles_existentes'] = json.dumps([{
                'id': d.id,
                'producto': d.producto.id_producto,
                'nombre': d.producto.nombre,
                'cantidad': float(d.cantidad),
                'precio_unitario': float(d.precio_unitario),
                'subtotal': float(d.subtotal or (d.cantidad * d.precio_unitario))
            } for d in detalles], cls=DecimalEncoder)
        else:
            context['detalles_existentes'] = json.dumps([], cls=DecimalEncoder)

        campos_editables = ['estado_envio', 'notas', 'motivo_cancelacion', 'empresa_envio', 'numero_guia']
        # No permitir editar el campo estado_pago si el pedido ya fue marcado como 'pagado'
        if getattr(self.object, 'estado_pago', None) != 'pagado':
            campos_editables.append('estado_pago')
        if self.object.estado_envio == 'pendiente':
            campos_editables.append('detalles')
        context['campos_editables'] = json.dumps(campos_editables)

        # ⭐ URLs para los 2 endpoints de stock
        context['url_verificar_stock'] = reverse(
            'apl_euphoria:verificar_stock_pedido', kwargs={'pk': self.object.pk}
        )
        context['url_eliminar_sin_stock'] = reverse(
            'apl_euphoria:eliminar_productos_sin_stock', kwargs={'pk': self.object.pk}
        )

        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                pedido = form.save(commit=False)

                # Capturar estado ANTERIOR de todos los campos relevantes
                pedido_ant           = PedidoCarrito.objects.get(pk=pedido.pk)
                estado_pago_anterior = pedido_ant.estado_pago
                estado_envio_ant     = pedido_ant.estado_envio or ''
                guia_ant             = pedido_ant.numero_guia or ''
                empresa_ant          = pedido_ant.empresa_envio or ''

                if pedido.estado_envio == 'cancelado':
                    motivo = self.request.POST.get('motivo_cancelacion', '').strip()
                    if not motivo:
                        messages.error(self.request, 'Debe proporcionar un motivo de cancelación.')
                        return self.form_invalid(form)
                    pedido.motivo_cancelacion = motivo

                posted_estado_pago = (self.request.POST.get('estado_pago') or '').strip()
                if estado_pago_anterior == 'pagado' and posted_estado_pago and posted_estado_pago != 'pagado':
                    messages.error(self.request, 'No se puede modificar el estado de pago de un pedido ya pagado.')
                    return self.form_invalid(form)

                detalles_raw = self.request.POST.get('detalles_data', '[]')
                try:
                    detalles_data = json.loads(detalles_raw)
                except Exception:
                    detalles_data = []

                if not detalles_data:
                    messages.error(self.request, "El pedido debe tener al menos un producto.")
                    return self.form_invalid(form)

                # Validar stock si cambia a pagado
                if estado_pago_anterior != 'pagado' and pedido.estado_pago == 'pagado':
                    problemas_stock = []
                    for item in detalles_data:
                        try:
                            producto = Producto.objects.get(id_producto=item['producto'])
                        except Producto.DoesNotExist:
                            problemas_stock.append(f"Producto {item.get('producto')} no encontrado")
                            continue
                        if producto.cantidades < int(item.get('cantidad', 0)):
                            problemas_stock.append(
                                f"'{producto.nombre}': disponible {producto.cantidades}, "
                                f"solicitado {item.get('cantidad')}"
                            )
                    if problemas_stock:
                        messages.error(self.request,
                            f"⚠️ Stock insuficiente: {' | '.join(problemas_stock)}.")
                        return self.form_invalid(form)

                # Persistir detalles
                try:
                    self.object.detalles.all().delete()
                    nuevo_total = Decimal('0.00')
                    detalles_creados = []
                    for item in detalles_data:
                        producto = Producto.objects.get(id_producto=item['producto'])
                        cantidad = int(item.get('cantidad', 0))
                        precio_unitario = Decimal(str(item.get('precio_unitario', producto.precio)))
                        subtotal = precio_unitario * Decimal(cantidad)
                        det = DetallePedidoCarrito.objects.create(
                            pedido=pedido, producto=producto,
                            cantidad=cantidad, precio_unitario=precio_unitario, subtotal=subtotal
                        )
                        detalles_creados.append(det)
                        nuevo_total += subtotal

                    if estado_pago_anterior != 'pagado' and pedido.estado_pago == 'pagado':
                        for det in detalles_creados:
                            det.producto.cantidades -= det.cantidad
                            det.producto.save(update_fields=['cantidades'])

                    pedido.total = nuevo_total
                except Exception as e:
                    logger.exception(f"Error actualizando detalles: {e}")
                    messages.error(self.request, 'Error al actualizar los detalles del pedido.')
                    return self.form_invalid(form)

                for campo in ['estado_envio', 'notas', 'empresa_envio', 'numero_guia']:
                    valor = self.request.POST.get(campo)
                    if valor is not None:
                        setattr(pedido, campo, valor)

                pedido.save()

                # ── Detectar qué cambió ───────────────────────────────────
                paso_a_pagado    = (estado_pago_anterior != 'pagado'
                                    and (pedido.estado_pago or '') == 'pagado')
                cambio_envio     = (pedido.estado_envio or '') != estado_envio_ant
                cambio_guia      = bool(pedido.numero_guia) and (pedido.numero_guia or '') != guia_ant
                cambio_empresa   = bool(pedido.empresa_envio) and (pedido.empresa_envio or '') != empresa_ant
                hay_cambio_envio = cambio_envio or cambio_guia or cambio_empresa

                # Capturar pk para recargar objeto fresco en los callbacks
                _pedido_pk  = pedido.pk
                _request    = self.request

                # ── 1) Pagado → factura (que incluye envío de correo) + pago ─
                if paso_a_pagado:
                    def _factura(pk=_pedido_pk, req=_request):
                        try:
                            from carrito.models import PedidoCarrito as PC
                            p = PC.objects.get(pk=pk)
                            generar_factura_automatica_pedido(p, request=req, notify=True)
                        except Exception as e:
                            logger.exception(f"Error factura post-commit: {e}")
                    transaction.on_commit(_factura)

                    def _pago(pk=_pedido_pk, req=_request):
                        try:
                            import django.contrib.messages as mm
                            _noop = lambda *a, **k: None
                            orig_s, orig_i, orig_w = mm.success, mm.info, mm.warning
                            mm.success = mm.info = mm.warning = _noop
                            try:
                                from carrito.models import PedidoCarrito as PC
                                p = PC.objects.get(pk=pk)
                                crear_pago_desde_pedido(p, req)
                            finally:
                                mm.success, mm.info, mm.warning = orig_s, orig_i, orig_w
                        except Exception as e:
                            logger.exception(f"Error pago post-commit: {e}")
                    transaction.on_commit(_pago)

                # ── 2) Cambio estado/guía/empresa → correo con PDF ────────
                # Se envía SIEMPRE que haya cambio relevante, incluso si también
                # se marcó como pagado (generar_factura lo envía, pero solo si
                # la factura es nueva; si ya existía, _enviar_correo_actualizacion
                # también lo cubre por si acaso)
                if hay_cambio_envio:
                    def _correo(pk=_pedido_pk, req=_request):
                        try:
                            from carrito.models import PedidoCarrito as PC
                            p = PC.objects.get(pk=pk)
                            _enviar_correo_actualizacion_pedido(p, req)
                        except Exception as e:
                            logger.exception(f"Error correo actualización: {e}")
                    transaction.on_commit(_correo)

                messages.success(self.request, "Pedido actualizado correctamente.")
                return redirect(self.get_success_url())

        except Exception as e:
            logger.exception(f"Error grave actualizando pedido: {e}")
            messages.error(self.request, "Error inesperado al actualizar el pedido.")
            return self.form_invalid(form)

    def get_success_url(self):
        return f"{reverse_lazy('apl_euphoria:pedido_lista')}?t={int(time.time())}"


# ==================================================================
# CREAR VENTA DESDE PEDIDO
# ==================================================================
def crear_venta_desde_pedido(pedido_carrito):
    if pedido_carrito.venta_generada:
        return
    with transaction.atomic():
        ultima_venta = Venta.objects.all().order_by('-id_venta').first()
        num = (ultima_venta.id_venta + 1) if ultima_venta else 1
        numero_factura = f"F-{str(num).zfill(6)}"
        venta = Venta.objects.create(
            id_vendedor=None,
            id_cliente=pedido_carrito.cliente,
            metodo_pago=pedido_carrito.metodo_pago,
            total=pedido_carrito.total,
            fecha=timezone.now().date(),
            id_pedido_web=pedido_carrito
        )
        for detalle_pedido in pedido_carrito.detalles.all():
            DetalleVenta.objects.create(
                venta=venta,
                producto=detalle_pedido.producto,
                cantidad=detalle_pedido.cantidad,
                precio_unitario=detalle_pedido.precio_unitario,
                subtotal=detalle_pedido.subtotal or (detalle_pedido.cantidad * detalle_pedido.precio_unitario)
            )
        pedido_carrito.venta_generada = True
        pedido_carrito.numero_factura = numero_factura
        pedido_carrito.fecha_facturacion = timezone.now()
        pedido_carrito.guia_enviada = True
        pedido_carrito.save(update_fields=['venta_generada', 'numero_factura', 'fecha_facturacion', 'guia_enviada'])


# ==================================================================
# ACTIVAR / DESACTIVAR
# ==================================================================
class PedidoToggleActivoView(LoginRequiredMixin, View):
    def post(self, request, pk):
        pedido = get_object_or_404(PedidoCarrito, pk=pk)
        pedido.activo = not pedido.activo
        pedido.save(update_fields=['activo'])
        accion = "reactivado" if pedido.activo else "desactivado"
        messages.success(request, f'Pedido #{pedido.id} {accion} correctamente.')
        return redirect('apl_euphoria:pedido_lista')


# ==================================================================
# ELIMINAR
# ==================================================================
class PedidoCarritoDeleteView(LoginRequiredMixin, DeleteView):
    model = PedidoCarrito
    template_name = "Pedidos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        pedido_id = self.object.id
        try:
            with transaction.atomic():
                if self.object.estado_pago == 'pagado':
                    for detalle in self.object.detalles.all():
                        producto = detalle.producto
                        producto.cantidades += detalle.cantidad
                        producto.save(update_fields=['cantidades'])
                self.object.delete()
                messages.success(request, f'¡Pedido #{pedido_id} eliminado correctamente!')
                return redirect(self.success_url)
        except Exception as e:
            logger.exception(f"Error al eliminar pedido {pedido_id}: {e}")
            messages.error(request, f'Error al eliminar el pedido #{pedido_id}: {str(e)}')
            return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Pedido'
        return context


# ==================================================================
# AUTOCOMPLETES
# ==================================================================
class ClienteAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Cliente.objects.all().order_by('nombre_completo')
        if self.q:
            qs = qs.filter(nombre_completo__icontains=self.q)
        return qs


class VendedorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Vendedor.objects.filter(estado='A').order_by('nombre_completo')
        if self.q:
            qs = qs.filter(nombre_completo__icontains=self.q)
        return qs


class EstadoAutocomplete(Select2QuerySetView):
    def get_queryset(self):
        qs = Estado.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


class MetodoPagoAutocomplete(Select2QuerySetView):
    def get_queryset(self):
        qs = MetodoPago.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


# ==================================================================
# JSON VIEW PARA PEDIDOS
# ==================================================================
class PedidoJSONView(LoginRequiredMixin, View):
    def get(self, request, pk, *args, **kwargs):
        pedido = get_object_or_404(
            PedidoCarrito.objects.select_related('cliente').prefetch_related('detalles__producto'),
            pk=pk
        )
        total = getattr(pedido, 'total', None) or \
                pedido.detalles.aggregate(
                    total=Coalesce(Sum(F('cantidad') * F('precio_unitario')), Decimal('0.00'))
                )['total'] or Decimal('0.00')

        detalles = [{
            'id': d.id,
            'producto': {'nombre': d.producto.nombre},
            'cantidad': float(d.cantidad),
            'precio_unitario': float(d.precio_unitario),
            'subtotal': float(d.cantidad * d.precio_unitario)
        } for d in pedido.detalles.all()]

        pedido_completo = {
            'id': pedido.id,
            'numero_pedido': getattr(pedido, 'numero_pedido', f'PED{pedido.id}'),
            'nombre_completo': pedido.cliente.nombre_completo if pedido.cliente else getattr(pedido, 'nombre_completo', '') or '',
            'telefono': pedido.telefono or '',
            'email': pedido.email or '',
            'direccion': pedido.direccion or '',
            'direccion_secundaria': pedido.direccion_secundaria or '',
            'departamento': pedido.departamento or '',
            'municipio': pedido.municipio or '',
            'codigo_postal': pedido.codigo_postal or '',
            'notas': pedido.notas or '',
            'total': float(total),
            'fecha_creacion': pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M') if pedido.fecha_creacion else '',
            'metodo_pago': pedido.metodo_pago,
            'metodo_pago_display': pedido.get_metodo_pago_display() if hasattr(pedido, 'get_metodo_pago_display') else (pedido.metodo_pago or ''),
            'estado_pago': pedido.estado_pago,
            'empresa_envio': pedido.empresa_envio or '',
            'numero_guia': pedido.numero_guia or '',
            'requiere_factura_fisica': pedido.requiere_factura_fisica,
        }

        return JsonResponse({'pedido': pedido_completo, 'detalles': detalles}, encoder=DecimalEncoder)

