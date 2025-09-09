from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from apl_euphoria.models import Producto
from django.urls import reverse_lazy

class ProductoListView(ListView):
    model = Producto
    template_name = 'Productos/producto_list.html'
    context_object_name = 'productos'

class ProductoCreateView(CreateView):
    model = Producto
    fields = ['nombre', 'precio', 'stock', 'categoria', 'marca', 'imagen']
    template_name = 'Productos/producto_form.html'
    success_url = reverse_lazy('apl_euphoria:producto_lista')

class ProductoUpdateView(UpdateView):
    model = Producto
    fields = ['nombre', 'precio', 'stock', 'categoria', 'marca', 'imagen']
    template_name = 'Productos/producto_form.html'
    success_url = reverse_lazy('apl_euphoria:producto_lista')

class ProductoDeleteView(DeleteView):
    model = Producto
    template_name = 'Productos/producto_confirm_delete.html'
    success_url = reverse_lazy('apl_euphoria:producto_lista')
