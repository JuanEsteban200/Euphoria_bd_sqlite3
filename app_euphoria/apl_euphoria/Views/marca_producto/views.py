from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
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

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Marca'
        marca = self.get_object()
        context['tiene_productos'] = marca.tiene_productos()
        return context

    def post(self, request, *args, **kwargs):
        marca = self.get_object()
        if marca.tiene_productos():
            messages.error(
                self.request,
                'No se puede eliminar esta marca porque tiene productos asociados. Use activar/desactivar en su lugar.'
            )
            return redirect(self.success_url)
        return super().post(request, *args, **kwargs)

    # Formato del mensaje de SweetAlert2
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, '¡Marca eliminada con éxito!')
        return super().delete(request, *args, **kwargs)

    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)


# Cambiar estado de marca (activar/desactivar)
@csrf_exempt
def toggle_marca_estado(request, pk):
    """Vista para cambiar el estado de una marca (activar/desactivar)"""
    if request.method == 'POST':
        marca = get_object_or_404(MarcaCosmetico, pk=pk)

        if marca.estado == 'A':
            marca.desactivar()
            messages.success(request, f'La marca "{marca.nombre}" ha sido desactivada.')
        else:
            marca.activar()
            messages.success(request, f'La marca "{marca.nombre}" ha sido activada.')

        return redirect('apl_euphoria:marca_lista')

    return redirect('apl_euphoria:marca_lista')

