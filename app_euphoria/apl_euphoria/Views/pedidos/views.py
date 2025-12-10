# apl_euphoria/Views/pedidos/views.py

# === IMPORTS ===
from django.views.generic import ListView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, get_object_or_404
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q, Sum, F, Count
from django.db.models.functions import Coalesce
from decimal import Decimal
import json
import logging
from django.utils import timezone
from datetime import timedelta
from dal import autocomplete
from dal.autocomplete import Select2QuerySetView
from django.views import View
from django.urls import reverse
from apl_euphoria.models import Venta, DetalleVenta
from django.template.loader import render_to_string
from io import BytesIO
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags
from django.conf import settings
from xhtml2pdf import pisa
from datetime import timezone as dt_timezone

# === MODELOS ===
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


# === JSON ENCODER PARA DECIMALES ===
class DecimalEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


# ===================== LISTADO =====================
class PedidoListView(LoginRequiredMixin, ListView):
    model = PedidoCarrito
    template_name = "Pedidos/listar_pedidos.html"
    context_object_name = 'pedidos'
    paginate_by = 10  # Esto ya no se usa con DataTables, pero lo dejamos por compatibilidad

    # ELIMINAMOS EL MÉTODO get_paginate_by ya que DataTables maneja la paginación
    # def get_paginate_by(self, queryset):
    #     """Permite cambiar dinámicamente el número de registros por página"""
    #     per_page = self.request.GET.get('per_page', '10')
    #     try:
    #         return int(per_page)
    #     except ValueError:
    #         return 10

    def get_queryset(self):
        queryset = PedidoCarrito.objects.select_related('cliente').prefetch_related('detalles__producto')

        # === FILTRO VISIBILIDAD: ACTIVO / INACTIVO / TODOS (FUNCIONA PERFECTO) ===
        visibilidad = self.request.GET.get('visibilidad')

        if visibilidad == 'inactivos':
            queryset = queryset.filter(activo=False)
        elif visibilidad == 'todos':
            pass  # muestra todos sin filtro
        else:
            # Por defecto: solo activos (incluye cuando no hay parámetro)
            queryset = queryset.filter(activo=True)

        # === FILTRO POR FECHAS ===
        fecha_inicio = self.request.GET.get('fecha_inicio')
        fecha_fin = self.request.GET.get('fecha_fin')

        if fecha_inicio:
            try:
                day, month, year = map(int, fecha_inicio.split('/'))
                from_date = timezone.datetime(year, month, day, 0, 0, 0, tzinfo=dt_timezone.utc)
                queryset = queryset.filter(fecha_creacion__gte=from_date)
            except (ValueError, TypeError):
                pass

        if fecha_fin:
            try:
                day, month, year = map(int, fecha_fin.split('/'))
                to_date = timezone.datetime(year, month, day, 23, 59, 59, tzinfo=dt_timezone.utc)
                queryset = queryset.filter(fecha_creacion__lte=to_date)
            except (ValueError, TypeError):
                pass

        # === FILTRO ESTADO ENVÍO ===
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

        # === FILTRO ESTADO PAGO ===
        estado_pago = self.request.GET.get('estado_pago')
        if estado_pago:
            queryset = queryset.filter(estado_pago=estado_pago)

        # === BÚSQUEDA GENERAL ===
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

        # === ANOTACIONES + ORDEN ===
        return queryset.annotate(
            cantidad_items=Count('detalles'),
            total_calculado=Coalesce(Sum(F('detalles__cantidad') * F('detalles__precio_unitario')), Decimal('0.00'))
        ).order_by('-fecha_creacion')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Gestión de Pedidos'

        # === ENRIQUECER PEDIDOS ===
        pedidos = context['pedidos']
        pedidos_enriquecidos = []

        for pedido in pedidos:
            total = getattr(pedido, 'total_calculado', pedido.total or Decimal('0.00'))

            detalles = [
                {
                    'id': d.id,
                    'producto': {'nombre': d.producto.nombre},
                    'cantidad': float(d.cantidad),
                    'precio_unitario': float(d.precio_unitario),
                    'subtotal': float(d.cantidad * d.precio_unitario)
                } for d in pedido.detalles.all()
            ]

            pedido_completo = {
                'id': pedido.id,
                'numero_pedido': pedido.numero_pedido or f'PED{pedido.id}',
                'nombre_completo': pedido.nombre_completo or 'Sin nombre',
                'telefono': pedido.telefono or '—',
                'email': pedido.email or 'Sin correo',
                'direccion': pedido.direccion or '—',
                'direccion_secundaria': pedido.direccion_secundaria or '',
                'ciudad': pedido.ciudad or '—',
                'departamento': pedido.departamento or '—',
                'codigo_postal': pedido.codigo_postal or '',
                'notas': pedido.notas or '',
                'total': float(total),
                'fecha_creacion': pedido.fecha_creacion.strftime('%d/%m/Y H:%M'),
                'metodo_pago': pedido.metodo_pago,
                'metodo_pago_display': pedido.get_metodo_pago_display(),
                'estado_pago': pedido.estado_pago,
                'empresa_envio': pedido.empresa_envio or '',
                'numero_guia': pedido.numero_guia or '',
                'requiere_factura_fisica': pedido.requiere_factura_fisica,
            }

            pedidos_enriquecidos.append({
                'pedido': pedido,
                'total': float(total),
                'cantidad_items': pedido.cantidad_items,
                'detalles_json': json.dumps(detalles, cls=DecimalEncoder),
                'pedido_json': json.dumps(pedido_completo, cls=DecimalEncoder),
            })

        context['pedidos'] = pedidos_enriquecidos

        # === ESTADÍSTICAS ===
        todos = PedidoCarrito.objects.all()
        context['estadisticas'] = {
            'pendiente': todos.filter(estado_envio='pendiente').count(),
            'en_transito': todos.filter(estado_envio__in=['en_proceso', 'en_camino', 'en_transito']).count(),
            'entregado': todos.filter(estado_envio='entregado').count(),
            'devuelto': todos.filter(estado_envio='devuelto').count(),
            'cancelado': todos.filter(estado_envio='cancelado').count(),
        }

        # === FILTROS ACTUALES ===
        context['filter_estado_seleccionado'] = self.request.GET.get('estado', '')
        context['filter_estado_pago_seleccionado'] = self.request.GET.get('estado_pago', '')
        context['filter_q'] = self.request.GET.get('q', '')
        # Ya no incluimos 'per_page' en el contexto

        return context


# ===================== DETALLE =====================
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


# ===================== EDITAR - VERSIÓN COMBINADA Y CORREGIDA =====================
class PedidoCarritoUpdateView(LoginRequiredMixin, UpdateView):
    model = PedidoCarrito
    form_class = PedidoCarritoAdminForm
    template_name = "Pedidos/editar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar Pedido #{self.object.id}'

        # Productos disponibles con stock
        productos = Producto.objects.filter(cantidades__gt=0).values(
            'id_producto', 'nombre', 'precio', 'cantidades'
        )
        productos_list = []
        for p in productos:
            productos_list.append({
                'id_producto': p['id_producto'],
                'nombre': p['nombre'],
                'precio': float(p['precio']),
                'stock': p['cantidades']
            })
        context['productos'] = json.dumps(productos_list, cls=DecimalEncoder)

        # Detalles actuales del pedido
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

        # Campos editables según estado
        campos_editables = []
        if self.object.estado_envio == 'pendiente':
            campos_editables = ['estado_envio', 'notas', 'motivo_cancelacion', 'empresa_envio', 'numero_guia',
                                'estado_pago']
        else:
            campos_editables = ['estado_envio', 'motivo_cancelacion', 'empresa_envio', 'numero_guia', 'estado_pago']
        context['campos_editables'] = json.dumps(campos_editables)

        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                pedido = form.save(commit=False)

                # === ANTIGUO BOTÓN ANULAR (ya no se usa, pero lo dejamos por si acaso) ===
                # if self.request.POST.get('anular_pedido'):
                #     if pedido.estado_pago == 'pagado':
                #         messages.error(self.request, "No se puede anular un pedido ya pagado.")
                #         return self.form_invalid(form)
                #     pedido.anulado = True
                #     pedido.estado_pago = 'cancelado'
                #     pedido.estado_envio = 'cancelado'
                #     pedido.motivo_cancelacion = self.request.POST.get('motivo_anulacion', 'Anulado por administrador')
                #     pedido.correo_factura_enviado = True
                #     pedido.save()
                #     messages.success(self.request, f"Pedido {pedido.numero_pedido} ANULADO correctamente.")
                #     return redirect(self.get_success_url())

                # === CANCELACIÓN NORMAL (requiere motivo) ===
                if pedido.estado_envio == 'cancelado':
                    motivo = self.request.POST.get('motivo_cancelacion', '').strip()
                    if not motivo:
                        messages.error(self.request, 'Debe proporcionar un motivo de cancelación.')
                        return self.form_invalid(form)
                    pedido.motivo_cancelacion = motivo

                # === ACTUALIZAR DETALLES Y STOCK ===
                detalles_raw = self.request.POST.get('detalles_data', '[]')
                try:
                    detalles_data = json.loads(detalles_raw)
                except json.JSONDecodeError:
                    detalles_data = []

                if not detalles_data:
                    messages.error(self.request, "El pedido debe tener al menos un producto.")
                    return self.form_invalid(form)

                if self.object.estado_envio == 'pendiente':
                    # Restaurar stock de productos eliminados
                    for detalle_existente in self.object.detalles.all():
                        if not any(d.get('id') == detalle_existente.id for d in detalles_data):
                            producto = detalle_existente.producto
                            producto.cantidades += detalle_existente.cantidad
                            producto.save()

                    # Eliminar detalles antiguos y crear nuevos
                    self.object.detalles.all().delete()
                    total_nuevo = Decimal('0.00')
                    for item in detalles_data:
                        producto = Producto.objects.get(id_producto=item['producto'])
                        if item['cantidad'] > producto.cantidades:
                            raise ValueError(
                                f'Stock insuficiente para {producto.nombre}. Disponible: {producto.cantidades}')

                        DetallePedidoCarrito.objects.create(
                            pedido=pedido,
                            producto=producto,
                            cantidad=item['cantidad'],
                            precio_unitario=item['precio_unitario'],
                            subtotal=item['subtotal']
                        )
                        producto.cantidades -= item['cantidad']
                        producto.save()
                        total_nuevo += Decimal(str(item['subtotal']))
                    pedido.total = total_nuevo

                # === GUARDAR PEDIDO ===
                pedido.save()

                # === CREAR VENTA + ENVIAR FACTURA ===
                if (pedido.estado_pago == 'pagado' and
                        pedido.empresa_envio and pedido.empresa_envio.strip() and
                        pedido.numero_guia and pedido.numero_guia.strip() and
                        not pedido.correo_factura_enviado):

                    # 1. Crear venta
                    venta = Venta.objects.create(
                        cliente=pedido.cliente,
                        total=pedido.total,
                        metodo_pago=pedido.metodo_pago,
                        estado='completada',
                        origen='WEB',
                        fecha=timezone.now()
                    )
                    for det in pedido.detalles.all():
                        DetalleVenta.objects.create(
                            venta=venta,
                            producto=det.producto,
                            cantidad=det.cantidad,
                            precio_unitario=det.precio_unitario
                        )

                    # 2. Generar HTML del correo
                    html_content = render_to_string('Pedidos/emails/factura_pedido_enviado.html', {
                        'pedido': pedido,
                        'detalles': pedido.detalles.all(),
                        'now': timezone.now(),
                    })

                    # 3. Generar PDF
                    pdf_data = render_to_pdf('Pedidos/pdf/factura_pdf.html', {
                        'pedido': pedido,
                        'detalles': pedido.detalles.all(),
                        'now': timezone.now(),
                    })

                    if pdf_data:
                        # 4. Enviar correo
                        email = EmailMultiAlternatives(
                            f"¡Tu pedido #{pedido.numero_pedido} ha sido enviado! - EUPHORIA",
                            strip_tags(html_content),
                            settings.DEFAULT_FROM_EMAIL,
                            [pedido.email]
                        )
                        email.attach_alternative(html_content, "text/html")
                        email.attach(f"Factura_{pedido.numero_pedido}.pdf", pdf_data, "application/pdf")
                        email.send()

                        pedido.correo_factura_enviado = True
                        pedido.save()
                        messages.success(self.request, f"Venta creada y factura PDF enviada a {pedido.email}")
                    else:
                        messages.warning(self.request, "Venta creada pero no se pudo generar el PDF de la factura")

                messages.success(self.request, f"Pedido {pedido.numero_pedido} actualizado correctamente.")
                return redirect(self.get_success_url())

        except ValueError as e:
            logger.error(f"Error de validación: {e}")
            messages.error(self.request, str(e))
            return self.form_invalid(form)
        except Exception as e:
            logger.exception(f"Error inesperado al actualizar pedido: {e}")
            messages.error(self.request, "Ocurrió un error al guardar el pedido. Inténtalo de nuevo.")
            return self.form_invalid(form)

    def get_success_url(self):
        return f"{reverse_lazy('apl_euphoria:pedido_lista')}?t={int(timezone.now().timestamp())}"


# === VISTA ESPECIAL PARA ACTIVAR/DESACTIVAR SIN VALIDAR FORMULARIO ===
class PedidoToggleActivoView(LoginRequiredMixin, View):
    def post(self, request, pk):
        pedido = get_object_or_404(PedidoCarrito, pk=pk)

        if pedido.estado_pago == 'pagado':
            messages.error(request, "No se puede modificar un pedido ya pagado.")
            return redirect('apl_euphoria:pedido_lista')

        pedido.activo = not pedido.activo
        pedido.save()

        accion = "reactivado" if pedido.activo else "desactivado"
        messages.success(request, f"Pedido #{pedido.id} {accion} correctamente.")
        return redirect('apl_euphoria:pedido_lista')


# ===================== ELIMINAR =====================
class PedidoCarritoDeleteView(LoginRequiredMixin, DeleteView):
    model = PedidoCarrito
    template_name = "Pedidos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        pedido_id = self.object.id

        try:
            with transaction.atomic():
                # Devolvemos el stock siempre
                for detalle in self.object.detalles.all():
                    producto = detalle.producto
                    producto.cantidades += detalle.cantidad
                    producto.save(update_fields=['cantidades'])

                # Eliminamos el pedido sin ninguna restricción
                self.object.delete()

                messages.success(
                    request,
                    f'¡Pedido #{pedido_id} eliminado correctamente y stock devuelto!'
                )
                return redirect(self.success_url)

        except Exception as e:
            logger.exception(f"Error al eliminar pedido {pedido_id}: {e}")
            messages.error(
                request,
                f'Error al eliminar el pedido #{pedido_id}: {str(e)}'
            )
            return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Pedido'
        return context


# ===================== AUTOCOMPLETES =====================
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


# ===================== JSON VIEW PARA PEDIDOS =====================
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

        detalles = [
            {
                'id': d.id,
                'producto': {'nombre': d.producto.nombre},
                'cantidad': float(d.cantidad),
                'precio_unitario': float(d.precio_unitario),
                'subtotal': float(d.cantidad * d.precio_unitario)
            } for d in pedido.detalles.all()
        ]

        pedido_completo = {
            'id': pedido.id,
            'numero_pedido': getattr(pedido, 'numero_pedido', f'PED{pedido.id}'),
            'nombre_completo': pedido.cliente.nombre_completo if pedido.cliente else getattr(pedido, 'nombre_completo',
                                                                                             '') or '',
            'telefono': pedido.telefono or (pedido.cliente.telefono if getattr(pedido, 'cliente', None) else ''),
            'email': pedido.email or (pedido.cliente.email if getattr(pedido, 'cliente', None) else ''),
            'direccion': pedido.direccion or '',
            'direccion_secundaria': pedido.direccion_secundaria or '',
            'ciudad': pedido.ciudad or '',
            'departamento': pedido.departamento or '',
            'codigo_postal': pedido.codigo_postal or '',
            'notas': pedido.notas or '',
            'total': float(total),
            'fecha_creacion': pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M') if pedido.fecha_creacion else '',
            'metodo_pago': pedido.metodo_pago,
            'metodo_pago_display': pedido.get_metodo_pago_display() if hasattr(pedido, 'get_metodo_pago_display') else (
                        pedido.metodo_pago or ''),
            'estado_pago': pedido.estado_pago,
            'empresa_envio': pedido.empresa_envio or '',
            'numero_guia': pedido.numero_guia or '',
            'requiere_factura_fisica': pedido.requiere_factura_fisica,  # ✅ AGREGADO
        }

        return JsonResponse({
            'pedido': pedido_completo,
            'detalles': detalles
        }, encoder=DecimalEncoder)
