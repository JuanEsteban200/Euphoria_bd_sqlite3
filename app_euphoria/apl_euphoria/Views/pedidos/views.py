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

# === MODELOS ===
from apl_euphoria.models import Cliente, Vendedor, MetodoPago, Estado, Producto
from carrito.models import PedidoCarrito, DetallePedidoCarrito
from carrito.forms import PedidoCarritoAdminForm

logger = logging.getLogger(__name__)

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
    paginate_by = 10  # Valor por defecto

    def get_paginate_by(self, queryset):
        """Permite cambiar dinámicamente el número de registros por página"""
        per_page = self.request.GET.get('per_page', '10')
        try:
            return int(per_page)
        except ValueError:
            return 10

    def get_queryset(self):
        # Base: optimizado
        queryset = PedidoCarrito.objects.select_related('cliente').prefetch_related('detalles__producto')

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

        # === FILTRO ESTADO PAGO - CORREGIDO FINAL ===
        estado_pago = self.request.GET.get('estado_pago')
        if estado_pago:
            # Filtrar directamente sin mapping, ya que coinciden exactamente
            queryset = queryset.filter(estado_pago=estado_pago)

        # === BÚSQUEDA ===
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

        # === ANOTACIONES: total y cantidad de items ===
        return queryset.annotate(
            cantidad_items=Count('detalles'),
            total_calculado=Coalesce(Sum(F('detalles__cantidad') * F('detalles__precio_unitario')), Decimal('0.00'))
        ).order_by('-fecha_creacion')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Gestión de Pedidos'

        # === ENRIQUECER PEDIDOS CON TODOS LOS DATOS (para el modal) ===
        pedidos = context['pedidos']
        pedidos_enriquecidos = []

        for pedido in pedidos:
            total = getattr(pedido, 'total_calculado', pedido.total or Decimal('0.00'))
            
            # Detalles de productos (solo nombre, cantidad, precios)
            detalles = [
                {
                    'id': d.id,
                    'producto': {'nombre': d.producto.nombre},
                    'cantidad': float(d.cantidad),
                    'precio_unitario': float(d.precio_unitario),
                    'subtotal': float(d.cantidad * d.precio_unitario)
                } for d in pedido.detalles.all()
            ]

            # TODOS LOS DATOS DEL CLIENTE (SIN comprobante)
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
                'fecha_creacion': pedido.fecha_creacion.strftime('%d/%m/%Y %H:%M'),
                'metodo_pago': pedido.metodo_pago,
                'metodo_pago_display': pedido.get_metodo_pago_display(),
                'estado_pago': pedido.estado_pago,
                'empresa_envio': pedido.empresa_envio or '',
                'numero_guia': pedido.numero_guia or '',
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
        context['per_page'] = self.request.GET.get('per_page', '10')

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

# ===================== EDITAR - VERSIÓN FINAL Y 100% FUNCIONAL =====================
class PedidoCarritoUpdateView(LoginRequiredMixin, UpdateView):
    model = PedidoCarrito
    form_class = PedidoCarritoAdminForm
    template_name = "Pedidos/editar.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar Pedido #{self.object.id}'

        # Productos disponibles con stock
        productos = Producto.objects.filter(stock__gt=0).values('id_producto', 'nombre', 'precio', 'stock')
        context['productos'] = json.dumps([{
            'id_producto': p['id_producto'],
            'nombre': p['nombre'],
            'precio': float(p['precio']),
            'stock': p['stock']
        } for p in productos], cls=DecimalEncoder)

        # Detalles actuales del pedido (para cargar en el frontend)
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

        # Campos que el admin puede editar
        context['campos_editables'] = [
            'empresa_envio', 'numero_guia', 'estado_envio',
            'estado_pago', 'motivo_cancelacion'
        ]

        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                pedido = form.save(commit=False)

                # === OBTENER DETALLES DEL CAMPO OCULTO ===
                detalles_raw = self.request.POST.get('detalles_data', '[]')
                try:
                    detalles_data = json.loads(detalles_raw)
                except json.JSONDecodeError:
                    detalles_data = []

                if not detalles_data:
                    messages.error(self.request, "El pedido debe tener al menos un producto.")
                    return self.form_invalid(form)

                # === ELIMINAR DETALLES ANTIGUOS ===
                pedido.detalles.all().delete()

                # === CREAR NUEVOS DETALLES ===
                total_nuevo = Decimal('0.00')
                for item in detalles_data:
                    DetallePedidoCarrito.objects.create(
                        pedido=pedido,
                        producto_id=item['producto'],
                        cantidad=item['cantidad'],
                        precio_unitario=item['precio_unitario'],
                        subtotal=item['subtotal']
                    )
                    total_nuevo += Decimal(str(item['subtotal']))

                # === ACTUALIZAR TOTAL DEL PEDIDO ===
                pedido.total = total_nuevo
                pedido.save()

                messages.success(
                    self.request,
                    f"Pedido #{pedido.id} actualizado correctamente con {len(detalles_data)} producto(s)."
                )

                # === REDIRECCIÓN CON MARCA DE TIEMPO PARA EVITAR CACHÉ ===
                return redirect(f"{reverse('apl_euphoria:pedido_lista')}?t={int(timezone.now().timestamp())}")

        except Exception as e:
            logger.exception(f"Error al actualizar el pedido {pedido.id if 'pedido' in locals() else ''}: {e}")
            messages.error(self.request, "Ocurrió un error al guardar el pedido. Inténtalo de nuevo.")
            return self.form_invalid(form)

    # === ESTO ES LO MÁS IMPORTANTE: rompe el caché del navegador ===
    def get_success_url(self):
        from django.utils import timezone
        return f"{reverse('apl_euphoria:pedido_lista')}?t={int(timezone.now().timestamp())}"


# ===================== ELIMINAR =====================
class PedidoCarritoDeleteView(LoginRequiredMixin, DeleteView):
    model = PedidoCarrito
    template_name = "Pedidos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.estado_envio in ['en_proceso', 'en_camino', 'en_transito', 'entregado']:
            messages.error(request, 'No se puede eliminar un pedido en tránsito o entregado.')
            return redirect(self.success_url)

        pedido_id = self.object.id
        self.object.delete()
        messages.success(request, f'Pedido #{pedido_id} eliminado correctamente.')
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


class PedidoJSONView(LoginRequiredMixin, View):
    """
    Devuelve JSON con los datos del pedido y sus detalles (sin comprobantes/imágenes).
    """
    def get(self, request, pk, *args, **kwargs):
        pedido = get_object_or_404(PedidoCarrito.objects.select_related('cliente').prefetch_related('detalles__producto'), pk=pk)

        total = getattr(pedido, 'total', None) or pedido.detalles.aggregate(total=Coalesce(Sum(F('cantidad') * F('precio_unitario')), Decimal('0.00')))['total'] or Decimal('0.00')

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
            'nombre_completo': pedido.cliente.nombre_completo if pedido.cliente else getattr(pedido, 'nombre_completo', '') or '',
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
            'metodo_pago_display': pedido.get_metodo_pago_display() if hasattr(pedido, 'get_metodo_pago_display') else (pedido.metodo_pago or ''),
            'estado_pago': pedido.estado_pago,
            'empresa_envio': pedido.empresa_envio or '',
            'numero_guia': pedido.numero_guia or '',
        }

        return JsonResponse({
            'pedido': pedido_completo,
            'detalles': detalles
        }, encoder=DecimalEncoder)