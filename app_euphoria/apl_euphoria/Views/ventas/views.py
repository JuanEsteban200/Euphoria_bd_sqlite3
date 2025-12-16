from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, get_object_or_404
from apl_euphoria.models import Venta, Vendedor, DetalleVenta, Producto, Pedido, Cliente, Factura
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from apl_euphoria.forms import VentaForm, DetalleVentaForm
from django.contrib import messages
from django.forms import inlineformset_factory
from django.core.serializers.json import DjangoJSONEncoder
from decimal import Decimal
import json
from django.db import transaction
from django.http import HttpResponseRedirect, JsonResponse
from django.db.models import Q, Count, Sum
from django.utils import timezone
from datetime import datetime


class DecimalEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


DetalleVentaFormSet = inlineformset_factory(Venta, DetalleVenta, form=DetalleVentaForm, extra=0, can_delete=True)


def generar_factura_automatica(venta, request=None):
    """
    Función reutilizable para generar factura automática cuando una venta se marca como pagada
    """
    try:
        # Verificar si ya existe una factura para esta venta
        if Factura.objects.filter(venta=venta).exists():
            if request:
                messages.warning(request, f'Ya existe una factura para la venta #{venta.id_venta}')
            return Factura.objects.get(venta=venta)

        # Obtener datos del cliente
        cliente = venta.id_cliente
        nombre_cliente = cliente.nombre_completo if cliente else "Cliente no registrado"

        # Intentar obtener email de diferentes formas
        email = None
        if cliente:
            if hasattr(cliente, 'email') and cliente.email:
                email = cliente.email
            elif hasattr(cliente, 'user') and cliente.user and hasattr(cliente.user, 'email'):
                email = cliente.user.email

        # Intentar obtener identificación
        identificacion = ""
        if cliente:
            if hasattr(cliente, 'identificacion') and cliente.identificacion:
                identificacion = cliente.identificacion
            elif hasattr(cliente, 'numero_documento'):
                identificacion = cliente.numero_documento

        # Calcular subtotal, impuesto y total (IVA 19%)
        # Si el total incluye IVA, calcular desglose
        subtotal = venta.total / Decimal('1.19')
        impuesto = venta.total - subtotal

        # Generar número de factura secuencial
        ultima_factura = Factura.objects.order_by('-id').first()
        if ultima_factura and ultima_factura.numero_factura:
            try:
                # Extraer número de formato FACT-0001
                ultimo_numero = int(ultima_factura.numero_factura.split('-')[1])
                nuevo_numero = f"FACT-{ultimo_numero + 1:04d}"
            except (IndexError, ValueError):
                nuevo_numero = f"FACT-{Factura.objects.count() + 1:04d}"
        else:
            nuevo_numero = "FACT-0001"

        # Crear la factura
        factura = Factura.objects.create(
            venta=venta,
            numero_factura=nuevo_numero,
            nombre_cliente=nombre_cliente,
            identificacion=identificacion,
            email=email,
            subtotal=subtotal,
            impuesto=impuesto,
            total=venta.total,
            fecha_emision=timezone.now(),
            estado='enviada' if not venta.id_pedido_web else 'no_enviada'
        )

        if request:
            messages.info(request, f'Factura {nuevo_numero} generada automáticamente para venta #{venta.id_venta}')

        return factura

    except Exception as e:
        if request:
            messages.error(request, f'Error al generar factura automática: {str(e)}')
        print(f"Error generando factura automática: {e}")
        return None


class VentaListView(ListView):
    model = Venta
    template_name = "Ventas/lista_ventas.html"
    context_object_name = 'ventas'
    paginate_by = 10

    def get_paginate_by(self, queryset):
        per_page = self.request.GET.get('per_page', '10')
        try:
            return int(per_page)
        except ValueError:
            return 10

    def get_queryset(self):
        queryset = self.model.objects.select_related(
            'id_vendedor',
            'id_cliente',
            'id_pedido_web',
            'id_pedido_web__cliente',
            'id_cliente__user'
        ).prefetch_related(
            'detalles__producto',
            'detalles__producto__categoria',
            'detalles__producto__marca'
        )

        # === FILTRO POR TIPO DE VENTA ===
        tipo_venta = self.request.GET.get('tipo_venta')
        if tipo_venta == 'presencial':
            queryset = queryset.filter(id_pedido_web__isnull=True)
        elif tipo_venta == 'pedido_web':
            queryset = queryset.filter(id_pedido_web__isnull=False)

        # === FILTRO POR ESTADO DE PAGO ===
        estado_pago = self.request.GET.get('estado_pago')
        if estado_pago:
            queryset = queryset.filter(estado_pago=estado_pago)

        # === FILTRO POR FECHAS (CORREGIDO PARA INPUT TYPE="DATE") ===
        fecha_inicio = self.request.GET.get('fecha_inicio')
        fecha_fin = self.request.GET.get('fecha_fin')

        if fecha_inicio:
            try:
                # Parsear formato YYYY-MM-DD que viene del input type="date"
                fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d')
                fecha_inicio_obj = timezone.make_aware(fecha_inicio_obj)
                queryset = queryset.filter(fecha__gte=fecha_inicio_obj)
            except (ValueError, TypeError):
                pass

        if fecha_fin:
            try:
                # Parsear formato YYYY-MM-DD que viene del input type="date"
                fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d')
                # Incluir todo el día hasta las 23:59:59
                fecha_fin_obj = fecha_fin_obj.replace(hour=23, minute=59, second=59)
                fecha_fin_obj = timezone.make_aware(fecha_fin_obj)
                queryset = queryset.filter(fecha__lte=fecha_fin_obj)
            except (ValueError, TypeError):
                pass

        # === BÚSQUEDA GENERAL ===
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                Q(id_venta__icontains=q) |
                Q(id_cliente__nombre_completo__icontains=q) |
                Q(id_cliente__user__email__icontains=q) |
                Q(id_vendedor__nombre_completo__icontains=q) |
                Q(metodo_pago__icontains=q)
            )

        return queryset.order_by('-fecha', '-id_venta')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Ventas'
        context['venta_crear_url'] = 'apl_euphoria:venta_crear'
        context['venta_editar_url'] = 'apl_euphoria:venta_editar'
        context['venta_eliminar_url'] = 'apl_euphoria:venta_eliminar'

        # === ESTADÍSTICAS ===
        todas_ventas = Venta.objects.all()
        context['estadisticas'] = {
            'total_ventas': todas_ventas.count(),
            'presenciales': todas_ventas.filter(id_pedido_web__isnull=True).count(),
            'pedidos_web': todas_ventas.filter(id_pedido_web__isnull=False).count(),
            'pagado': todas_ventas.filter(estado_pago='PA').count(),
            'pendiente': todas_ventas.filter(estado_pago='PE').count(),
            'parcial': todas_ventas.filter(estado_pago='PC').count(),
            'cancelado': todas_ventas.filter(estado_pago='CA').count(),
        }

        # === ENRIQUECER VENTAS CON INFORMACIÓN ADICIONAL ===
        ventas_estructuradas = []
        for venta in context['ventas']:
            # Determinar si se puede editar o eliminar
            # No se puede si está pagada (PA)
            puede_editar_eliminar = venta.estado_pago != 'PA'

            item_dict = {
                'venta': venta,
                'tipo_venta': 'pedido_web' if venta.id_pedido_web else 'presencial',
                'puede_editar_eliminar': puede_editar_eliminar,
                'detalles_json': json.dumps([
                    {
                        'id': detalle.id,
                        'producto': {'nombre': detalle.producto.nombre},
                        'cantidad': float(detalle.cantidad),
                        'precio_unitario': float(detalle.precio_unitario),
                        'subtotal': float(detalle.subtotal)
                    } for detalle in venta.detalles.all()
                ], cls=DecimalEncoder)
            }
            ventas_estructuradas.append(item_dict)

        context['ventas'] = ventas_estructuradas

        # === FILTROS ACTUALES ===
        context['filter_tipo_venta'] = self.request.GET.get('tipo_venta', '')
        context['filter_estado_pago'] = self.request.GET.get('estado_pago', '')
        context['filter_q'] = self.request.GET.get('q', '')
        context['per_page'] = self.request.GET.get('per_page', '10')
        context['filter_fecha_inicio'] = self.request.GET.get('fecha_inicio', '')
        context['filter_fecha_fin'] = self.request.GET.get('fecha_fin', '')

        return context


class VentaCreateView(CreateView):
    model = Venta
    form_class = VentaForm
    template_name = "Ventas/crear.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Venta'

        if self.request.POST:
            context['detalle_formset'] = DetalleVentaFormSet(self.request.POST)
        else:
            context['detalle_formset'] = DetalleVentaFormSet()

        # Cargar productos
        try:
            productos = Producto.objects.select_related('categoria', 'marca').filter(cantidades__gt=0)
            productos_list = []
            for p in productos:
                productos_list.append({
                    'id_producto': p.id_producto,
                    'nombre': p.nombre,
                    'precio': float(p.precio),
                    'cantidades': p.cantidades,
                    'categoria': p.categoria.nombre if p.categoria else '',
                    'marca': p.marca.nombre if p.marca else ''
                })
            context['productos_json'] = json.dumps(productos_list, cls=DecimalEncoder)
        except Exception as e:
            print(f"Error cargando productos: {e}")
            context['productos_json'] = json.dumps([])

        # Cargar vendedores
        try:
            vendedores = Vendedor.objects.filter(estado='A').values('id_vendedor', 'nombre_completo')
            context['vendedores_json'] = json.dumps(list(vendedores))
        except Exception as e:
            context['vendedores_json'] = json.dumps([])

        # Cargar clientes
        try:
            clientes = Cliente.objects.select_related('user').values(
                'id_cliente', 'nombre_completo', 'numero_telefono', 'email'
            ).order_by('nombre_completo')
            context['clientes_json'] = json.dumps(list(clientes))
        except Exception as e:
            context['clientes_json'] = json.dumps([])

        # Preservar productos cuando hay error de validación
        if self.request.POST and self.request.POST.get('detalles_data'):
            try:
                context['detalles_preservados'] = self.request.POST.get('detalles_data')
            except:
                context['detalles_preservados'] = None

        return context

    def form_valid(self, form):
        tipo_venta = self.request.POST.get('tipo_venta_hidden', 'presencial')

        if tipo_venta == 'presencial':
            return self._procesar_venta_presencial(form)
        elif tipo_venta == 'pedido':
            return self._procesar_venta_pedido(form)
        else:
            messages.error(self.request, 'Tipo de venta no válido.')
            return self.form_invalid(form)

    def form_invalid(self, form):
        context = self.get_context_data(form=form)
        if self.request.POST.get('detalles_data'):
            context['detalles_preservados'] = self.request.POST.get('detalles_data')
        return self.render_to_response(context)

    def _procesar_venta_presencial(self, form):
        detalles_data_json = self.request.POST.get('detalles_data')
        if not detalles_data_json:
            messages.error(self.request, 'Debe agregar productos a la venta.')
            return self.form_invalid(form)

        try:
            detalles_data = json.loads(detalles_data_json)
            if not detalles_data:
                messages.error(self.request, 'Debe agregar al menos un producto.')
                return self.form_invalid(form)

            with transaction.atomic():
                venta = form.save(commit=False)
                venta.id_pedido = None
                venta.id_pedido_web = None
                venta.total = Decimal('0.00')
                venta.save()

                total_calculado = Decimal('0.00')
                for detalle_data in detalles_data:
                    producto = Producto.objects.get(id_producto=detalle_data['producto'])
                    if producto.cantidades < detalle_data['cantidad']:
                        messages.error(self.request, f'Stock insuficiente para {producto.nombre}')
                        raise ValueError("Stock insuficiente")

                    detalle = DetalleVenta(
                        venta=venta,
                        producto=producto,
                        cantidad=detalle_data['cantidad'],
                        precio_unitario=Decimal(str(detalle_data['precio_unitario']))
                    )
                    detalle.save()
                    total_calculado += detalle.subtotal
                    producto.cantidades -= detalle_data['cantidad']
                    producto.save()

                venta.total = total_calculado
                venta.save()

                # ======= NUEVO: GENERAR FACTURA SI LA VENTA ES PAGADA =======
                if venta.estado_pago == 'PA':  # PA = Pagado
                    generar_factura_automatica(venta, self.request)
                # ============================================================

            messages.success(self.request, 'Venta creada exitosamente.')
            return HttpResponseRedirect(self.success_url)

        except Exception as e:
            messages.error(self.request, f'Error al crear la venta: {str(e)}')
            return self.form_invalid(form)

    def _procesar_venta_pedido(self, form):
        try:
            with transaction.atomic():
                venta = form.save(commit=False)
                if not venta.id_pedido or not venta.id_cliente:
                    messages.error(self.request, 'Debe seleccionar un pedido válido.')
                    return self.form_invalid(form)

                if venta.id_pedido.estado not in ['P', 'E']:
                    messages.error(self.request, f'El pedido no se puede procesar.')
                    return self.form_invalid(form)

                venta.total = Decimal('0.00')
                venta.save()

                total_calculado = Decimal('0.00')
                for detalle_pedido in venta.id_pedido.detalles.all():
                    if detalle_pedido.producto.cantidades < detalle_pedido.cantidad:
                        messages.error(self.request, f'Stock insuficiente para {detalle_pedido.producto.nombre}')
                        raise ValueError("Stock insuficiente")

                    DetalleVenta.objects.create(
                        venta=venta,
                        producto=detalle_pedido.producto,
                        cantidad=detalle_pedido.cantidad,
                        precio_unitario=detalle_pedido.precio_unitario
                    )
                    total_calculado += detalle_pedido.subtotal
                    detalle_pedido.producto.cantidades -= detalle_pedido.cantidad
                    detalle_pedido.producto.save()

                venta.total = total_calculado
                venta.save()
                venta.id_pedido.estado = 'C'
                venta.id_pedido.save()

                # ======= NUEVO: GENERAR FACTURA SI ES PAGADO =======
                if venta.estado_pago == 'PA':  # PA = Pagado
                    generar_factura_automatica(venta, self.request)
                # ===================================================

            messages.success(self.request, f'Venta del pedido #{venta.id_pedido.id_pedido} procesada exitosamente.')
            return HttpResponseRedirect(self.success_url)

        except Exception as e:
            messages.error(self.request, f'Error al procesar venta por pedido: {str(e)}')
            return self.form_invalid(form)


class VentaUpdateView(UpdateView):
    model = Venta
    form_class = VentaForm
    template_name = "Ventas/editar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    pk_url_kwarg = 'id_venta'

    # Protección: no permitir editar si la venta está pagada
    def dispatch(self, request, *args, **kwargs):
        venta = self.get_object()
        if venta.estado_pago == 'PA':
            messages.error(request, 'No se puede editar una venta ya pagada.')
            return redirect('apl_euphoria:venta_lista')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar Venta #{self.object.id_venta}'
        context['es_venta_pedido'] = bool(self.object.id_pedido or self.object.id_pedido_web)

        # Productos disponibles (solo presenciales)
        if not context['es_venta_pedido']:
            productos = Producto.objects.values('id_producto', 'nombre', 'precio')
            context['productos_json'] = json.dumps(list(productos), cls=DecimalEncoder)

            # Detalles actuales para precargar en edición
            detalles_existentes = self.object.detalles.values(
                'producto__id_producto', 'producto__nombre',
                'cantidad', 'precio_unitario'
            )
            context['detalles_existentes_json'] = json.dumps([{
                'producto': d['producto__id_producto'],
                'nombre': d['producto__nombre'],
                'cantidad': float(d['cantidad']),
                'precio_unitario': float(d['precio_unitario'])
            } for d in detalles_existentes], cls=DecimalEncoder)
        else:
            context['productos_json'] = json.dumps([])
            context['detalles_existentes_json'] = json.dumps([])

        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                venta = form.save(commit=False)
                estado_pago_anterior = Venta.objects.get(pk=venta.pk).estado_pago

                if venta.id_pedido or venta.id_pedido_web:
                    venta.save()

                    # ======= NUEVO: VERIFICAR SI CAMBIÓ A PAGADO =======
                    if estado_pago_anterior != 'PA' and venta.estado_pago == 'PA':
                        generar_factura_automatica(venta, self.request)
                    # ===================================================

                    messages.success(self.request, 'Venta actualizada correctamente.')
                    return HttpResponseRedirect(self.success_url)

                # Venta presencial
                detalles_json = self.request.POST.get('detalles_data', '[]')
                detalles_data = json.loads(detalles_json)

                if not detalles_data:
                    messages.error(self.request, 'Debe agregar al menos un producto.')
                    return self.form_invalid(form)

                # Restaurar stock anterior
                for detalle in venta.detalles.all():
                    producto = detalle.producto
                    producto.cantidades += detalle.cantidad
                    producto.save()

                venta.detalles.all().delete()

                total = Decimal('0.0')
                for item in detalles_data:
                    producto = Producto.objects.get(id_producto=item['producto'])
                    cantidad = Decimal(str(item['cantidad']))

                    if producto.cantidades < cantidad:
                        messages.error(self.request, f'Stock insuficiente para {producto.nombre}')
                        return self.form_invalid(form)

                    detalle = DetalleVenta(
                        venta=venta,
                        producto=producto,
                        cantidad=cantidad,
                        precio_unitario=Decimal(str(item['precio_unitario']))
                    )
                    detalle.save()
                    total += detalle.subtotal

                    producto.cantidades -= cantidad
                    producto.save()

                venta.total = total
                venta.save()

                # ======= NUEVO: VERIFICAR SI CAMBIÓ A PAGADO =======
                if estado_pago_anterior != 'PA' and venta.estado_pago == 'PA':
                    generar_factura_automatica(venta, self.request)
                # ===================================================

                messages.success(self.request, 'Venta actualizada correctamente.')
                return HttpResponseRedirect(self.success_url)

        except Exception as e:
            messages.error(self.request, f'Error al actualizar la venta: {str(e)}')
            return self.form_invalid(form)

    def form_invalid(self, form):
        # Al fallar, preservar los detalles para no perderlos
        detalles_json = self.request.POST.get('detalles_data')
        if detalles_json:
            form.data = form.data.copy()
            # Django no permite inyectar directamente, pero el JS lo restaurará desde el input hidden
        return super().form_invalid(form)


class VentaDeleteView(DeleteView):
    model = Venta
    template_name = "Ventas/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    pk_url_kwarg = 'id_venta'
    context_object_name = 'venta'

    def dispatch(self, request, *args, **kwargs):
        venta = self.get_object()
        if venta.estado_pago == 'PA':
            return redirect(
                f"{reverse_lazy('apl_euphoria:venta_lista')}?alert_type=error&alert_message=No+se+puede+eliminar+una+venta+ya+pagada")
        return super().dispatch(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                venta = self.get_object()
                venta_id = venta.id_venta

                # Devolver stock
                for detalle in venta.detalles.all():
                    producto = detalle.producto
                    producto.cantidades += detalle.cantidad
                    producto.save()

                if venta.id_pedido:
                    venta.id_pedido.estado = 'P'
                    venta.id_pedido.save()

                venta.delete()

                # Redirigir con parámetros GET
                return redirect(
                    f"{self.success_url}?alert_type=success&alert_message=Venta+{venta_id}+eliminada+correctamente")

        except Exception as e:
            return redirect(f"{self.success_url}?alert_type=error&alert_message=Error+al+eliminar+la+venta%3A+{str(e)}")


# ============================================================================
# FUNCIÓN PARA DEVOLVER DATOS DEL PEDIDO WEB EN JSON (PARA EL MODAL)
# ============================================================================
def pedido_json(request, pedido_id):
    """
    Vista que devuelve los datos de un pedido web (PedidoCarrito) en formato JSON
    """
    from carrito.models import PedidoCarrito, DetallePedidoCarrito

    pedido = get_object_or_404(PedidoCarrito, id=pedido_id)
    detalles = DetallePedidoCarrito.objects.filter(pedido=pedido).select_related('producto')

    # Intentar obtener el nombre completo de diferentes formas
    nombre_completo = getattr(pedido, 'nombre_completo', None) or \
                      getattr(pedido, 'cliente', None) and getattr(pedido.cliente, 'nombre_completo', 'Sin nombre') or \
                      'Sin nombre'

    # Intentar obtener el teléfono
    telefono = getattr(pedido, 'telefono', None) or \
               getattr(pedido, 'telefono_contacto', None) or \
               'Sin teléfono'

    # Intentar obtener el email
    email = getattr(pedido, 'email', None) or \
            (hasattr(pedido, 'cliente') and hasattr(pedido.cliente, 'email') and pedido.cliente.email) or \
            'Sin email'

    return JsonResponse({
        'pedido': {
            'id': pedido.id,
            'nombre_completo': nombre_completo,
            'telefono': telefono,
            'email': email,
            'requiere_factura_fisica': getattr(pedido, 'requiere_factura_fisica', False) or getattr(pedido,
                                                                                                    'requiere_factura',
                                                                                                    False),
            'direccion': getattr(pedido, 'direccion', None) or getattr(pedido, 'direccion_entrega', 'Sin dirección'),
            'direccion_secundaria': getattr(pedido, 'direccion_secundaria', '') or getattr(pedido,
                                                                                           'referencia_direccion', ''),
            'ciudad': getattr(pedido, 'ciudad', 'Sin ciudad'),
            'departamento': getattr(pedido, 'departamento', 'Sin departamento'),
            'fecha_creacion': pedido.fecha.strftime('%d/%m/%Y %H:%M') if hasattr(pedido, 'fecha') else 'Sin fecha',
            'metodo_pago_display': pedido.get_metodo_pago_display() if hasattr(pedido,
                                                                               'get_metodo_pago_display') else 'Sin método',
            'estado_pago': getattr(pedido, 'estado_pago', 'Pagado'),
            'total': str(pedido.total) if hasattr(pedido, 'total') else '0',
            'notas': getattr(pedido, 'notas', '') or getattr(pedido, 'observaciones', '') or ''
        },
        'detalles': [
            {
                'producto': {
                    'nombre': detalle.producto.nombre
                },
                'cantidad': detalle.cantidad,
                'precio_unitario': f'${float(detalle.precio_unitario):,.0f}',
                'subtotal': f'${float(detalle.subtotal):,.0f}'
            }
            for detalle in detalles
        ]
    })