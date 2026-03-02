import json
import logging
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.db.models import Q, Sum, Count
from django.utils import timezone
from dal import autocomplete
from apl_euphoria.models import PagoNuevo, Venta, Cliente, EstadoPago, metodoPago, ConfirmacionPago
from .forms import PagoForm, ActualizarEstadoPagoForm
from apl_euphoria.Views.ventas.views import generar_nombre_random

logger = logging.getLogger(__name__)

# Vista para listar pagos CON FILTROS COMPLETOS Y TIPO VENTA
class PagoListView(LoginRequiredMixin, ListView):
    model = PagoNuevo
    template_name = 'Pagos/listar_pago.html'
    context_object_name = 'pagos'

    def get_paginate_by(self, queryset):
        try:
            per_page = int(self.request.GET.get('per_page', 8))
        except (ValueError, TypeError):
            per_page = 8
        return per_page

    def get_queryset(self):
        # Incluimos venta y cliente con sus relaciones
        queryset = PagoNuevo.objects.select_related(
            'venta',
            'cliente',
            'venta__id_pedido_web',
            'venta__id_cliente'
        ).order_by('-fecha_creacion')

        # Filtro por búsqueda (q)
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                Q(id_pago__icontains=q) |
                Q(cliente__nombre__icontains=q) |
                Q(referencia_pago__icontains=q) |
                Q(numero_transaccion__icontains=q) |
                Q(venta__id_venta__icontains=q)
                # eliminado: búsqueda por venta__id_cliente__nombre__icontains para evitar dependencias
            )

        # Filtro por método de pago
        metodo = self.request.GET.get('metodo')
        if metodo:
            # Mapear nombres del select a posibles códigos almacenados en la BD
            mapa_metodos = {
                'transferencia': ['transferencia', 'tr'],
                'efectivo': ['efectivo', 'co', 'contraentrega', 'contra_entrega'],
                'tarjeta': ['tarjeta', 'card', 'tc'],
                'nequi': ['nequi'],
                'daviplata': ['daviplata']
            }
            buscados = mapa_metodos.get(metodo, [metodo])
            queryset = queryset.filter(metodo_pago__in=buscados)

        # eliminado: filtro por estado (se solicitó quitarlo)

        # Filtro por tipo de venta (presencial vs pedido web)
        tipo_venta = self.request.GET.get('tipo_venta')
        if tipo_venta == 'presencial':
            queryset = queryset.filter(venta__id_pedido_web__isnull=True)
        elif tipo_venta == 'pedido':
            queryset = queryset.filter(venta__id_pedido_web__isnull=False)

        # Filtro por fechas
        fecha_inicio = self.request.GET.get('fecha_inicio')
        fecha_fin = self.request.GET.get('fecha_fin')

        if fecha_inicio:
            queryset = queryset.filter(fecha_pago__gte=fecha_inicio)
        if fecha_fin:
            queryset = queryset.filter(fecha_pago__lte=fecha_fin)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Obtener queryset completo para estadísticas
        queryset_completo = self.get_queryset()

        # Estadísticas TOTALES
        total_pagos = queryset_completo.count()
        total_recaudado = queryset_completo.aggregate(
            total=Sum('monto_total')
        )['total'] or Decimal('0.00')

        # Estadísticas por tipo de venta
        pagos_presenciales = queryset_completo.filter(venta__id_pedido_web__isnull=True)
        pagos_pedidos_web = queryset_completo.filter(venta__id_pedido_web__isnull=False)

        context['estadisticas'] = {
            'total_pagos': total_pagos,
            'pagos_completados': queryset_completo.filter(estado='completado').count(),
            'pagos_pendientes': queryset_completo.filter(estado='pendiente').count(),
            'pagos_procesando': queryset_completo.filter(estado='procesando').count(),
            'total_recaudado': total_recaudado,
            'pagos_presenciales': pagos_presenciales.count(),
            'pagos_pedidos_web': pagos_pedidos_web.count(),
            'total_recaudado_presencial': pagos_presenciales.aggregate(
                total=Sum('monto_total')
            )['total'] or Decimal('0.00'),
            'total_recaudado_pedidos': pagos_pedidos_web.aggregate(
                total=Sum('monto_total')
            )['total'] or Decimal('0.00'),
        }

        # ========= NUEVO: Enriquecer pagos con nombre de cliente =========
        pagos_enriquecidos = []
        cliente_generico = Cliente.objects.filter(nombre_completo="Cliente Genérico").first()

        for pago in context['pagos']:
            # Determinar el nombre del cliente a mostrar
            nombre_cliente = self._obtener_nombre_cliente_pago(pago, cliente_generico)

            # Crear un diccionario con el pago y el nombre procesado
            pago_dict = {
                'pago': pago,
                'nombre_cliente_display': nombre_cliente
            }
            pagos_enriquecidos.append(pago_dict)

        # Reemplazar la lista de pagos por la versión enriquecida
        context['pagos_enriquecidos'] = pagos_enriquecidos
        # Mantener pagos original por si acaso
        context['pagos'] = context['pagos']
        # =================================================================

        # Pasar filtros al contexto
        context['filter_metodo'] = self.request.GET.get('metodo', '')
        context['filter_tipo_venta'] = self.request.GET.get('tipo_venta', '')
        context['filter_fecha_inicio'] = self.request.GET.get('fecha_inicio', '')
        context['filter_fecha_fin'] = self.request.GET.get('fecha_fin', '')
        context['per_page'] = str(self.request.GET.get('per_page', 8))

        # Métodos de pago para filtro
        context['metodos_pago'] = metodoPago.choices

        return context

    def _obtener_nombre_cliente_pago(self, pago, cliente_generico):
        """Determina qué nombre mostrar para el cliente del pago"""
        import random

        # Caso 1: El pago tiene un cliente real (no es el genérico)
        if pago.cliente and pago.cliente != cliente_generico:
            return pago.cliente.nombre_completo

        # Caso 2: Es cliente genérico, buscar en la venta
        venta = pago.venta
        if venta:
            # Si la venta tiene un cliente real, usarlo
            if venta.id_cliente:
                return venta.id_cliente.nombre_completo

            # Si la venta NO tiene cliente, generar nombre random
            # Usamos el ID de la venta como semilla para que sea consistente
            random.seed(venta.id_venta)
            nombre_random = generar_nombre_random()
            random.seed()  # Resetear semilla
            return nombre_random

        # Fallback
        return "Cliente no identificado"



# Vista para crear pagos
class PagoCreateView(LoginRequiredMixin, CreateView):
    model = PagoNuevo
    template_name = 'Pagos/crear.html'
    form_class = PagoForm
    success_url = reverse_lazy('apl_euphoria:pago_lista')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        venta_id = self.kwargs.get('venta_id') or self.request.GET.get('venta_id')
        if venta_id:
            kwargs['venta_id'] = venta_id
        return kwargs

    def form_valid(self, form):
        try:
            with transaction.atomic():
                pago = form.save(commit=False)
                # Si el método es efectivo, marcar como completado automáticamente
                if pago.metodo_pago == 'efectivo':
                    pago.estado = 'completado'  # Cambiado de EstadoPago.COMPLETADO
                    pago.fecha_completado = timezone.now()
                    pago.monto_pagado = pago.monto_total
                else:
                    pago.estado = 'procesando'  # Cambiado de EstadoPago.PROCESANDO

                pago.save()

                messages.success(
                    self.request,
                    f'Pago #{pago.id_pago} creado exitosamente. '
                    f'Estado: {pago.get_estado_display()}'
                )

                # Redireccionar según el contexto
                if 'venta_id' in self.kwargs:
                    return redirect('apl_euphoria:pago_historial', venta_id=pago.venta.id_venta)

        except Exception as e:
            messages.error(self.request, f'Error al crear el pago: {str(e)}')
            return self.form_invalid(form)

        return super().form_valid(form)

# Autocompletado de cliente
class ClienteAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Cliente.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


# Vista para editar pagos
class PagoUpdateView(LoginRequiredMixin, UpdateView):
    model = PagoNuevo
    template_name = 'Pagos/editar.html'
    form_class = ActualizarEstadoPagoForm
    success_url = reverse_lazy('apl_euphoria:pago_lista')

    def form_valid(self, form):
        messages.success(self.request, 'Estado del pago actualizado exitosamente')
        return super().form_valid(form)


# Vista para eliminar pagos (solo si están pendientes)
class PagoDeleteView(LoginRequiredMixin, DeleteView):
    model = PagoNuevo
    template_name = 'Pagos/eliminar.html'
    success_url = reverse_lazy('apl_euphoria:pago_lista')

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        if not obj.puede_ser_cancelado:
            messages.error(
                request,
                'No se puede eliminar un pago que ya ha sido procesado'
            )
            return redirect('apl_euphoria:pago_lista')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, 'Pago eliminado exitosamente')
        return super().form_valid(form)


# Vista AJAX para confirmar pagos rápidos
@login_required
@require_http_methods(["POST"])
def confirmar_pago_ajax(request):
    try:
        data = json.loads(request.body)
        venta_id = data.get('venta_id')
        metodo_pago = data.get('metodo_pago')
        if not venta_id or not metodo_pago:
            return JsonResponse({
                'success': False,
                'message': 'Datos incompletos'
            })

        with transaction.atomic():
            venta = get_object_or_404(Venta, id_venta=venta_id)

            # Crear el pago
            pago = PagoNuevo.objects.create(
                venta=venta,
                cliente=venta.id_cliente,
                metodo_pago=metodo_pago,
                monto_total=venta.total,
                fecha_pago=timezone.now().date(),
                numero_transaccion=data.get('numero_transaccion', ''),
                banco_origen=data.get('banco_origen', ''),
                numero_cuenta_origen=data.get('numero_cuenta_origen', ''),
                observaciones=data.get('observaciones', ''),
                estado='completado' if metodo_pago == 'efectivo' else 'procesando'  # Cambiado
            )

            return JsonResponse({
                'success': True,
                'message': f'Pago #{pago.id_pago} procesado exitosamente',
                'pago_id': pago.id_pago,
                'estado': pago.get_estado_display()
            })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al procesar el pago: {str(e)}'
        })


# Vista para mostrar detalle de un pago
@login_required
def detalle_pago(request, pago_id):
    pago = get_object_or_404(PagoNuevo, id_pago=pago_id)
    return render(request, 'Pagos/detalle_pago.html', {
        'pago': pago,
        'titulo': f'Detalle del Pago #{pago.id_pago}'
    })


# Vista para mostrar historial de pagos de una venta
@login_required
def lista_pagos(request, venta_id=None):
    if venta_id:
        venta = get_object_or_404(Venta, id_venta=venta_id)
        pagos = PagoNuevo.objects.filter(venta=venta).order_by('-fecha_creacion')
        template = 'Pagos/listar_pago.html'
        context = {
            'venta': venta,
            'pagos': pagos,
            'titulo': f'Historial de Pagos - Venta #{venta.id_venta}'
        }
    else:
        pagos = PagoNuevo.objects.all().order_by('-fecha_creacion')
        template = 'Pagos/listar_pago.html'
        context = {
            'pagos': pagos,
            'titulo': 'Todos los Pagos'
        }

    return render(request, template, context)