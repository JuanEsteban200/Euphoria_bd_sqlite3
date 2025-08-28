from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect,render, get_object_or_404
from apl_euphoria.models import Producto, CategoriaProducto, MarcaCosmetico
from dal import autocomplete
from apl_euphoria.forms import ProductoForm
from django.contrib import messages
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy

class ProductoListView(ListView):
    model = Producto
    template_name = "Productos/lista_productos.html"
    context_object_name = 'productos'   
    
    def get_queryset(self):
        return self.model.objects.all()
    
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Lista de Productos'
       
       return context
class ProductoCreateView(CreateView):
    model = Producto
    template_name = "Productos/crear.html"
    fields = '__all__'
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Crear Producto'
       
       return context
   
    def crear_producto(request):
      if request.method == 'POST':
        form = ProductoForm(request.POST, request.FILES) # <-- AÑADE request.FILES AQUÍ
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
    fields = '__all__'
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    
    @method_decorator(csrf_exempt)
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

    
class ProductoDeleteView(DeleteView):
    model = Producto
    template_name = "Productos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Eliminar Producto'
       
       return context