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

# Vista para listar productos
class ProductoListView(ListView): 
    model = Producto
    template_name = "Productos/lista_productos.html"
    context_object_name = 'productos'   
    
    def get_queryset(self):
        return self.model.objects.all()
    
    
    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Lista de Productos'
       
       return context
   
def pagina_ventas(request):
    productos = Producto.objects.all()
    return render(request, "Pagina_Ventas/Pagina-Ventas.html", {"productos": productos})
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
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Producto eliminado con éxito!')
        return super().form_valid(form)
    
    

    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Eliminar Producto'
       
       return context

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

