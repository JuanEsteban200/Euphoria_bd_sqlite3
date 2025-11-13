# apl_euphoria/views.py
from django.views.generic import ListView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.db import transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.core.serializers.json import DjangoJSONEncoder
from decimal import Decimal
import json
import logging
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum, F
from datetime import timedelta

# Modelos del módulo apl_euphoria
from apl_euphoria.models import Pedido, DetallePedido, Producto, Vendedor
from apl_euphoria.forms import PedidoAdminForm  # formulario para el modelo Pedido (no tocamos)
# Import del modelo PedidoCarrito y del DetallePedidoCarrito desde la app carrito
from carrito.models import PedidoCarrito, DetallePedidoCarrito
# Form específico para editar pedidos del carrito (creado en carrito/forms.py)
from carrito.forms import PedidoCarritoAdminForm

logger = logging.getLogger(__name__)


class DecimalEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


# ===================== LISTADO (YA FUNCIONA) =====================
class PedidoListView(LoginRequiredMixin, ListView):
    template_name = "Pedidos/listar_pedidos.html"
    context_object_name = 'pedidos'
    paginate_by = 20

    def get_queryset(self):
        queryset = PedidoCarrito.objects.select_related('cliente').prefetch_related('detalles__producto')

        estado = self.request.GET.get('estado')
        if estado and estado != 'todos':
            # Nota: los mapeos dependen de cómo estés guardando los estados en PedidoCarrito.
            mapping = {
                'P': 'pendiente',
                'A': 'en_proceso',
                'E': 'en_proceso',
                'L': 'en_camino',
                'N': 'en_camino',
                'C': 'completado',
                'X': 'cancelado',
            }
            estado_mapped = mapping.get(estado)
            if estado_mapped:
                queryset = queryset.filter(estado=estado_mapped)

        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                Q(id__icontains=q) |
                Q(nombre_completo__icontains=q) |
                Q(telefono__icontains=q) |
                Q(email__icontains=q)
            )

        return queryset.order_by('-fecha_creacion')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Gestión de Pedidos'

        pedidos_con_detalles = []
        for pedido in context['pedidos']:
            total_pedido = pedido.total or 0
            cantidad_items = pedido.detalles.count()
            fecha_estimada = pedido.fecha_creacion + timedelta(days=5)

            detalles_lista = [
                {
                    'id': d.id,
                    'producto': {'nombre': d.producto.nombre},
                    'cantidad': float(d.cantidad),
                    'precio_unitario': float(d.precio_unitario),
                    'subtotal': float(d.cantidad * d.precio_unitario)
                } for d in pedido.detalles.all()
            ]

            pedidos_con_detalles.append({
                'pedido': pedido,
                'total': float(total_pedido),
                'cantidad_items': cantidad_items,
                'esta_vencido': pedido.esta_vencido if hasattr(pedido, 'esta_vencido') else False,
                'detalles_json': json.dumps(detalles_lista, cls=DecimalEncoder),
                'fecha_entrega_estimada': fecha_estimada
            })

        context['pedidos'] = pedidos_con_detalles

        todos = PedidoCarrito.objects.all()
        context['estadisticas'] = {
            'pendientes': todos.filter(estado='pendiente').count(),
            'en_proceso': todos.filter(estado__in=['en_proceso', 'en_camino']).count(),
            'completados_hoy': todos.filter(
                estado='completado',
                fecha_creacion__date=timezone.now().date()
            ).count(),
        }
        return context


class PedidoDetailView(LoginRequiredMixin, DetailView):
    model = PedidoCarrito
    template_name = "Pedidos/detalle_pedido.html"
    context_object_name = 'pedido'
    pk_url_kwarg = 'pk'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Pedido #{self.object.id}'
        context['detalles'] = self.object.detalles.select_related('producto').all()
        context['total'] = self.object.total or 0
        return context


@csrf_exempt
@login_required
def cambiar_estado_ajax(request, pedido_id):
    if request.method == 'POST':
        try:
            pedido = get_object_or_404(PedidoCarrito, id=pedido_id)
            nuevo_estado = request.POST.get('estado')
            if nuevo_estado in dict(PedidoCarrito.ESTADO_CHOICES):
                pedido.estado = nuevo_estado
                pedido.save()
                return JsonResponse({
                    'success': True,
                    'message': f'Estado actualizado a {pedido.get_estado_display()}',
                    'nuevo_estado': pedido.estado,
                    'estado_display': pedido.get_estado_display()
                })
            else:
                return JsonResponse({'success': False, 'message': 'Estado inválido'}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=500)
    return JsonResponse({'success': False}, status=405)


# ===================== EDITAR PEDIDO CARRITO (CORREGIDO) =====================
class PedidoCarritoUpdateView(LoginRequiredMixin, UpdateView):
    """
    Vista de edición: permite modificar SOLO los campos aceptados por PedidoCarritoAdminForm.
    Los productos se muestran en la UI como read-only: no se modifican aquí para evitar inconsistencias.
    """
    model = PedidoCarrito
    form_class = PedidoCarritoAdminForm
    template_name = "Pedidos/editar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar Pedido Carrito #{self.object.id}'

        # Productos disponibles (solo para el select si en algún momento decides permitir agregar)
        productos = Producto.objects.filter(stock__gt=0).values(
            'id_producto', 'nombre', 'precio', 'stock'
        )
        context['productos'] = json.dumps([
            {
                'id_producto': p['id_producto'],
                'nombre': p['nombre'],
                'precio': float(p['precio']),
                'stock': p['stock']
            } for p in productos
        ], cls=DecimalEncoder)

        # Detalles existentes del pedido (se usan solo para mostrar en la UI)
        if self.object.pk:
            context['detalles_existentes'] = json.dumps([
                {
                    'id': d.id,
                    'producto': d.producto.id_producto,
                    'nombre': d.producto.nombre,
                    'cantidad': float(d.cantidad),
                    'precio_unitario': float(d.precio_unitario),
                    'subtotal': float(d.subtotal)
                } for d in self.object.detalles.all()
            ], cls=DecimalEncoder)
        else:
            context['detalles_existentes'] = json.dumps([], cls=DecimalEncoder)

        # Campos que serán editables en la UI (los demás mostramos como lectura)
        context['campos_editables'] = [
            'empresa_envio',
            'numero_guia',
            'estado_envio',
            'estado_pago',
            'motivo_cancelacion',
            'requiere_factura'
        ]

        return context

    def form_valid(self, form):
        """
        Guardar solo los campos editables. No reescribimos los detalles del pedido aquí.
        Recalculamos total desde los detalles existentes por seguridad.
        """
        try:
            with transaction.atomic():
                pedido = form.save(commit=False)
                # Guardado del pedido con los campos editables actualizados
                pedido.save()

                # Recalcular total desde los detalles (si existen)
                total_calculado = pedido.detalles.aggregate(
                    total=Sum(F('cantidad') * F('precio_unitario'))
                )['total'] or Decimal('0.00')

                # Actualizamos el total si es distinto
                if pedido.total != total_calculado:
                    pedido.total = total_calculado
                    pedido.save()

                messages.success(self.request, f'Pedido #{pedido.id} actualizado correctamente')
                return redirect(self.success_url)

        except Exception as e:
            logger.exception(f"Error al actualizar pedido carrito: {e}")
            messages.error(self.request, 'Error inesperado')
            return self.form_invalid(form)


# ===================== ELIMINAR PEDIDO CARRITO =====================
class PedidoCarritoDeleteView(LoginRequiredMixin, DeleteView):
    model = PedidoCarrito
    template_name = "Pedidos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        # Ajusta estados prohibidos según tus constantes en PedidoCarrito
        if self.object.estado in ['en_proceso', 'en_camino', 'completado']:
            messages.error(request, 'No se puede eliminar un pedido en proceso o completado.')
            return redirect(self.success_url)

        self.object.delete()
        messages.success(request, f'Pedido #{self.object.id} eliminado correctamente')
        return redirect(self.success_url)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Pedido Carrito'
        return context
