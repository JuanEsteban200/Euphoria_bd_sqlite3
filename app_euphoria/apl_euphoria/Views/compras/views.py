from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.contrib import messages
from django.views.generic import ListView
from apl_euphoria.models import Compra, Producto, Proveedor, Administrador
from dal import autocomplete
from apl_euphoria.forms import CompraForm
from django.http import JsonResponse, HttpResponseRedirect
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy, reverse
from datetime import datetime, timedelta
from django.utils import timezone
from apl_euphoria.mixins import PermissionRedirectMixin


class CompraListView(PermissionRedirectMixin, ListView):
    model = Compra
    template_name = "Compras/listar_compras.html"
    context_object_name = 'compra_list'
    permission_required = 'apl_euphoria.view_compra'
    raise_exception = True

    def get_queryset(self):
        queryset = self.model.objects.all()
        proveedor = self.request.GET.get('proveedor', '').strip()
        producto = self.request.GET.get('producto', '').strip()
        administrador = self.request.GET.get('administrador', '').strip()
        fecha_inicio = self.request.GET.get('fecha_inicio', '').strip()
        fecha_fin = self.request.GET.get('fecha_fin', '').strip()
        estado = self.request.GET.get('estado', '').strip()
        metodo_pago = self.request.GET.get('metodo_pago', '').strip()

        if proveedor:
            try:
                proveedor_id = int(proveedor)
                queryset = queryset.filter(proveedor_id=proveedor_id)
            except (ValueError, TypeError):
                pass

        if producto:
            try:
                producto_id = int(producto)
                queryset = queryset.filter(producto_id=producto_id)
            except (ValueError, TypeError):
                pass

        if administrador:
            try:
                administrador_id = int(administrador)
                queryset = queryset.filter(administrador_id=administrador_id)
            except (ValueError, TypeError):
                pass

        if estado:
            queryset = queryset.filter(estado=estado)

        if metodo_pago:
            queryset = queryset.filter(metodo_pago=metodo_pago)

        # Filtro por rango de fechas
        if fecha_inicio:
            try:
                fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
                queryset = queryset.filter(fecha_compra__gte=fecha_inicio_obj)
            except ValueError:
                pass

        if fecha_fin:
            try:
                fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
                queryset = queryset.filter(fecha_compra__lte=fecha_fin_obj)
            except ValueError:
                pass

        return queryset.order_by('-fecha_compra')

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'COMPRAS'
        context['proveedores'] = Proveedor.objects.all().order_by('nombre_Empresa')

        # ✅ FILTRAR SOLO PRODUCTOS QUE TIENEN COMPRAS
        productos_con_compras = Compra.objects.values_list('producto_id', flat=True).distinct()
        context['productos'] = Producto.objects.filter(id_producto__in=productos_con_compras).order_by('nombre')

        context['administradores'] = Administrador.objects.all().order_by('nombre')
        context['estados'] = Compra.ESTADO_CHOICES
        context['metodos_pago'] = Compra.METODO_PAGO_CHOICES
        context['filtros_actuales'] = {
            'proveedor': self.request.GET.get('proveedor', ''),
            'producto': self.request.GET.get('producto', ''),
            'administrador': self.request.GET.get('administrador', ''),
            'fecha_inicio': self.request.GET.get('fecha_inicio', ''),
            'fecha_fin': self.request.GET.get('fecha_fin', ''),
            'estado': self.request.GET.get('estado', ''),
            'metodo_pago': self.request.GET.get('metodo_pago', ''),
        }
        return context


class CompraCreateView(PermissionRedirectMixin, CreateView):
    model = Compra
    template_name = "Compras/crear.html"
    form_class = CompraForm
    permission_required = 'apl_euphoria.add_compra'
    raise_exception = True

    def form_valid(self, form):
        """Guardar y redirigir con parámetro action"""
        form.save()
        url = reverse('apl_euphoria:compra_lista') + '?action=created'
        return HttpResponseRedirect(url)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear compra'
        context['fecha_hoy'] = timezone.localdate().isoformat()
        return context


class ProductoAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Producto.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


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


class CompraUpdateView(PermissionRedirectMixin, UpdateView):
    model = Compra
    template_name = "Compras/editar.html"
    form_class = CompraForm
    permission_required = 'apl_euphoria.change_compra'
    raise_exception = True

    def form_valid(self, form):
        """Guardar y redirigir con parámetro action"""
        form.save()
        url = reverse('apl_euphoria:compra_lista') + '?action=updated'
        return HttpResponseRedirect(url)

    def get_form_kwargs(self):
        """Asegurar que la instancia se pase correctamente al form"""
        kwargs = super().get_form_kwargs()
        return kwargs

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar compra'
        return context


class CompraDeleteView(PermissionRedirectMixin, DeleteView):
    model = Compra
    template_name = "Compras/eliminar.html"
    permission_required = 'apl_euphoria.delete_compra'
    raise_exception = True

    def form_valid(self, form):
        """
        Antes de eliminar, verificar si la compra estaba recibida
        y restar del stock
        """
        compra = self.get_object()

        # Si la compra estaba recibida, restar del stock
        if compra.estado == 'recibida':
            compra.producto.cantidades -= compra.cantidad
            compra.producto.save()

        # Eliminar la compra
        compra.delete()

        url = reverse('apl_euphoria:compra_lista') + '?action=deleted'
        return HttpResponseRedirect(url)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar compra'
        return context