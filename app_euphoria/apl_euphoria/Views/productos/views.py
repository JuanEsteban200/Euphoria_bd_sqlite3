from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.decorators.cache import never_cache
from django.shortcuts import redirect,render, get_object_or_404
from apl_euphoria.models import Producto, CategoriaProducto, MarcaCosmetico
from dal import autocomplete
from apl_euphoria.forms import ProductoForm
from django.contrib import messages
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.db.models import Exists, OuterRef
from django.db.models.deletion import ProtectedError

# Vista para listar productos
class ProductoListView(ListView): 
    model = Producto
    template_name = "Productos/lista_productos.html"
    context_object_name = 'productos'   
    
    def get_queryset(self):
        # Anotar cada producto con un indicador de si tiene relaciones
        from apl_euphoria.models import DetalleVenta, DetallePedido, Factura, Compra, Promocion

        queryset = self.model.objects.annotate(
            tiene_detalles_venta=Exists(DetalleVenta.objects.filter(producto=OuterRef('pk'))),
            tiene_detalles_pedido=Exists(DetallePedido.objects.filter(producto=OuterRef('pk'))),
            tiene_facturas=Exists(Factura.objects.filter(producto=OuterRef('pk'))),
            tiene_compras=Exists(Compra.objects.filter(producto=OuterRef('pk'))),
            tiene_promociones=Exists(Promocion.objects.filter(producto=OuterRef('pk')))
        )
        return queryset

    
    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Lista de Productos'
       
       return context
   
def pagina_ventas(request):
    from django.db.models import Sum, FloatField
    from django.db.models.functions import Coalesce
    
    # Productos destacados: máximo 8 más recientes activos (4 arriba, 4 abajo)
    productos_destacados = Producto.objects.filter(estado='A').order_by('-id_producto')[:8]
    
    # Productos más vendidos: agregación por cantidad vendida
    productos_mas_vendidos = (
        Producto.objects.filter(estado='A')
        .annotate(
            total_vendido=Coalesce(
                Sum('detalles__cantidad'),
                0,
                output_field=FloatField()
            )
        )
        .filter(total_vendido__gt=0)
        .order_by('-total_vendido')[:8]
    )

    context = {
        'productos': productos_destacados,  # Para compatibilidad con template actual
        'productos_destacados': productos_destacados,
        'productos_mas_vendidos': productos_mas_vendidos,
    }

    return render(request, "Pagina_Ventas/Pagina-Ventas.html", context)
# crear producto
class ProductoCreateView(CreateView):
    model = Producto
    form_class = ProductoForm
    template_name = "Productos/crear.html"
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    permission_required = "apl_euphoria.add_producto"
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Producto creado con éxito!')
        return super().form_valid(form)

    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Crear Producto'
       
       return context
   
    def crear_producto(request):
      if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES) 
        if form.is_valid():
            form.save()
            messages.success(request, 'Producto creado exitosamente.')
            return redirect('apl_euphoria:producto_lista')
      else:
        form = ProductoForm()
    
      return render(request, 'apl_euphoria/crear.html', {'form': form})
   
class CategoriaAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = CategoriaProducto.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


# Vista para autocompletar marca
class MarcaAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = MarcaCosmetico.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs
#   
class ProductoUpdateView(UpdateView):
    model = Producto
    template_name = "Productos/editar.html"
    form_class = ProductoForm
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    permission_required = "apl_euphoria.change_producto"
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Producto editado con éxito!')
        return super().form_valid(form)
    
    
    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Editar Producto'
       
       return context
    def editar_producto(request, id_producto):
       producto = get_object_or_404(Producto, id_producto=id_producto)
       if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES, instance=producto) # <-- AÑADE request.FILES AQUÍ
        if form.is_valid():
            form.save()
            messages.success(request, 'Producto actualizado exitosamente.')
            return redirect('apl_euphoria:producto_lista')
       else:
        form = ProductoForm(instance=producto)
    
        return render(request, 'apl_euphoria/editar.html', {'form': form})


class ProductoDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Producto
    template_name = "Productos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    permission_required = "apl_euphoria.delete_producto"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Producto'
        # Verificar si tiene relaciones
        producto = self.get_object()
        context['tiene_relaciones'] = producto.tiene_relaciones()

        # Detallar qué relaciones tiene
        relaciones = []
        if producto.detalles.exists():
            relaciones.append(f"Ventas ({producto.detalles.count()})")
        if producto.detalles_pedido.exists():
            relaciones.append(f"Pedidos ({producto.detalles_pedido.count()})")
        if producto.factura_set.exists():
            relaciones.append(f"Facturas ({producto.factura_set.count()})")
        if producto.compra_set.exists():
            relaciones.append(f"Compras ({producto.compra_set.count()})")
        if producto.promocion_set.exists():
            relaciones.append(f"Promociones ({producto.promocion_set.count()})")

        context['relaciones'] = relaciones
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        # Si el producto tiene relaciones, no permitir eliminación
        if self.object.tiene_relaciones():
            messages.error(
                request,
                f'⚠️ No se puede eliminar el producto "{self.object.nombre}" porque está relacionado con otros registros. '
                'El producto ha sido desactivado en su lugar.'
            )
            # Desactivar en lugar de eliminar
            self.object.estado = 'I'
            self.object.save()
            return redirect(self.success_url)

        # Si no tiene relaciones, proceder con eliminación normal
        try:
            response = super().delete(request, *args, **kwargs)
            messages.success(request, f'✓ Producto "{self.object.nombre}" eliminado correctamente.')
            return response
        except ProtectedError as e:
            messages.error(
                request,
                f'⚠️ No se puede eliminar el producto "{self.object.nombre}" porque está protegido por el sistema. '
                'El producto ha sido desactivado en su lugar.'
            )
            self.object.estado = 'I'
            self.object.save()
            return redirect(self.success_url)

    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

def producto_detalle_json(request, id_producto):
        producto = Producto.objects.get(id_producto=id_producto)
        data = {
            'nombre': producto.nombre,
            'precio': producto.precio,
            'descripcion': producto.descripcion_breve,
            'imagen_url': producto.imagen.url if producto.imagen else '',
            'cantidades': producto.cantidades,
            'categoria': producto.categoria.nombre if producto.categoria else 'Sin categoría',
            'marca': producto.marca.nombre if producto.marca else 'Sin marca',
            'beneficios': ['Hidratación intensa', 'Protección contra rayos UV', 'Textura ligera']
            # puedes personalizarlo
        }
        return JsonResponse(data)


@login_required
def producto_cambiar_estado(request, pk):
    """Vista para alternar el estado del producto entre Activo/Inactivo"""
    producto = get_object_or_404(Producto, pk=pk)

    if producto.estado == 'A':
        producto.estado = 'I'
        messages.success(request, f'✓ Producto "{producto.nombre}" desactivado correctamente.')
    else:
        producto.estado = 'A'
        messages.success(request, f'✓ Producto "{producto.nombre}" activado correctamente.')

    producto.save()
    return redirect('apl_euphoria:producto_lista')


def ubicacion(request):
    """Vista para mostrar la página de ubicación"""
    return render(request, 'Pagina_Ventas/ubicacion.html')
