from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from apl_euphoria.models import DetallePedido
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from .forms import DetallePedidoForm, DetallePedidoFormSet
from django.contrib import messages

class Detalle_PedidoListView(LoginRequiredMixin, ListView):
    model = DetallePedido
    template_name = "detalles_pedidos/listar_detalle.html"
    context_object_name = 'detalles_pedido'
    
    def get_queryset(self):
        return self.model.objects.all()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de detalles de pedidos'
        return context

class Detalle_PedidoCreateView(LoginRequiredMixin, CreateView):
    model = DetallePedido
    form_class = DetallePedidoForm
    template_name = "detalles_pedidos/crear.html"
    success_url = reverse_lazy('apl_euphoria:detalle_pedido_lista')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Detalle del Pedido'
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Detalle pedido creado con éxito')
        return response

    def form_invalid(self, form):
        return self.render_to_response(self.get_context_data(form=form))

class Detalle_PedidoUpdateView(LoginRequiredMixin, UpdateView):
    model = DetallePedido
    form_class = DetallePedidoForm
    template_name = "detalles_pedidos/editar.html"
    success_url = reverse_lazy('apl_euphoria:detalle_pedido_lista')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Detalle del Pedido'
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Detalle pedido actualizado con éxito')
        return response

    def form_invalid(self, form):
        return self.render_to_response(self.get_context_data(form=form))

class Detalle_PedidoDeleteView(LoginRequiredMixin, DeleteView):
    model = DetallePedido
    template_name = "detalles_pedidos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:detalle_pedido_lista')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Detalle del Pedido'
        return context