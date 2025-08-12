from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from apl_euphoria.models import Venta
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from apl_euphoria.forms import VentaForm
from django.contrib import messages

class VentaListView(ListView):
    model = Venta
    template_name = "Ventas/lista_ventas.html"
    context_object_name = 'ventas'
    
    def get_queryset(self):
        return self.model.objects.all()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Venta'
        return context

class VentaCreateView(CreateView):
    model = Venta
    form_class = VentaForm
    template_name = "Ventas/crear.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Venta'
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Venta creada con éxito.')
        return response

class VentaUpdateView(UpdateView):
    model = Venta
    form_class = VentaForm
    template_name = "Ventas/editar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Venta'
        return context

    def get_initial(self):
        initial = super().get_initial()
        initial['fecha'] = self.object.fecha if self.object.fecha else None  # Prefill fecha
        return initial

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Venta editada con éxito.')
        return response

class VentaDeleteView(DeleteView):
    model = Venta
    template_name = "Ventas/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:venta_lista')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Venta'
        return context