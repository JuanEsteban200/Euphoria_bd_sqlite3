from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect,render
from django.contrib import messages
from django.views.generic import ListView
from apl_euphoria.models import Compra,Producto,Proveedor,Administrador
from dal import autocomplete
from apl_euphoria.forms import CompraForm
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy


class CompraListView(ListView):
    model = Compra
    template_name = "Compras/listar_compras.html"
    context_object_name = 'compra_list'

    def get_queryset(self):
        return self.model.objects.all()

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'COMPRAS'
        return context

class CompraCreateView(CreateView):
    model = Compra
    template_name = "Compras/crear.html"
<<<<<<< HEAD
    form_class = CompraForm
    success_url = reverse_lazy('apl_euphoria:compra_lista')
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Compra creada con éxito!')
        return super().form_valid(form)
=======
    fields = '__all__'
    success_url = reverse_lazy('apl_euphoria:compra_Lista')
>>>>>>> origin/jhon

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear compra'
        return context
    
    # Vista para autocompletar producto
class ProductoAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Producto.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs
    # Vista para autocompletar proveedor
class ProveedorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Proveedor.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs

class AdministradorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Administrador.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs
class CompraUpdateView(UpdateView):
    model = Compra
<<<<<<< HEAD
    template_name = "Compras/editar.html"
    form_class = CompraForm
    success_url = reverse_lazy('apl_euphoria:compra_lista')
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Compra editada con éxito!')
        return super().form_valid(form)
=======
    template_name = "compra/editar.html"
    fields = '__all__'
    success_url = reverse_lazy('apl_euphoria:compra_Lista')
>>>>>>> origin/jhon

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar compra'
        return context
class CompraDeleteView(DeleteView):
    model = Compra
    template_name = "compra/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:compra_lista')
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Compra eliminada con éxito!')
        return super().form_valid(form)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar compra'
        return context