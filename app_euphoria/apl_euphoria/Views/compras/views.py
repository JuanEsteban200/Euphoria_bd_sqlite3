from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.contrib import messages
from django.views.generic import ListView
from apl_euphoria.models import Compra, Producto, Proveedor, Administrador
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
        queryset = self.model.objects.all()
        proveedor = self.request.GET.get('proveedor', '').strip()
        administrador = self.request.GET.get('administrador', '').strip()
        fecha_inicio = self.request.GET.get('fecha_inicio', '').strip()
        fecha_fin = self.request.GET.get('fecha_fin', '').strip()
        estado = self.request.GET.get('estado', '').strip()
        metodo_pago = self.request.GET.get('metodo_pago', '').strip()
        q = self.request.GET.get('q', '').strip()  # ✅ AGREGAR ESTO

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

        # ✅ AGREGAR ESTE BLOQUE
        if q:
            queryset = queryset.filter(
                Q(id_compra__icontains=q) |
                Q(proveedor__nombre_Empresa__icontains=q) |
                Q(administrador__nombre__icontains=q) |
                Q(producto__nombre__icontains=q) |
                Q(numero_factura__icontains=q)
            )

        return queryset.order_by('-fecha_compra')

    def get_paginate_by(self, queryset):
        per_page = self.request.GET.get('per_page', '8')
        try:
            return int(per_page)
        except ValueError:
            return 8

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'COMPRAS'
        context['proveedores'] = Proveedor.objects.all().order_by('nombre_Empresa')
        context['administradores'] = Administrador.objects.all().order_by('nombre')
        context['estados'] = Compra.ESTADO_CHOICES
        context['metodos_pago'] = Compra.METODO_PAGO_CHOICES
        context['filtros_actuales'] = {
            'proveedor': self.request.GET.get('proveedor', ''),
            'administrador': self.request.GET.get('administrador', ''),
            'fecha_inicio': self.request.GET.get('fecha_inicio', ''),
            'fecha_fin': self.request.GET.get('fecha_fin', ''),
            'estado': self.request.GET.get('estado', ''),
            'metodo_pago': self.request.GET.get('metodo_pago', ''),
        }

        # Generar JSON para productos por compra de forma segura
        compras_dict = {}
        for compra in context['compra_list']:
            if compra.id_compra not in compras_dict:
                compras_dict[compra.id_compra] = []

            # Crear un diccionario seguro para JSON
            producto_data = {
                'producto': compra.producto.nombre,
                'cantidad': compra.cantidad,
                'precio_unitario': float(compra.precio_unitario),
                'subtotal': float(compra.total)
            }
            compras_dict[compra.id_compra].append(producto_data)

        # Convertir a JSON string para usarlo en el template
        context['productos_json_por_compra'] = {}
        for compra_id, productos in compras_dict.items():
            context['productos_json_por_compra'][compra_id] = json.dumps(productos)

        context['per_page'] = self.request.GET.get('per_page', '8')
        context['filter_q'] = self.request.GET.get('q', '')

        return context


def _productos_json_context():
    """Helper: devuelve lista de productos serializados para el modal."""
    try:
        productos = list(Producto.objects.all().values(
            'id_producto', 'nombre', 'precio', 'cantidades'
        ))
        print(f"✅ _productos_json_context: {len(productos)} productos encontrados")
        resultado = []
        for p in productos:
            resultado.append({
                'id_producto': p['id_producto'],
                'nombre':      p['nombre'],
                'precio':      float(p['precio']) if p['precio'] else 0,
                'cantidades':  p['cantidades'] if p['cantidades'] else 0,
            })
        json_str = json.dumps(resultado)
        print(f"✅ JSON generado correctamente, longitud: {len(json_str)} chars")
        return json_str
    except Exception as e:
        import traceback
        print(f"❌ ERROR en _productos_json_context: {e}")
        traceback.print_exc()
        return json.dumps([])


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
        try:
            context['productos_count'] = len(json.loads(context['productos_json']))
        except Exception:
            context['productos_count'] = 0
        return context

    def post(self, request, *args, **kwargs):
        """
        Crea un registro Compra por cada producto en detalles_data.
        Los campos comunes (proveedor, fecha, estado, metodo_pago, etc.)
        se aplican a todas las compras del batch.
        """
        detalles_json = request.POST.get('detalles_data', '[]')

        try:
            detalles = json.loads(detalles_json)
        except (json.JSONDecodeError, TypeError):
            detalles = []

        if not detalles:
            messages.error(request, 'Debe agregar al menos un producto.')
            # Mostrar el formulario de nuevo con los datos enviados
            form = CompraForm(request.POST)
            return self.render_to_response(self.get_context_data(form=form))

        # Extraer campos comunes del POST
        proveedor_id     = request.POST.get('proveedor')
        administrador_id = request.POST.get('administrador')
        fecha_compra     = request.POST.get('fecha_compra')
        estado           = request.POST.get('estado', 'recibida')
        metodo_pago      = request.POST.get('metodo_pago', 'efectivo')
        numero_factura   = request.POST.get('numero_factura', '')
        observaciones    = request.POST.get('observaciones', '')

        # Validar que existan proveedor y administrador
        try:
            proveedor     = Proveedor.objects.get(pk=proveedor_id)
            administrador = Administrador.objects.get(pk=administrador_id)
        except (Proveedor.DoesNotExist, Administrador.DoesNotExist, ValueError, TypeError) as e:
            messages.error(request, f'Proveedor o administrador inválido: {e}')
            form = CompraForm(request.POST)
            return self.render_to_response(self.get_context_data(form=form))

        # Parsear fecha
        try:
            fecha_obj = datetime.strptime(fecha_compra, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            messages.error(request, 'Fecha de compra inválida.')
            form = CompraForm(request.POST)
            return self.render_to_response(self.get_context_data(form=form))

        # Crear una Compra por cada producto
        try:
            with transaction.atomic():
                compras_creadas = 0
                for item in detalles:
                    producto_id = item.get('producto')
                    cantidad    = item.get('cantidad', 0)
                    precio      = item.get('precio_unitario', 0)

                    try:
                        producto = Producto.objects.get(pk=producto_id)
                    except Producto.DoesNotExist:
                        raise ValueError(f"Producto con ID {producto_id} no encontrado.")

                    Compra.objects.create(
                        proveedor      = proveedor,
                        producto       = producto,
                        cantidad       = int(cantidad),
                        precio_unitario= Decimal(str(precio)),
                        fecha_compra   = fecha_obj,
                        administrador  = administrador,
                        estado         = estado,
                        metodo_pago    = metodo_pago,
                        numero_factura = numero_factura,
                        observaciones  = observaciones,
                    )
                    compras_creadas += 1

        except Exception as e:
            messages.error(request, f'Error al crear la compra: {e}')
            form = CompraForm(request.POST)
            return self.render_to_response(self.get_context_data(form=form))

        url = reverse('apl_euphoria:compra_lista') + '?action=created'
        return HttpResponseRedirect(url)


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
        try:
            context['productos_count'] = len(json.loads(context['productos_json']))
        except Exception:
            context['productos_count'] = 0
        return context

    def post(self, request, *args, **kwargs):
        """
        Al editar:
        - Si detalles_data tiene exactamente 1 producto y es el mismo que la compra actual
          → actualiza normalmente.
        - Si hay múltiples productos → actualiza la compra actual con el primer item
          y crea nuevas Compras para los demás (mismos campos comunes).
        - Si se eliminó el producto original y hay otros → actualiza con el primero
          de la lista y crea el resto.
        """
        compra = self.get_object()
        detalles_json = request.POST.get('detalles_data', '[]')

        try:
            detalles = json.loads(detalles_json)
        except (json.JSONDecodeError, TypeError):
            detalles = []

        if not detalles:
            messages.error(request, 'Debe haber al menos un producto en la compra.')
            return self.render_to_response(self.get_context_data(object=compra))

        # Campos comunes
        proveedor_id     = request.POST.get('proveedor')
        administrador_id = request.POST.get('administrador')
        estado           = request.POST.get('estado', compra.estado)
        metodo_pago      = request.POST.get('metodo_pago', compra.metodo_pago)
        numero_factura   = request.POST.get('numero_factura', compra.numero_factura or '')
        observaciones    = request.POST.get('observaciones', compra.observaciones or '')

        try:
            proveedor     = Proveedor.objects.get(pk=proveedor_id)
            administrador = Administrador.objects.get(pk=administrador_id)
        except (Proveedor.DoesNotExist, Administrador.DoesNotExist, ValueError, TypeError) as e:
            messages.error(request, f'Proveedor o administrador inválido: {e}')
            return self.render_to_response(self.get_context_data(object=compra))

        fecha_compra = compra.fecha_compra  # En edición la fecha no cambia

        try:
            with transaction.atomic():
                # Primer item → actualiza la compra existente
                primer_item = detalles[0]
                producto_principal = Producto.objects.get(pk=primer_item['producto'])

                # Guardar referencia al estado/cantidad anterior para ajuste de stock
                # (el método save() del modelo se encarga del ajuste automático)
                compra.proveedor       = proveedor
                compra.producto        = producto_principal
                compra.cantidad        = int(primer_item['cantidad'])
                compra.precio_unitario = Decimal(str(primer_item['precio_unitario']))
                compra.estado          = estado
                compra.metodo_pago     = metodo_pago
                compra.numero_factura  = numero_factura
                compra.observaciones   = observaciones
                compra.save()  # El modelo maneja el ajuste de stock automáticamente

                # Items adicionales → nuevas Compras
                for item in detalles[1:]:
                    producto_extra = Producto.objects.get(pk=item['producto'])
                    Compra.objects.create(
                        proveedor      = proveedor,
                        producto       = producto_extra,
                        cantidad       = int(item['cantidad']),
                        precio_unitario= Decimal(str(item['precio_unitario'])),
                        fecha_compra   = fecha_compra,
                        administrador  = administrador,
                        estado         = estado,
                        metodo_pago    = metodo_pago,
                        numero_factura = numero_factura,
                        observaciones  = observaciones,
                    )

        except Exception as e:
            messages.error(request, f'Error al actualizar la compra: {e}')
            return self.render_to_response(self.get_context_data(object=compra))

        url = reverse('apl_euphoria:compra_lista') + '?action=updated'
        return HttpResponseRedirect(url)


class CompraDeleteView(PermissionRedirectMixin, DeleteView):
    model = Compra
    template_name = "Compras/eliminar.html"
    permission_required = 'apl_euphoria.delete_compra'
    raise_exception = True

    def form_valid(self, form):
        compra = self.get_object()

        # ✅ Bloquear si ya fue recibida
        if compra.estado == 'recibida':
            messages.error(self.request, 'No se puede eliminar una compra que ya fue recibida.')
            return redirect('apl_euphoria:compra_lista')

        compra.delete()
        url = reverse('apl_euphoria:compra_lista') + '?action=deleted'
        return HttpResponseRedirect(url)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar compra'
        return context