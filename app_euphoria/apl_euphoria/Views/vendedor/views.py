# Importación de módulos necesarios de Django
from django.shortcuts import render, redirect
from apl_euphoria.models import Vendedor
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.db.models import Q
from apl_euphoria.mixins import PermissionRedirectMixin
from .forms import VendedorForm
import logging

logger = logging.getLogger(__name__)


# Vista basada en clase para listar vendedores
class VendedorListView(PermissionRedirectMixin, ListView):
    model = Vendedor
    template_name = 'Vendedor/listar.html'
    context_object_name = 'vendedores'
    permission_required = 'apl_euphoria.view_vendedor'
    raise_exception = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de vendedores'
        context['Vendedor'] = 'Vendedor'
        return context

    def get_queryset(self):
        search = self.request.GET.get('b', '')
        qs = Vendedor.objects.all()
        if search:
            qs = qs.filter(nombre_completo__icontains=search)
        return qs


# Vista para crear nuevos vendedores
class VendedorCreateView(PermissionRedirectMixin, CreateView):
    model = Vendedor
    template_name = 'Vendedor/agregar.html'
    form_class = VendedorForm
    permission_required = 'apl_euphoria.view_vendedor'
    raise_exception = True
    success_url = reverse_lazy('apl_euphoria:vendedor_lista')

    def form_valid(self, form):
        messages.success(self.request, '¡Vendedor creado con éxito!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo"] = 'Crear nuevo vendedor'
        context["mensaje"] = 'Ingrese los datos del formulario'
        return context


# Vista para editar vendedores existentes
class VendedorUpdateView(PermissionRedirectMixin, UpdateView):
    model = Vendedor
    template_name = 'Vendedor/editar.html'
    form_class = VendedorForm
    permission_required = 'apl_euphoria.view_vendedor'
    raise_exception = True
    success_url = reverse_lazy('apl_euphoria:vendedor_lista')

    def form_valid(self, form):
        messages.success(self.request, '¡Vendedor editado exitosamente!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Vendedor'
        context['mensaje'] = 'Actualiza la información del Vendedor'
        return context


# Vista para eliminar vendedores
class VendedorDeleteView(PermissionRedirectMixin, DeleteView):
    model = Vendedor
    template_name = 'Vendedor/eliminar.html'
    permission_required = 'apl_euphoria.view_vendedor'
    raise_exception = True

    def get_success_url(self):
        messages.success(self.request, "Vendedor eliminado exitosamente.")
        return reverse_lazy('apl_euphoria:vendedor_lista')