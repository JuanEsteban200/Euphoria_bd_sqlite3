from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect,render
from dal import autocomplete
from django.views.generic import ListView
from apl_euphoria.models import CategoriaProducto
from apl_euphoria.forms import CategoriaProductoForm
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from apl_euphoria.mixins import PermissionRedirectMixin

# lista de categoria de productos
class CategoriaProductoListView(PermissionRedirectMixin, ListView):
    model = CategoriaProducto
    template_name = "Categoria_productos/lista_categoria.html"
    context_object_name = 'categoria_productos'
    permission_required = 'apl_euphoria.view_categoriaproducto'
    raise_exception = True
    
    def get_queryset(self):
        return self.model.objects.all()
    
    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Lista de Categorias'
       
       return context
#crear categoria
class CategoriaProductoCreateView(PermissionRedirectMixin, CreateView):
    model = CategoriaProducto
    template_name = "Categoria_productos/crear.html"
    form_class = CategoriaProductoForm
    success_url = reverse_lazy('apl_euphoria:categoria_lista')
    permission_required = 'apl_euphoria.add_categoriaproducto'
    raise_exception = True
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Categotegoria creada con éxito!')
        return super().form_valid(form)

    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Crear Categoria'
       
       return context
# actualizar categoria  
class CategoriaProductoUpdateView(PermissionRedirectMixin, UpdateView):
    model = CategoriaProducto
    template_name = "Categoria_productos/editar.html"
    form_class = CategoriaProductoForm
    success_url = reverse_lazy('apl_euphoria:categoria_lista')
    permission_required = 'apl_euphoria.change_categoriaproducto'
    raise_exception = True
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Categoria editada con éxito!')
        return super().form_valid(form)
    
   # @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Editar Categoria'
       
       return context
#eliminar categoria
class CategoriaProductoDeleteView(PermissionRedirectMixin, DeleteView):
    model = CategoriaProducto
    template_name = "Categoria_productos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:categoria_lista')
    permission_required = 'apl_euphoria.delete_categoriaproducto'
    raise_exception = True
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Categoria eliminada con éxito!')
        return super().form_valid(form)
    
    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
   
    def get_context_data(self, **kwargs):
       context = super().get_context_data(**kwargs)
       context['titulo'] = 'Eliminar Categoria'
       
       return context
   

    
