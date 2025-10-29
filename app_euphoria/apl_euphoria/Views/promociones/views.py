from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from apl_euphoria.models import Promocion, Producto
from apl_euphoria.forms import PromocionForm
from dal import autocomplete
from django.utils import timezone
from django.contrib import messages
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy

# Vista para listar promociones
class PromocionListView(ListView):
    model = Promocion
    template_name = "Promociones/lista_promociones.html"
    context_object_name = 'promociones'   

    def get_queryset(self):
        #  Mostrar TODAS las promociones (activas y expiradas)
        return Promocion.objects.all()
    
    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Promociones'
        return context


#  Crear promoción
class PromocionCreateView(CreateView):
    model = Promocion
    template_name = "Promociones/crear.html"
    form_class = PromocionForm
    success_url = reverse_lazy('apl_euphoria:promocion_lista')

    def form_valid(self, form):
        messages.success(self.request, '¡Promoción creada con éxito!')
        return super().form_valid(form)

   # @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Promoción'
        return context


#  Autocomplete para productos
class ProductoAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Producto.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


#  Editar promoción
class PromocionUpdateView(UpdateView):
    model = Promocion
    template_name = "Promociones/editar.html"
    form_class = PromocionForm
    success_url = reverse_lazy('apl_euphoria:promocion_lista')

    def form_valid(self, form):
        messages.success(self.request, '¡Promoción editada con éxito!')
        return super().form_valid(form)

    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Promoción'
        return context


#  Eliminar promoción
class PromocionDeleteView(DeleteView):
    model = Promocion
    template_name = "Promociones/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:promocion_lista')

    def form_valid(self, form):
        messages.success(self.request, '¡Promoción eliminada con éxito!')
        return super().form_valid(form)

    #@method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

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



