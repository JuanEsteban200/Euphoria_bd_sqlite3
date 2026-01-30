from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect, render, get_object_or_404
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
        messages.success(self.request, '¡Categoria creada con éxito!')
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
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Categoria'
        categoria = self.get_object()
        context['tiene_productos'] = categoria.tiene_productos()
        return context

    def post(self, request, *args, **kwargs):
        categoria = self.get_object()
        if categoria.tiene_productos():
            messages.error(
                self.request,
                'No se puede eliminar esta categoría porque tiene productos asociados. Use activar/desactivar en su lugar.'
            )
            return redirect(self.success_url)
        return super().post(request, *args, **kwargs)

    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Categoria eliminada con éxito!')
        return super().form_valid(form)
    
    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)


# Cambiar estado de categoria (activar/desactivar)
@csrf_exempt
def toggle_categoria_estado(request, pk):
    """Vista para cambiar el estado de una categoría (activar/desactivar)"""
    if request.method == 'POST':
        categoria = get_object_or_404(CategoriaProducto, pk=pk)

        if categoria.estado == 'A':
            categoria.desactivar()
            messages.success(request, f'La categoría "{categoria.nombre}" ha sido desactivada.')
        else:
            categoria.activar()
            messages.success(request, f'La categoría "{categoria.nombre}" ha sido activada.')

        return redirect('apl_euphoria:categoria_lista')

    return redirect('apl_euphoria:categoria_lista')


    
