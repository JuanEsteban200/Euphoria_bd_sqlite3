from django.shortcuts import redirect, render, get_object_or_404
from apl_euphoria.models import Venta, Vendedor, DetalleVenta, Producto, Pedido, DetallePedido, Cliente
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from apl_euphoria.forms import VentaForm, DetalleVentaForm
from django.contrib import messages
from django.forms import inlineformset_factory
from django.core.serializers.json import DjangoJSONEncoder
from decimal import Decimal
import json
from django.db import transaction
import random
import string
from dal import autocomplete

class DecimalEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

# Formsets
DetalleVentaFormSet = inlineformset_factory(Venta, DetalleVenta, form=DetalleVentaForm, extra=0, can_delete=True)

class VentaListView(ListView):
    model = Venta
    template_name = "Ventas/lista_ventas.html"
    context_object_name = 'ventas'
    
    def get_queryset(self):
        return self.model.objects.select_related('id_vendedor', 'id_cliente', 'id_pedido').prefetch_related('detalles__producto').all()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Venta'
        context['venta_editar_url'] = 'apl_euphoria:venta_editar'
        context['venta_eliminar_url'] = 'apl_euphoria:venta_eliminar'
        
        # Serializar detalles de cada venta en JSON, agregando tipo de venta
        context['ventas'] = [
            {
                'venta': venta,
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
            } for venta in context['ventas']
        ]
        return context

class VentaCreateView(CreateView):
    model = Venta
    form_class = VentaForm
    template_name = "Ventas/crear.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    
   
    def dispatch(self, request, *args, **kwargs):
        # Debug para verificar pedidos en BD
        print("=== DEBUG PEDIDOS EN DISPATCH ===")
        todos_pedidos = Pedido.objects.all()
        print(f"Total pedidos en BD: {todos_pedidos.count()}")
        for pedido in todos_pedidos:
            print(f"Pedido {pedido.id_pedido}: Estado='{pedido.estado}'")
        print("=== FIN DEBUG DISPATCH ===")
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Venta'
        
        if self.request.POST:
            context['detalle_formset'] = DetalleVentaFormSet(self.request.POST)
        else:
            context['detalle_formset'] = DetalleVentaFormSet()
        
        # Productos para JavaScript
        try:
            productos = Producto.objects.all().values('id_producto', 'nombre', 'precio')
            productos_list = []
            for p in productos:
                producto_dict = {
                    'id_producto': p['id_producto'],
                    'nombre': p['nombre'],
                    'precio': float(p['precio']) if p['precio'] else 0
                }
                productos_list.append(producto_dict)
            context['productos'] = json.dumps(productos_list, cls=DecimalEncoder)
            print(f"DEBUG: Productos cargados: {len(productos_list)}")
        except Exception as e:
            print(f"ERROR cargando productos: {e}")
            context['productos'] = json.dumps([])
        
        # PEDIDOS - CORREGIDO: Eliminar referencia al campo 'activo'
        try:
            print("=== CARGANDO PEDIDOS PARA CONTEXT ===")
            
            # Obtener pedidos ya procesados (que tienen venta asociada)
            pedidos_ya_procesados = list(Venta.objects.filter(
                id_pedido__isnull=False
            ).values_list('id_pedido', flat=True))
            
            print(f"Pedidos ya procesados: {pedidos_ya_procesados}")
            
            # Query CORREGIDO: Sin campo 'activo'
            pedidos_queryset = Pedido.objects.select_related('id_cliente').prefetch_related(
                'detalles__producto'
            ).filter(
                estado__in=['P', 'C']  # Solo estados Pendiente y Completado
            ).exclude(
                id_pedido__in=pedidos_ya_procesados
            ).order_by('-fecha')
            
            print(f"Pedidos disponibles después del filtro: {pedidos_queryset.count()}")
            
            pedidos_list = []
            
            for pedido in pedidos_queryset:
                try:
                    # Calcular total del pedido
                    total_pedido = sum(
                        float(detalle.cantidad * detalle.precio_unitario) 
                        for detalle in pedido.detalles.all()
                    )
                    
                    pedido_dict = {
                        'id_pedido': pedido.id_pedido,
                        'cliente_id': pedido.id_cliente.id_cliente if pedido.id_cliente else None,
                        'cliente_nombre': pedido.id_cliente.nombre if pedido.id_cliente else 'Sin cliente',
                        'fecha': pedido.fecha.strftime('%d/%m/%Y') if pedido.fecha else '',
                        'estado': pedido.get_estado_display(),
                        'total': total_pedido,
                        'detalles': []
                    }
                    
                    # Obtener detalles del pedido
                    for detalle in pedido.detalles.all():
                        detalle_dict = {
                            'producto_id': detalle.producto.id_producto,
                            'producto_nombre': detalle.producto.nombre,
                            'cantidad': float(detalle.cantidad),
                            'precio_unitario': float(detalle.precio_unitario)
                        }
                        pedido_dict['detalles'].append(detalle_dict)
                    
                    pedidos_list.append(pedido_dict)
                    print(f"✓ Pedido {pedido.id_pedido} agregado: {pedido_dict['cliente_nombre']} - Total: ${total_pedido}")
                    
                except Exception as e:
                    print(f"✗ ERROR procesando pedido {pedido.id_pedido}: {e}")
                    continue
            
            context['pedidos'] = json.dumps(pedidos_list, cls=DecimalEncoder)
            print(f"PEDIDOS FINALES ENVIADOS AL TEMPLATE: {len(pedidos_list)}")
            
            if pedidos_list:
                print("Primer pedido del JSON:", pedidos_list[0])
            else:
                print("⚠️ LISTA DE PEDIDOS VACÍA")
                
        except Exception as e:
            print(f"ERROR CRÍTICO cargando pedidos: {e}")
            context['pedidos'] = json.dumps([])
        
        print("=== FIN CARGA PEDIDOS ===")
        return context

    def form_valid(self, form):
        tipo_venta = self.request.POST.get('tipo_venta_hidden', 'presencial')
        print(f"DEBUG: Procesando venta tipo: {tipo_venta}")
        
        if tipo_venta == 'presencial':
            return self._procesar_venta_presencial(form)
        elif tipo_venta == 'pedido':
            return self._procesar_venta_pedido(form)
        else:
            messages.error(self.request, 'Tipo de venta no válido.')
            return self.form_invalid(form)

    def _procesar_venta_presencial(self, form):
        detalles_data_json = self.request.POST.get('detalles_data')
        print(f"DEBUG: Datos de detalles recibidos: {detalles_data_json}")
        
        if not detalles_data_json:
            messages.error(self.request, 'No se encontraron productos para la venta presencial.')
            return self.form_invalid(form)
        
        try:
            detalles_data = json.loads(detalles_data_json)
        except json.JSONDecodeError:
            messages.error(self.request, 'Error al procesar los datos de productos.')
            return self.form_invalid(form)
        
        if not detalles_data:
            messages.error(self.request, 'Debe agregar al menos un producto a la venta presencial.')
            return self.form_invalid(form)
        
        try:
            with transaction.atomic():
                venta = form.save(commit=False)
                
                # Si no hay cliente, crear uno aleatorio
                if not venta.id_cliente:
                    cliente_aleatorio = Cliente.objects.create(
                        nombre=f"Cliente_{''.join(random.choices(string.ascii_uppercase + string.digits, k=6))}",
                        correo="",
                        numero_telefono=""
                    )
                    venta.id_cliente = cliente_aleatorio
                
                venta.id_pedido = None
                venta.total = Decimal('0.00')
                venta.save()
                
                total_calculado = Decimal('0.00')
                for detalle_data in detalles_data:
                    producto = Producto.objects.get(id_producto=detalle_data['producto'])
                    detalle = DetalleVenta(
                        venta=venta, 
                        producto=producto, 
                        cantidad=detalle_data['cantidad'], 
                        precio_unitario=detalle_data['precio_unitario']
                    )
                    detalle.save()
                    total_calculado += detalle.subtotal
                
                venta.total = total_calculado
                venta.save()
                self.object = venta
            
            messages.success(self.request, f'Venta creada con éxito')
            return redirect(self.success_url)
            
        except Exception as e:
            print(f"ERROR en venta presencial: {e}")
            messages.error(self.request, 'Error al crear la venta presencial.')
            return self.form_invalid(form)

    def _procesar_venta_pedido(self, form):
        try:
            with transaction.atomic():
                venta = form.save(commit=False)
                
                if not venta.id_pedido or not venta.id_cliente:
                    messages.error(self.request, 'Debe seleccionar un pedido y un cliente.')
                    return self.form_invalid(form)
                
                # Verificar que el pedido esté en estado procesable
                if venta.id_pedido.estado not in ['P', 'C']:
                    messages.error(self.request, f'El pedido está en estado "{venta.id_pedido.get_estado_display()}" y no se puede procesar.')
                    return self.form_invalid(form)
                
                # Verificar que el pedido no haya sido procesado ya
                if Venta.objects.filter(id_pedido=venta.id_pedido).exclude(id_venta=venta.id_venta if venta.id_venta else None).exists():
                    messages.error(self.request, 'Este pedido ya ha sido procesado en otra venta.')
                    return self.form_invalid(form)
                
                venta.total = Decimal('0.00')
                venta.save()
                
                total_calculado = Decimal('0.00')
                for detalle in venta.id_pedido.detalles.all():
                    detalle_venta = DetalleVenta(
                        venta=venta, 
                        producto=detalle.producto, 
                        cantidad=detalle.cantidad, 
                        precio_unitario=detalle.precio_unitario
                    )
                    detalle_venta.save()
                    total_calculado += detalle_venta.subtotal
                
                venta.total = total_calculado
                venta.save()
                
                # Cambiar estado del pedido a Completado
                venta.id_pedido.estado = 'C'
                venta.id_pedido.save()
                self.object = venta
            
            messages.success(self.request, f'Venta por pedido #{venta.id_pedido.id_pedido} creada con éxito.')
            return redirect(self.success_url)
            
        except Exception as e:
            print(f"ERROR en venta por pedido: {e}")
            messages.error(self.request, 'Error al crear la venta por pedido.')
            return self.form_invalid(form)

    def form_invalid(self, form):
        print("DEBUG: Ejecutando form_invalid")
        print(f"DEBUG: Errores del formulario: {form.errors}")
        
        context = self.get_context_data(form=form)
        
        # Preservar datos de detalles para ventas presenciales
        detalles_data_json = self.request.POST.get('detalles_data', '')
        if detalles_data_json:
            context['detalles_preservados'] = detalles_data_json
            print(f"DEBUG: Preservando detalles de venta presencial: {len(detalles_data_json)} caracteres")
        
        # Preservar datos para ventas por pedido
        tipo_venta = self.request.POST.get('tipo_venta_hidden', 'presencial')
        pedido_id = self.request.POST.get('id_pedido', '')
        cliente_id = self.request.POST.get('id_cliente', '')
        
        print(f"DEBUG: Preservando datos - Tipo: {tipo_venta}, Pedido: {pedido_id}, Cliente: {cliente_id}")
        
        # Forzar valores en el formulario
        if pedido_id:
            form.fields['id_pedido'].initial = pedido_id
            form.initial['id_pedido'] = pedido_id
            
        if cliente_id:
            form.fields['id_cliente'].initial = cliente_id  
            form.initial['id_cliente'] = cliente_id
        
        # AGREGAR: Preservar tipo de venta en el context
        context['tipo_venta_preservado'] = tipo_venta
        context['pedido_id_preservado'] = pedido_id
        context['cliente_id_preservado'] = cliente_id
            
        context['form'] = form
        return self.render_to_response(context)

    def post(self, request, *args, **kwargs):
        self.object = None
        form = self.get_form()
        
        print("DEBUG: POST recibido")
        print(f"DEBUG: tipo_venta_hidden = {request.POST.get('tipo_venta_hidden')}")
        print(f"DEBUG: id_pedido = {request.POST.get('id_pedido')}")
        print(f"DEBUG: id_cliente = {request.POST.get('id_cliente')}")
        
        if form.is_valid():
            return self.form_valid(form)
        else:
            print(f"DEBUG: Formulario inválido. Errores: {form.errors}")
            return self.form_invalid(form)
        
         #Autocompletado de vendedor  
class VendedorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Vendedor.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs

class VentaUpdateView(UpdateView):
    model = Venta
    form_class = VentaForm
    template_name = "Ventas/editar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Venta'
        
        # Determinar tipo de venta actual
        context['es_venta_pedido'] = bool(self.object.id_pedido)
        
        if self.request.POST:
            es_venta_pedido_post = self.request.POST.get('es_venta_pedido') == 'true'
            context['detalle_formset'] = DetalleVentaFormSet(
                self.request.POST, 
                instance=self.object,
            )
        else:
            context['detalle_formset'] = DetalleVentaFormSet(instance=self.object)
        
        # Productos para JavaScript
        productos = Producto.objects.all().values('id_producto', 'nombre', 'precio')
        context['productos'] = json.dumps([{k: float(v) if k == 'precio' else v for k, v in p.items()} for p in productos], cls=DecimalEncoder)
        
        # Pedidos disponibles - CORREGIDO: Sin campo 'activo'
        pedidos = Pedido.objects.select_related('id_cliente').prefetch_related('detalles__producto').filter(
            estado__in=['P', 'C']
        ).exclude(
            id_pedido__in=Venta.objects.filter(id_pedido__isnull=False).exclude(id_venta=self.object.id_venta).values_list('id_pedido', flat=True)
        )
        
        if self.object.id_pedido:
            pedidos = pedidos | Pedido.objects.filter(id_pedido=self.object.id_pedido.id_pedido)
        
        pedidos_list = []
        for p in pedidos:
            total_pedido = sum(float(d.cantidad * d.precio_unitario) for d in p.detalles.all())
            pedidos_list.append({
                'id_pedido': p.id_pedido,
                'cliente_id': p.id_cliente.id_cliente if p.id_cliente else None,
                'cliente_nombre': p.id_cliente.nombre if p.id_cliente else 'Sin cliente',
                'fecha': p.fecha.strftime('%d/%m/%Y'),
                'estado': p.get_estado_display(),
                'total': total_pedido,
                'detalles': [{'producto_id': d.producto.id_producto, 'producto_nombre': d.producto.nombre, 'cantidad': float(d.cantidad), 'precio_unitario': float(d.precio_unitario)} for d in p.detalles.all()]
            })
        
        context['pedidos'] = json.dumps(pedidos_list, cls=DecimalEncoder)
        
        # Detalles existentes para ventas presenciales
        if self.object.pk and not self.object.id_pedido:
            context['detalles_existentes'] = json.dumps([{
                'id': d.pk, 'producto': d.producto.id_producto, 'nombre': d.producto.nombre,
                'cantidad': float(d.cantidad), 'precio_unitario': float(d.precio_unitario)
            } for d in self.object.detalles.all()], cls=DecimalEncoder)
        
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        
        es_venta_pedido_post = request.POST.get('es_venta_pedido') == 'true'
        
        print(f"DEBUG: POST - es_venta_pedido={es_venta_pedido_post}")
        print(f"DEBUG: POST - id_pedido={request.POST.get('id_pedido')}")
        print(f"DEBUG: POST - id_cliente={request.POST.get('id_cliente')}")
        
        form = VentaForm(
            request.POST, 
            instance=self.object, 
            es_venta_pedido=es_venta_pedido_post
        )
        
        if form.is_valid():
            return self.form_valid(form)
        else:
            print(f"DEBUG: Form errors: {form.errors}")
            return self.form_invalid(form)

    def form_valid(self, form):
        es_venta_pedido = self.request.POST.get('es_venta_pedido') == 'true'
        print(f"DEBUG: form_valid - es_venta_pedido={es_venta_pedido}")
        
        if es_venta_pedido:
            return self._actualizar_venta_pedido(form)
        else:
            return self._actualizar_venta_presencial(form)

    def form_invalid(self, form):
        print("DEBUG: form_invalid ejecutado")
        print(f"DEBUG: Form errors: {form.errors}")
        
        context = self.get_context_data(form=form)
        
        detalles_data_json = self.request.POST.get('detalles_data', '')
        if detalles_data_json:
            context['detalles_preservados'] = detalles_data_json
            print(f"DEBUG: Preservando detalles: {len(detalles_data_json)} caracteres")
        
        return self.render_to_response(context)

    def _actualizar_venta_presencial(self, form):
        detalles_data_json = self.request.POST.get('detalles_data')
        if not detalles_data_json:
            messages.error(self.request, 'No se encontraron productos para la venta presencial.')
            return self.form_invalid(form)
        
        try:
            detalles_data = json.loads(detalles_data_json)
        except json.JSONDecodeError:
            messages.error(self.request, 'Error al procesar los datos de productos.')
            return self.form_invalid(form)
        
        with transaction.atomic():
            venta = form.save(commit=False)
            venta.id_pedido = None
            venta.total = Decimal('0.00')
            venta.save()
            
            venta.detalles.all().delete()
            
            total_calculado = Decimal('0.00')
            for detalle_data in detalles_data:
                producto = get_object_or_404(Producto, id_producto=detalle_data['producto'])
                detalle = DetalleVenta(
                    venta=venta,
                    producto=producto,
                    cantidad=detalle_data['cantidad'],
                    precio_unitario=detalle_data['precio_unitario']
                )
                detalle.save()
                total_calculado += detalle.subtotal
            
            venta.total = total_calculado
            venta.save()
            self.object = venta
        
        messages.success(self.request, f'Venta actualizada con éxito.')
        return redirect(self.success_url)

    def _actualizar_venta_pedido(self, form):
        with transaction.atomic():
            venta = form.save(commit=False)
            if not venta.id_pedido or not venta.id_cliente:
                messages.error(self.request, 'Debe mantener el pedido y cliente seleccionados.')
                return self.form_invalid(form)
            
            if Venta.objects.filter(id_pedido=venta.id_pedido).exclude(id_venta=venta.id_venta).exists():
                messages.error(self.request, 'Este pedido ya ha sido procesado en otra venta.')
                return self.form_invalid(form)
            
            venta.total = Decimal('0.00')
            venta.save()
            
            venta.detalles.all().delete()
            
            total_calculado = Decimal('0.00')
            for detalle in venta.id_pedido.detalles.all():
                detalle_venta = DetalleVenta(
                    venta=venta,
                    producto=detalle.producto,
                    cantidad=detalle.cantidad,
                    precio_unitario=detalle.precio_unitario
                )
                detalle_venta.save()
                total_calculado += detalle_venta.subtotal
            
            venta.total = total_calculado
            venta.save()
            
            venta.id_pedido.estado = 'C'
            venta.id_pedido.save()
            self.object = venta
        
        messages.success(self.request, f'Venta por pedido #{venta.id_pedido.id_pedido} actualizada con éxito.')
        return redirect(self.success_url)

class VentaDeleteView(DeleteView):
    model = Venta
    template_name = "Ventas/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        
        # Si la venta tiene pedido asociado, revertir su estado
        if self.object.id_pedido:
            self.object.id_pedido.estado = 'P'  # Revertir a Pendiente
            self.object.id_pedido.save()
        
        self.object.delete()
        messages.success(request, 'Venta eliminada con éxito.')
        return redirect(self.success_url)