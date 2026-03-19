from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.contrib import messages
from django.views.generic import ListView
from apl_euphoria.models import Compra, DetalleCompra, Producto, Proveedor, Administrador
from dal import autocomplete
from apl_euphoria.forms import CompraForm
from django.http import JsonResponse, HttpResponseRedirect
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy, reverse
from datetime import datetime, timedelta
from django.utils import timezone
from apl_euphoria.mixins import PermissionRedirectMixin
from django.db import transaction
import json
from decimal import Decimal
from django.shortcuts import redirect
from django.db.models import Q


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


class CompraListView(PermissionRedirectMixin, ListView):
    model = Compra
    template_name = "Compras/listar_compras.html"
    context_object_name = 'compra_list'
    permission_required = 'apl_euphoria.view_compra'
    raise_exception = True
    paginate_by = 8

    def get_queryset(self):
        queryset = Compra.objects.select_related('proveedor', 'administrador').prefetch_related('detalles__producto')

        proveedor    = self.request.GET.get('proveedor', '').strip()
        administrador= self.request.GET.get('administrador', '').strip()
        fecha_inicio = self.request.GET.get('fecha_inicio', '').strip()
        fecha_fin    = self.request.GET.get('fecha_fin', '').strip()
        estado       = self.request.GET.get('estado', '').strip()
        metodo_pago  = self.request.GET.get('metodo_pago', '').strip()
        q            = self.request.GET.get('q', '').strip()

        if proveedor:
            try:
                queryset = queryset.filter(proveedor_id=int(proveedor))
            except (ValueError, TypeError):
                pass
        if administrador:
            try:
                queryset = queryset.filter(administrador_id=int(administrador))
            except (ValueError, TypeError):
                pass
        if estado:
            queryset = queryset.filter(estado=estado)
        if metodo_pago:
            queryset = queryset.filter(metodo_pago=metodo_pago)
        if fecha_inicio:
            try:
                queryset = queryset.filter(fecha_compra__gte=datetime.strptime(fecha_inicio, '%Y-%m-%d').date())
            except ValueError:
                pass
        if fecha_fin:
            try:
                queryset = queryset.filter(fecha_compra__lte=datetime.strptime(fecha_fin, '%Y-%m-%d').date())
            except ValueError:
                pass
        if q:
            queryset = queryset.filter(
                Q(id_compra__icontains=q) |
                Q(proveedor__nombre_Empresa__icontains=q) |
                Q(administrador__nombre__icontains=q) |
                Q(numero_factura__icontains=q) |
                Q(detalles__producto__nombre__icontains=q)
            ).distinct()

        return queryset.order_by('-id_compra')

    def get_paginate_by(self, queryset):
        try:
            return int(self.request.GET.get('per_page', '8'))
        except ValueError:
            return 8

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo']          = 'COMPRAS'
        context['proveedores']     = Proveedor.objects.all().order_by('nombre_Empresa')
        context['administradores'] = Administrador.objects.all().order_by('nombre')
        context['estados']         = Compra.ESTADO_CHOICES
        context['metodos_pago']    = Compra.METODO_PAGO_CHOICES
        context['per_page']        = self.request.GET.get('per_page', '8')
        context['filter_q']        = self.request.GET.get('q', '')
        context['filtros_actuales'] = {
            'proveedor':    self.request.GET.get('proveedor', ''),
            'administrador':self.request.GET.get('administrador', ''),
            'fecha_inicio': self.request.GET.get('fecha_inicio', ''),
            'fecha_fin':    self.request.GET.get('fecha_fin', ''),
            'estado':       self.request.GET.get('estado', ''),
            'metodo_pago':  self.request.GET.get('metodo_pago', ''),
        }

        productos_json = {}
        for compra in context['compra_list']:
            detalles = list(compra.detalles.select_related('producto').all())
            productos_json[compra.id_compra] = json.dumps([
                {
                    'producto':        d.producto.nombre,
                    'cantidad':        d.cantidad,
                    'precio_unitario': float(d.precio_unitario),
                    'subtotal':        float(d.subtotal),
                }
                for d in detalles
            ])
        context['productos_json_por_compra'] = productos_json
        return context


def _productos_json_context():
    try:
        productos = list(Producto.objects.filter(estado='A').values('id_producto', 'nombre', 'precio', 'cantidades'))
        return json.dumps([
            {
                'id_producto': p['id_producto'],
                'nombre':      p['nombre'],
                'precio':      float(p['precio']) if p['precio'] else 0,
                'cantidades':  p['cantidades'] if p['cantidades'] else 0,
            }
            for p in productos
        ])
    except Exception:
        return json.dumps([])


def productos_por_proveedor(request):
    proveedor_id = request.GET.get('proveedor_id')
    if not proveedor_id:
        return JsonResponse([], safe=False)
    try:
        proveedor  = Proveedor.objects.get(pk=proveedor_id)
        categorias = proveedor.productos_servicios.all()
        productos  = Producto.objects.filter(categoria__in=categorias, estado='A').values('id_producto', 'nombre', 'precio', 'cantidades')
        return JsonResponse([
            {
                'id_producto': p['id_producto'],
                'nombre':      p['nombre'],
                'precio':      float(p['precio']) if p['precio'] else 0,
                'cantidades':  p['cantidades'] if p['cantidades'] else 0,
            }
            for p in productos
        ], safe=False)
    except Proveedor.DoesNotExist:
        return JsonResponse([], safe=False)

# Alias para compatibilidad con imports antiguos en urls.py
compras_productos_por_proveedor = productos_por_proveedor


class CompraCreateView(PermissionRedirectMixin, CreateView):
    model = Compra
    template_name = "Compras/crear.html"
    form_class = CompraForm
    permission_required = 'apl_euphoria.add_compra'
    raise_exception = True

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo']         = 'Crear compra'
        context['fecha_hoy']      = timezone.localdate().isoformat()
        context['productos_json'] = _productos_json_context()
        return context

    def post(self, request, *args, **kwargs):
        detalles_json = request.POST.get('detalles_data', '[]')
        try:
            detalles = json.loads(detalles_json)
        except (json.JSONDecodeError, TypeError):
            detalles = []

        if not detalles:
            messages.error(request, 'Debe agregar al menos un producto.')
            return self.render_to_response(self.get_context_data(form=CompraForm(request.POST)))

        proveedor_id     = request.POST.get('proveedor')
        administrador_id = request.POST.get('administrador')
        fecha_compra     = request.POST.get('fecha_compra')
        estados_validos  = ['pendiente', 'recibida', 'cancelada']
        estado           = request.POST.get('estado', '').strip()
        if estado not in estados_validos:
            estado = 'pendiente'
        metodo_pago    = request.POST.get('metodo_pago', 'efectivo').strip() or 'efectivo'
        numero_factura = request.POST.get('numero_factura', '').strip()
        observaciones  = request.POST.get('observaciones', '')

        try:
            proveedor     = Proveedor.objects.get(pk=proveedor_id)
            administrador = Administrador.objects.get(pk=administrador_id)
        except (Proveedor.DoesNotExist, Administrador.DoesNotExist, ValueError, TypeError) as e:
            messages.error(request, f'Proveedor o administrador inválido: {e}')
            return self.render_to_response(self.get_context_data(form=CompraForm(request.POST)))

        try:
            fecha_obj = datetime.strptime(fecha_compra, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            messages.error(request, 'Fecha de compra inválida.')
            return self.render_to_response(self.get_context_data(form=CompraForm(request.POST)))

        try:
            with transaction.atomic():
                compra = Compra.objects.create(
                    proveedor     = proveedor,
                    fecha_compra  = fecha_obj,
                    administrador = administrador,
                    estado        = estado,
                    metodo_pago   = metodo_pago,
                    numero_factura= numero_factura,
                    observaciones = observaciones,
                )
                for item in detalles:
                    producto = Producto.objects.get(pk=item['producto'])
                    DetalleCompra.objects.create(
                        compra         = compra,
                        producto       = producto,
                        cantidad       = int(item['cantidad']),
                        precio_unitario= Decimal(str(item['precio_unitario'])),
                    )
                if estado == 'recibida':
                    for detalle in compra.detalles.select_related('producto').all():
                        detalle.producto.cantidades += detalle.cantidad
                        detalle.producto.save()

        except Exception as e:
            messages.error(request, f'Error al crear la compra: {e}')
            return self.render_to_response(self.get_context_data(form=CompraForm(request.POST)))

        return HttpResponseRedirect(reverse('apl_euphoria:compra_lista') + '?action=created')


class ProductoAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Producto.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


class ProveedorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Proveedor.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


class AdministradorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Administrador.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


class CompraUpdateView(PermissionRedirectMixin, UpdateView):
    model = Compra
    template_name = "Compras/editar.html"
    form_class = CompraForm
    permission_required = 'apl_euphoria.change_compra'
    raise_exception = True

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo']         = 'Editar compra'
        context['productos_json'] = _productos_json_context()
        detalles = list(self.object.detalles.select_related('producto').all())
        context['detalles_compra'] = detalles
        context['total_compra']    = sum(d.subtotal for d in detalles)
        return context

    def post(self, request, *args, **kwargs):
        compra = self.get_object()
        detalles_json = request.POST.get('detalles_data', '[]')
        try:
            detalles = json.loads(detalles_json)
        except (json.JSONDecodeError, TypeError):
            detalles = []

        if not detalles:
            messages.error(request, 'Debe haber al menos un producto.')
            return self.render_to_response(self.get_context_data(object=compra))

        proveedor_id     = request.POST.get('proveedor')
        administrador_id = request.POST.get('administrador')
        estados_validos  = ['pendiente', 'recibida', 'cancelada']
        estado_nuevo     = request.POST.get('estado', '').strip()
        if estado_nuevo not in estados_validos:
            estado_nuevo = compra.estado
        metodo_pago    = request.POST.get('metodo_pago', compra.metodo_pago).strip() or compra.metodo_pago
        numero_factura = request.POST.get('numero_factura', compra.numero_factura or '').strip()
        observaciones  = request.POST.get('observaciones', compra.observaciones or '')
        estado_viejo   = compra.estado

        try:
            proveedor     = Proveedor.objects.get(pk=proveedor_id)
            administrador = Administrador.objects.get(pk=administrador_id)
        except (Proveedor.DoesNotExist, Administrador.DoesNotExist, ValueError, TypeError) as e:
            messages.error(request, f'Proveedor o administrador inválido: {e}')
            return self.render_to_response(self.get_context_data(object=compra))

        try:
            with transaction.atomic():
                # Revertir stock si estaba recibida
                if estado_viejo == 'recibida':
                    for detalle in compra.detalles.select_related('producto').all():
                        detalle.producto.cantidades -= detalle.cantidad
                        detalle.producto.save()

                # Eliminar detalles viejos
                compra.detalles.all().delete()

                # Actualizar cabecera
                compra.proveedor      = proveedor
                compra.administrador  = administrador
                compra.estado         = estado_nuevo
                compra.metodo_pago    = metodo_pago
                compra.numero_factura = numero_factura
                compra.observaciones  = observaciones
                compra.save()

                # Crear nuevos detalles
                for item in detalles:
                    producto = Producto.objects.get(pk=item['producto'])
                    DetalleCompra.objects.create(
                        compra         = compra,
                        producto       = producto,
                        cantidad       = int(item['cantidad']),
                        precio_unitario= Decimal(str(item['precio_unitario'])),
                    )

                # Sumar stock si nuevo estado es recibida
                if estado_nuevo == 'recibida':
                    for detalle in compra.detalles.select_related('producto').all():
                        detalle.producto.cantidades += detalle.cantidad
                        detalle.producto.save()

        except Exception as e:
            messages.error(request, f'Error al actualizar la compra: {e}')
            return self.render_to_response(self.get_context_data(object=compra))

        return HttpResponseRedirect(reverse('apl_euphoria:compra_lista') + '?action=updated')


class CompraDeleteView(PermissionRedirectMixin, DeleteView):
    model = Compra
    template_name = "Compras/eliminar.html"
    permission_required = 'apl_euphoria.delete_compra'
    raise_exception = True

    def form_valid(self, form):
        compra = self.get_object()
        if compra.estado == 'recibida':
            messages.error(self.request, 'No se puede eliminar una compra que ya fue recibida.')
            return redirect('apl_euphoria:compra_lista')
        compra.delete()
        return HttpResponseRedirect(reverse('apl_euphoria:compra_lista') + '?action=deleted')

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo']          = 'Eliminar compra'
        detalles = list(self.object.detalles.select_related('producto').all())
        context['detalles_compra'] = detalles
        context['total_compra']    = sum(d.subtotal for d in detalles)
        return context