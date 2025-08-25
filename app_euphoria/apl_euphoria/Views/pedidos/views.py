from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
from apl_euphoria.models import Pedido, DetallePedido, Producto, Cliente
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from apl_euphoria.forms import PedidoForm, DetallePedidoForm
from django.contrib import messages
from django.forms import inlineformset_factory
from django.core.serializers.json import DjangoJSONEncoder
from decimal import Decimal
import json
from django.db import transaction

class DecimalEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

# Formsets
DetallePedidoFormSet = inlineformset_factory(Pedido, DetallePedido, form=DetallePedidoForm, extra=0, can_delete=True)

class PedidoListView(ListView):
    model = Pedido
    template_name = "Pedidos/listar_pedidos.html"
    context_object_name = 'pedidos'   
    
    def get_queryset(self):
        return self.model.objects.select_related('id_cliente').prefetch_related('detalles__producto').all()
    
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Pedidos'
        
        # Serializar detalles de cada pedido en JSON con total calculado
        pedidos_con_detalles = []
        for pedido in context['pedidos']:
            # Calcular total del pedido
            total_pedido = sum(
                float(detalle.cantidad * detalle.precio_unitario) 
                for detalle in pedido.detalles.all()
            )
            
            pedidos_con_detalles.append({
                'pedido': pedido,
                'total': total_pedido,
                'detalles_json': json.dumps([
                    {
                        'id': detalle.id_detalle,
                        'producto': {
                            'nombre': detalle.producto.nombre
                        },
                        'cantidad': float(detalle.cantidad),
                        'precio_unitario': float(detalle.precio_unitario),
                        'subtotal': float(detalle.subtotal),
                        'fecha_entrega': detalle.fecha_entrega.strftime('%d/%m/%Y') if detalle.fecha_entrega else 'Sin fecha'
                    } for detalle in pedido.detalles.all()
                ], cls=DecimalEncoder)
            })
        
        context['pedidos'] = pedidos_con_detalles
        return context

class PedidoCreateView(CreateView):
    model = Pedido
    form_class = PedidoForm
    template_name = "Pedidos/crear.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Pedido'
        
        if self.request.POST:
            context['detalle_formset'] = DetallePedidoFormSet(self.request.POST)
        else:
            context['detalle_formset'] = DetallePedidoFormSet()
        
        # Productos para JavaScript
        try:
            productos = Producto.objects.all().values('id_producto', 'nombre', 'precio', 'stock')
            productos_list = []
            for p in productos:
                producto_dict = {
                    'id_producto': p['id_producto'],
                    'nombre': p['nombre'],
                    'precio': float(p['precio']) if p['precio'] else 0,
                    'stock': p['stock'] if p['stock'] else 0
                }
                productos_list.append(producto_dict)
            context['productos'] = json.dumps(productos_list, cls=DecimalEncoder)
            print(f"DEBUG: Productos cargados: {len(productos_list)}")
        except Exception as e:
            print(f"ERROR cargando productos: {e}")
            context['productos'] = json.dumps([])
        
        return context

    def form_valid(self, form):
        detalles_data_json = self.request.POST.get('detalles_data')
        print(f"DEBUG: Datos de detalles recibidos: {detalles_data_json}")
        
        if not detalles_data_json:
            messages.error(self.request, 'Debe agregar al menos un producto al pedido.')
            return self.form_invalid(form)
        
        try:
            detalles_data = json.loads(detalles_data_json)
        except json.JSONDecodeError:
            messages.error(self.request, 'Error al procesar los datos de productos.')
            return self.form_invalid(form)
        
        if not detalles_data:
            messages.error(self.request, 'Debe agregar al menos un producto al pedido.')
            return self.form_invalid(form)
        
        try:
            with transaction.atomic():
                pedido = form.save(commit=False)
                pedido.save()
                
                for detalle_data in detalles_data:
                    producto = Producto.objects.get(id_producto=detalle_data['producto'])
                    
                    # Validar stock
                    if detalle_data['cantidad'] > producto.stock:
                        messages.error(self.request, f'No hay suficiente stock para {producto.nombre}. Stock disponible: {producto.stock}')
                        return self.form_invalid(form)
                    
                    detalle = DetallePedido(
                        id_pedido=pedido,
                        producto=producto,
                        cantidad=detalle_data['cantidad'],
                        precio_unitario=detalle_data['precio_unitario'],
                        fecha_entrega=detalle_data.get('fecha_entrega', None)
                    )
                    detalle.save()
                
                self.object = pedido
            
            messages.success(self.request, f'Pedido #{pedido.id_pedido} creado con éxito.')
            return redirect(self.success_url)
            
        except Exception as e:
            print(f"ERROR en crear pedido: {e}")
            messages.error(self.request, 'Error al crear el pedido.')
            return self.form_invalid(form)

    def form_invalid(self, form):
        print("DEBUG: Ejecutando form_invalid en pedido")
        print(f"DEBUG: Errores del formulario: {form.errors}")
        
        context = self.get_context_data(form=form)
        
        # Preservar datos de detalles
        detalles_data_json = self.request.POST.get('detalles_data', '')
        if detalles_data_json:
            context['detalles_preservados'] = detalles_data_json
            print(f"DEBUG: Preservando detalles del pedido: {len(detalles_data_json)} caracteres")
        
        context['form'] = form
        return self.render_to_response(context)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        self.object = None
        form = self.get_form()
        
        print("DEBUG: POST recibido en pedido")
        print(f"DEBUG: detalles_data = {request.POST.get('detalles_data')}")
        
        if form.is_valid():
            return self.form_valid(form)
        else:
            print(f"DEBUG: Formulario inválido. Errores: {form.errors}")
            return self.form_invalid(form)

class PedidoUpdateView(UpdateView):
    model = Pedido
    form_class = PedidoForm
    template_name = "Pedidos/editar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Pedido'
        
        if self.request.POST:
            context['detalle_formset'] = DetallePedidoFormSet(self.request.POST, instance=self.object)
        else:
            context['detalle_formset'] = DetallePedidoFormSet(instance=self.object)
        
        # Productos para JavaScript
        productos = Producto.objects.all().values('id_producto', 'nombre', 'precio', 'stock')
        context['productos'] = json.dumps([{k: float(v) if k in ['precio'] else v for k, v in p.items()} for p in productos], cls=DecimalEncoder)
        
        # Detalles existentes
        if self.object.pk:
            context['detalles_existentes'] = json.dumps([{
                'id': d.id_detalle,
                'producto': d.producto.id_producto,
                'nombre': d.producto.nombre,
                'cantidad': float(d.cantidad),
                'precio_unitario': float(d.precio_unitario),
                'fecha_entrega': d.fecha_entrega.strftime('%Y-%m-%d') if d.fecha_entrega else ''
            } for d in self.object.detalles.all()], cls=DecimalEncoder)
        
        return context

    def form_valid(self, form):
        detalles_data_json = self.request.POST.get('detalles_data')
        if not detalles_data_json:
            messages.error(self.request, 'Debe agregar al menos un producto al pedido.')
            return self.form_invalid(form)
        
        try:
            detalles_data = json.loads(detalles_data_json)
        except json.JSONDecodeError:
            messages.error(self.request, 'Error al procesar los datos de productos.')
            return self.form_invalid(form)
        
        with transaction.atomic():
            pedido = form.save()
            
            # Eliminar detalles existentes
            pedido.detalles.all().delete()
            
            for detalle_data in detalles_data:
                producto = get_object_or_404(Producto, id_producto=detalle_data['producto'])
                
                # Validar stock
                if detalle_data['cantidad'] > producto.stock:
                    messages.error(self.request, f'No hay suficiente stock para {producto.nombre}. Stock disponible: {producto.stock}')
                    return self.form_invalid(form)
                
                detalle = DetallePedido(
                    id_pedido=pedido,
                    producto=producto,
                    cantidad=detalle_data['cantidad'],
                    precio_unitario=detalle_data['precio_unitario'],
                    fecha_entrega=detalle_data.get('fecha_entrega', None)
                )
                detalle.save()
            
            self.object = pedido
        
        messages.success(self.request, f'Pedido #{pedido.id_pedido} actualizado con éxito.')
        return redirect(self.success_url)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

class PedidoDeleteView(DeleteView):
    model = Pedido
    template_name = "Pedidos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:pedido_lista')
    
    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.delete()
        messages.success(request, 'Pedido eliminado con éxito.')
        return redirect(self.success_url)
    
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Pedido'
        return context