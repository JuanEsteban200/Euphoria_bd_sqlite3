from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from apl_euphoria.models import Venta, Vendedor, DetalleVenta, Producto, Pedido, Cliente
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from apl_euphoria.forms import VentaForm, DetalleVentaForm
from django.contrib import messages
from django.forms import inlineformset_factory
from django.core.serializers.json import DjangoJSONEncoder
from decimal import Decimal
import json
from django.db import transaction
import random
from dal import autocomplete
import string


class DecimalEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


# Formsets
DetalleVentaFormSet = inlineformset_factory(Venta, DetalleVenta, form=DetalleVentaForm, extra=0, can_delete=True)


#@method_decorator(login_required, name='dispatch')
class VentaListView(ListView):
    model = Venta
    template_name = "Ventas/lista_ventas.html"
    context_object_name = 'ventas'
    paginate_by = 10

    def get_queryset(self):
        # Optimizar consultas con select_related y prefetch_related
        return self.model.objects.select_related(
            'id_vendedor',
            'id_cliente',
            'id_pedido',
            'id_cliente__user'
        ).prefetch_related(
            'detalles__producto',
            'detalles__producto__categoria',
            'detalles__producto__marca'
        ).order_by('-fecha', '-id_venta')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Ventas'
        context['venta_crear_url'] = 'apl_euphoria:venta_crear'
        context['venta_editar_url'] = 'apl_euphoria:venta_editar'
        context['venta_eliminar_url'] = 'apl_euphoria:venta_eliminar'

        # Estructurar datos según lo que espera el template
        ventas_estructuradas = []
        for venta in context['ventas']:
            item_dict = {
                'venta': venta,  # El objeto venta completo
                'tipo_venta': 'pedido' if venta.id_pedido else 'presencial',
                'detalles_json': json.dumps([
                    {
                        'id': detalle.id,
                        'producto': {
                            'nombre': detalle.producto.nombre
                        },
                        'cantidad': float(detalle.cantidad),
                        'precio_unitario': float(detalle.precio_unitario),
                        'subtotal': float(detalle.subtotal)
                    } for detalle in venta.detalles.all()
                ], cls=DecimalEncoder)
            }
            ventas_estructuradas.append(item_dict)

        # Reemplazar el contexto de ventas con la estructura correcta
        context['ventas'] = ventas_estructuradas

        # Mantener también los datos JSON para DataTables si es necesario
        ventas_data = []
        for item in ventas_estructuradas:
            venta = item['venta']
            venta_dict = {
                'id_venta': venta.id_venta,
                'fecha': venta.fecha.strftime('%d/%m/%Y') if venta.fecha else '',
                'vendedor': venta.id_vendedor.nombre_completo if venta.id_vendedor else 'Sin vendedor',
                'cliente': venta.id_cliente.nombre_completo if venta.id_cliente else 'Cliente no especificado',
                'metodo_pago': venta.get_metodo_pago_display() if venta.metodo_pago else 'No especificado',
                'total': float(venta.total),
                'tipo_venta': 'Pedido' if venta.id_pedido else 'Presencial',
                'pedido_id': venta.id_pedido.id_pedido if venta.id_pedido else None,
                'detalles': [
                    {
                        'producto_nombre': detalle.producto.nombre,
                        'cantidad': detalle.cantidad,
                        'precio_unitario': float(detalle.precio_unitario),
                        'subtotal': float(detalle.subtotal)
                    } for detalle in venta.detalles.all()
                ]
            }
            ventas_data.append(venta_dict)

        context['ventas_json'] = json.dumps(ventas_data, cls=DecimalEncoder)
        return context


#@method_decorator(login_required, name='dispatch')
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

        # Cargar productos para el formulario
        try:
            productos = Producto.objects.select_related('categoria', 'marca').filter(stock__gt=0)
            productos_list = []
            for producto in productos:
                producto_dict = {
                    'id_producto': producto.id_producto,
                    'nombre': producto.nombre,
                    'precio': float(producto.precio),
                    'stock': producto.stock,
                    'categoria': producto.categoria.nombre if producto.categoria else '',
                    'marca': producto.marca.nombre if producto.marca else ''
                }
                productos_list.append(producto_dict)

            context['productos_json'] = json.dumps(productos_list, cls=DecimalEncoder)
        except Exception as e:
            print(f"Error cargando productos: {e}")
            context['productos_json'] = json.dumps([])

        # Cargar vendedores activos con nombre_completo
        try:
            vendedores = Vendedor.objects.filter(estado='A').values('id_vendedor', 'nombre_completo')
            context['vendedores_json'] = json.dumps(list(vendedores))
        except Exception as e:
            print(f"Error cargando vendedores: {e}")
            context['vendedores_json'] = json.dumps([])

        # Cargar clientes con nombre_completo
        try:
            clientes = Cliente.objects.select_related('user').values(
                'id_cliente', 'nombre_completo', 'numero_telefono', 'email'
            ).order_by('nombre_completo')
            context['clientes_json'] = json.dumps(list(clientes))
        except Exception as e:
            print(f"Error cargando clientes: {e}")
            context['clientes_json'] = json.dumps([])

        # Cargar pedidos disponibles para procesar
        try:
            pedidos_ya_procesados = Venta.objects.filter(
                id_pedido__isnull=False
            ).values_list('id_pedido', flat=True)

            pedidos_queryset = Pedido.objects.select_related('id_cliente').prefetch_related(
                'detalles__producto'
            ).filter(
                estado__in=['P', 'E']  # Pendiente y En proceso
            ).exclude(
                id_pedido__in=pedidos_ya_procesados
            ).order_by('-fecha')

            pedidos_list = []
            for pedido in pedidos_queryset:
                try:
                    total_pedido = sum(
                        detalle.cantidad * detalle.precio_unitario
                        for detalle in pedido.detalles.all()
                    )

                    pedido_dict = {
                        'id_pedido': pedido.id_pedido,
                        'cliente_id': pedido.id_cliente.id_cliente,
                        'cliente_nombre_completo': pedido.id_cliente.nombre_completo,  # Fixed: Changed from 'cliente_nombre'
                        'fecha': pedido.fecha.strftime('%d/%m/%Y'),
                        'estado': pedido.get_estado_display(),
                        'total': float(total_pedido),
                        'detalles': [
                            {
                                'producto_id': detalle.producto.id_producto,
                                'producto_nombre': detalle.producto.nombre,
                                'cantidad': detalle.cantidad,
                                'precio_unitario': float(detalle.precio_unitario)
                            } for detalle in pedido.detalles.all()
                        ]
                    }
                    pedidos_list.append(pedido_dict)
                except Exception as e:
                    print(f"Error procesando pedido {pedido.id_pedido}: {e}")
                    continue

            context['pedidos_json'] = json.dumps(pedidos_list, cls=DecimalEncoder)
        except Exception as e:
            print(f"Error cargando pedidos: {e}")
            context['pedidos_json'] = json.dumps([])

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
                venta.total = Decimal('0.00')
                venta.save()

                total_calculado = Decimal('0.00')
                for detalle_data in detalles_data:
                    producto = Producto.objects.get(id_producto=detalle_data['producto'])

                    # Verificar stock disponible
                    if producto.stock < detalle_data['cantidad']:
                        raise ValueError(f'Stock insuficiente para {producto.nombre}')

                    detalle = DetalleVenta(
                        venta=venta,
                        producto=producto,
                        cantidad=detalle_data['cantidad'],
                        precio_unitario=Decimal(str(detalle_data['precio_unitario']))
                    )
                    detalle.save()
                    total_calculado += detalle.subtotal

                    # Actualizar stock del producto
                    producto.stock -= detalle_data['cantidad']
                    producto.save()

                venta.total = total_calculado
                venta.save()

            messages.success(self.request, 'Venta creada exitosamente.')
            return redirect(self.success_url)

        except Exception as e:
            print(f"Error en venta presencial: {e}")
            messages.error(self.request, f'Error al crear la venta: {str(e)}')
            return self.form_invalid(form)

    def _procesar_venta_pedido(self, form):
        try:
            with transaction.atomic():
                venta = form.save(commit=False)

                if not venta.id_pedido or not venta.id_cliente:
                    messages.error(self.request, 'Debe seleccionar un pedido válido.')
                    return self.form_invalid(form)

                # Verificar estado del pedido
                if venta.id_pedido.estado not in ['P', 'E']:
                    messages.error(
                        self.request,
                        f'El pedido está en estado "{venta.id_pedido.get_estado_display()}" y no se puede procesar.'
                    )
                    return self.form_invalid(form)

                venta.total = Decimal('0.00')
                venta.save()

                total_calculado = Decimal('0.00')
                for detalle_pedido in venta.id_pedido.detalles.all():
                    # Verificar stock
                    if detalle_pedido.producto.stock < detalle_pedido.cantidad:
                        raise ValueError(f'Stock insuficiente para {detalle_pedido.producto.nombre}')

                    detalle_venta = DetalleVenta(
                        venta=venta,
                        producto=detalle_pedido.producto,
                        cantidad=detalle_pedido.cantidad,
                        precio_unitario=detalle_pedido.precio_unitario
                    )
                    detalle_venta.save()
                    total_calculado += detalle_venta.subtotal

                    # Actualizar stock
                    detalle_pedido.producto.stock -= detalle_pedido.cantidad
                    detalle_pedido.producto.save()

                venta.total = total_calculado
                venta.save()

                # Cambiar estado del pedido a Completado
                venta.id_pedido.estado = 'C'
                venta.id_pedido.save()

            messages.success(self.request, f'Venta del pedido #{venta.id_pedido.id_pedido} procesada exitosamente.')
            return redirect(self.success_url)

        except Exception as e:
            print(f"Error en venta por pedido: {e}")
            messages.error(self.request, f'Error al procesar la venta: {str(e)}')
            return self.form_invalid(form)


#@method_decorator(login_required, name='dispatch')
class VentaUpdateView(UpdateView):
    model = Venta
    form_class = VentaForm
    template_name = "Ventas/editar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    pk_url_kwarg = 'id_venta'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Editar Venta #{self.object.id_venta}'
        context['es_venta_pedido'] = bool(self.object.id_pedido)

        if self.request.POST:
            context['detalle_formset'] = DetalleVentaFormSet(
                self.request.POST,
                instance=self.object
            )
        else:
            context['detalle_formset'] = DetalleVentaFormSet(instance=self.object)

        # Cargar datos necesarios para la edición
        try:
            productos = Producto.objects.select_related('categoria', 'marca')
            productos_list = [
                {
                    'id_producto': p.id_producto,
                    'nombre': p.nombre,
                    'precio': float(p.precio),
                    'stock': p.stock
                } for p in productos
            ]
            context['productos_json'] = json.dumps(productos_list, cls=DecimalEncoder)
        except Exception as e:
            context['productos_json'] = json.dumps([])

        return context

    def form_valid(self, form):
        try:
            with transaction.atomic():
                # Restaurar stock de productos de detalles eliminados
                detalles_originales = DetalleVenta.objects.filter(venta=self.object)

                # Procesar formset de detalles
                detalle_formset = DetalleVentaFormSet(
                    self.request.POST,
                    instance=self.object
                )

                if detalle_formset.is_valid():
                    # Guardar la venta
                    venta = form.save(commit=False)

                    # Restaurar stock de productos eliminados
                    for detalle_original in detalles_originales:
                        if not any(
                            detalle_form.instance.id == detalle_original.id
                            for detalle_form in detalle_formset.forms
                            if detalle_form.instance.id
                        ):
                            # Este detalle fue eliminado, restaurar stock
                            producto = detalle_original.producto
                            producto.stock += detalle_original.cantidad
                            producto.save()

                    # Guardar detalles y calcular total
                    detalle_formset.save()

                    # Recalcular total
                    total_calculado = sum(
                        detalle.subtotal for detalle in venta.detalles.all()
                    )
                    venta.total = total_calculado
                    venta.save()

                    messages.success(self.request, 'Venta actualizada correctamente.')
                    return redirect(self.success_url)
                else:
                    messages.error(self.request, 'Error en los detalles de la venta.')
                    return self.form_invalid(form)

        except Exception as e:
            print(f"Error actualizando venta: {e}")
            messages.error(self.request, f'Error al actualizar la venta: {str(e)}')
            return self.form_invalid(form)


#@method_decorator(login_required, name='dispatch')
class VentaDeleteView(DeleteView):
    model = Venta
    template_name = "Ventas/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    pk_url_kwarg = 'id_venta'
    context_object_name = 'venta'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = f'Eliminar Venta #{self.object.id_venta}'
        context['cancelar_url'] = reverse_lazy('apl_euphoria:venta_lista')
        return context

    def delete(self, request, *args, **kwargs):
        try:
            with transaction.atomic():
                venta = self.get_object()

                # Restaurar stock de productos
                for detalle in venta.detalles.all():
                    producto = detalle.producto
                    producto.stock += detalle.cantidad
                    producto.save()

                # Si la venta está asociada a un pedido, cambiar estado del pedido
                if venta.id_pedido:
                    venta.id_pedido.estado = 'P'  # Volver a Pendiente
                    venta.id_pedido.save()

                messages.success(request, f'Venta #{venta.id_venta} eliminada correctamente.')
                return super().delete(request, *args, **kwargs)
        except Exception as e:
            print(f"Error eliminando venta: {e}")
            messages.error(request, f'Error al eliminar la venta: {str(e)}')
            return redirect(self.success_url)
class VendedorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # Asegúrate de que el usuario esté autenticado
        if not self.request.user.is_authenticated:
            return Vendedor.objects.none()
        
        # Filtra los vendedores según lo que el usuario escriba
        qs = Vendedor.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs
