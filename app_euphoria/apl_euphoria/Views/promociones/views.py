from django.contrib.auth.mixins import LoginRequiredMixin
from apl_euphoria.models import Promocion, Producto
from .forms import PromocionForm
from dal import autocomplete
from django.utils import timezone
from django.contrib import messages
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
import logging

logger = logging.getLogger(__name__)


# Vista para listar promociones CON FILTROS
class PromocionListView(LoginRequiredMixin, ListView):
    model = Promocion
    template_name = "Promociones/lista_promociones.html"
    context_object_name = 'promociones'

    def get_queryset(self):
        queryset = Promocion.objects.all()
        ahora = timezone.now()
        estado = self.request.GET.get('estado', '').strip()
        producto = self.request.GET.get('producto', '').strip()
        descuento = self.request.GET.get('descuento', '').strip()
        periodo = self.request.GET.get('periodo', '').strip()

        if estado:
            if estado == 'activa':
                queryset = queryset.filter(fecha_inicio__lte=ahora, fecha_fin__gte=ahora)
            elif estado == 'inactiva':
                queryset = queryset.filter(fecha_inicio__gt=ahora)
            elif estado == 'expirada':
                queryset = queryset.filter(fecha_fin__lt=ahora)

        if producto:
            try:
                queryset = queryset.filter(producto_id=int(producto))
            except (ValueError, TypeError):
                pass

        if descuento:
            if descuento == 'bajo':
                queryset = queryset.filter(descuento__lte=20)
            elif descuento == 'medio':
                queryset = queryset.filter(descuento__gt=20, descuento__lte=40)
            elif descuento == 'alto':
                queryset = queryset.filter(descuento__gt=40)

        if periodo:
            if periodo == 'proximas':
                fecha_limite = ahora + timezone.timedelta(days=7)
                queryset = queryset.filter(fecha_inicio__gte=ahora, fecha_inicio__lte=fecha_limite)
            elif periodo == 'vigentes':
                queryset = queryset.filter(fecha_inicio__lte=ahora, fecha_fin__gte=ahora)
            elif periodo == 'finalizadas':
                queryset = queryset.filter(fecha_fin__lt=ahora)

        return queryset.order_by('-fecha_inicio')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Promociones'
        context['productos'] = Producto.objects.all().order_by('nombre')
        context['filtros_actuales'] = {
            'estado': self.request.GET.get('estado', ''),
            'producto': self.request.GET.get('producto', ''),
            'descuento': self.request.GET.get('descuento', ''),
            'periodo': self.request.GET.get('periodo', ''),
        }
        return context


# Crear promoción
class PromocionCreateView(LoginRequiredMixin, CreateView):
    model = Promocion
    template_name = "Promociones/crear.html"
    form_class = PromocionForm
    success_url = reverse_lazy('apl_euphoria:promocion_lista')

    def form_valid(self, form):
        messages.success(self.request, '¡Promoción creada con éxito!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Promoción'
        return context


# Autocomplete para productos
class ProductoAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Producto.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


# Editar promoción
class PromocionUpdateView(LoginRequiredMixin, UpdateView):
    model = Promocion
    template_name = "Promociones/editar.html"
    form_class = PromocionForm
    success_url = reverse_lazy('apl_euphoria:promocion_lista')

    def form_valid(self, form):
        messages.success(self.request, '¡Promoción editada con éxito!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Promoción'
        return context


# Eliminar promoción
class PromocionDeleteView(LoginRequiredMixin, DeleteView):
    model = Promocion
    template_name = "Promociones/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:promocion_lista')

    def form_valid(self, form):
        messages.success(self.request, '¡Promoción eliminada con éxito!')
        return super().form_valid(form)


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Promoción'
        return context


def estado_promocion(request):
    promociones = Promocion.objects.all()
    ahora = timezone.now()
    data = []
    for promo in promociones:
        estado = "sin-fecha"
        if promo.fecha_inicio and promo.fecha_fin:
            if promo.fecha_inicio <= ahora <= promo.fecha_fin:
                estado = "activa"
            elif ahora > promo.fecha_fin:
                estado = "expirada"
        data.append({
            "id": promo.id_promocion,
            "estado": estado,
            "fecha_fin": promo.fecha_fin.strftime("%d/%m/%Y %I:%M %p") if promo.fecha_fin else "",
        })
    return JsonResponse({"promociones": data})