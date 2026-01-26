from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect,render
from django.views.generic import ListView
from django.contrib import messages
from apl_euphoria.models import MarcaCosmetico
from apl_euphoria.forms import MarcaCosmeticoForm
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from apl_euphoria.mixins import PermissionRedirectMixin
# Lista de marcas
class MarcaCosmeticoListView(PermissionRedirectMixin, ListView):
    model = MarcaCosmetico
    template_name = "Marca_productos/lista_marca.html"
    context_object_name = 'marca_cosmetico'
    permission_required = 'apl_euphoria.view_administrador'
    raise_exception = True

    def get_queryset(self):
        return self.model.objects.all()

    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Marcas'
        return context
# Crear marca
class MarcaCosmeticoCreateView(PermissionRedirectMixin, CreateView):
    model = MarcaCosmetico
    template_name = "Marca_productos/crear.html"
    form_class = MarcaCosmeticoForm
    success_url = reverse_lazy('apl_euphoria:marca_lista')
    permission_required = 'apl_euphoria.view_administrador'
    raise_exception = True

    # Formato del mensaje de SweetAlert2
    def form_valid(self, form):
        messages.success(self.request, '¡Marca creada con éxito!')
        return super().form_valid(form)

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Registrar Marca'
        return context
    
# Actualizar marca
class MarcaCosmeticoUpdateView(PermissionRedirectMixin, UpdateView):
    model = MarcaCosmetico
    template_name = "Marca_productos/editar.html"
    form_class = MarcaCosmeticoForm
    success_url = reverse_lazy('apl_euphoria:marca_lista')
    permission_required = 'apl_euphoria.view_administrador'
    raise_exception = True

    # Formato del mensaje de SweetAlert2
    def form_valid(self, form):
        messages.success(self.request, '¡Marca editada con éxito!')
        return super().form_valid(form)

   # @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Marca'
        return context
    
# Eliminar marca
class MarcaCosmeticoDeleteView(PermissionRedirectMixin, DeleteView):
    model = MarcaCosmetico
    template_name = "Marca_productos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:marca_lista')
    permission_required = 'apl_euphoria.view_administrador'
    raise_exception = True

    # Formato del mensaje de SweetAlert2
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, '¡Marca eliminada con éxito!')
        return super().delete(request, *args, **kwargs)

    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Marca'
        return context
    
