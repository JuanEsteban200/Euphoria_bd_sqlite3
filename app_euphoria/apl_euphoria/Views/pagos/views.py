# views.py - Vistas de Pago Corregidas
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.utils import timezone
from dal import autocomplete
from apl_euphoria.models import PagoNuevo, Venta, Cliente, EstadoPago, EstadoVentaPago
from apl_euphoria.forms import PagoForm, PagoRapidoForm, ActualizarEstadoPagoForm

# Vista para listar pagos
class PagoListView(ListView):
    model = PagoNuevo
    template_name = 'Pagos/listar_pago.html'
    context_object_name = 'pagos'
    paginate_by = 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Pagos'
        return context

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        queryset = PagoNuevo.objects.select_related('venta', 'cliente').all()
        search = self.request.GET.get('b', '')
        if search:
            queryset = queryset.filter(
                cliente__nombre__icontains=search
            )
        return queryset.order_by('-fecha_creacion')


# Vista para crear pagos
class PagoCreateView(CreateView):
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
                    pago.estado = EstadoPago.COMPLETADO
                    pago.fecha_completado = timezone.now()
                    pago.monto_pagado = pago.monto_total
                else:
                    pago.estado = EstadoPago.PROCESANDO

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

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Procesar Pago'
        venta_id = self.kwargs.get('venta_id')
        if venta_id:
            try:
                venta = Venta.objects.get(id_venta=venta_id)
                context['venta'] = venta
                context['mensaje'] = f'Procesando pago para Venta #{venta.id_venta}'
            except Venta.DoesNotExist:
                context['mensaje'] = 'Venta no encontrada'
        else:
            context['mensaje'] = 'Seleccione una venta para procesar el pago'

        return context

    # Autocompletado de cliente


class ClienteAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Cliente.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


# Vista para editar pagos
class PagoUpdateView(UpdateView):
    model = PagoNuevo
    template_name = 'Pagos/editar.html'
    form_class = ActualizarEstadoPagoForm
    success_url = reverse_lazy('apl_euphoria:pago_lista')

    def form_valid(self, form):
        messages.success(self.request, 'Estado del pago actualizado exitosamente')
        return super().form_valid(form)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Actualizar Estado de Pago'
        context['mensaje'] = 'Modifique el estado y observaciones del pago'
        return context

# Vista para eliminar pagos (solo si están pendientes)
class PagoDeleteView(DeleteView):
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

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Pago'
        return context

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
                estado=EstadoPago.COMPLETADO if metodo_pago == 'efectivo' else EstadoPago.PROCESANDO
            )

# Vista AJAX para confirmar pagos rápidos
@csrf_exempt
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
                estado=EstadoPago.COMPLETADO if metodo_pago == 'efectivo' else EstadoPago.PROCESANDO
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

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error al procesar el pago: {str(e)}'
        })

# Vista para actualizar estado de pago
def actualizar_estado_pago(request, pago_id):
    pago = get_object_or_404(PagoNuevo, id_pago=pago_id)
    if request.method == 'POST':
        form = ActualizarEstadoPagoForm(request.POST, instance=pago)
        if form.is_valid():
            form.save()
            messages.success(request, 'Estado del pago actualizado correctamente')
            return redirect('apl_euphoria:pago_historial', venta_id=pago.venta.id_venta)
    else:
        form = ActualizarEstadoPagoForm(instance=pago)
    return render(request, 'Pagos/actualizar_estado.html', {
        'form': form,
        'pago': pago,
        'titulo': 'Actualizar Estado de Pago'
    })

# Vista para mostrar detalle de un pago
def detalle_pago(request, pago_id):
    pago = get_object_or_404(PagoNuevo, id_pago=pago_id)
    
    return render(request, 'Pagos/detalle_pago.html', {
        'pago': pago,
        'titulo': f'Detalle del Pago #{pago.id_pago}'
    })

# Vista para mostrar detalle de un pago
def detalle_pago(request, pago_id):
    pago = get_object_or_404(PagoNuevo, id_pago=pago_id)

    return render(request, 'Pagos/detalle_pago.html', {
        'pago': pago,
        'titulo': f'Detalle del Pago #{pago.id_pago}'
    })


# Vista para mostrar historial de pagos de una venta
def lista_pagos(request, venta_id=None):
    if venta_id:
        venta = get_object_or_404(Venta, id_venta=venta_id)
        pagos = PagoNuevo.objects.filter(venta=venta).order_by('-fecha_creacion')
        template = 'Pagos/historial_pagos.html'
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