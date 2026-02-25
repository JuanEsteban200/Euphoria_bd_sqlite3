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
from django.db.models import Q


# Vista para listar promociones CON FILTROS
class PromocionListView(ListView):
    model = Promocion
    template_name = "Promociones/lista_promociones.html"
    context_object_name = 'promociones'

    def get_queryset(self):
        queryset = Promocion.objects.all()
        ahora = timezone.now()

        # Obtener parámetros de filtros
        estado = self.request.GET.get('estado', '').strip()
        producto = self.request.GET.get('producto', '').strip()
        descuento = self.request.GET.get('descuento', '').strip()
        periodo = self.request.GET.get('periodo', '').strip()

        # Debug: imprimir los valores de los filtros
        print(f"Filtros recibidos - Estado: {estado}, Producto: {producto}, Descuento: {descuento}, Periodo: {periodo}")

        # Filtro por estado de promoción
        if estado:
            if estado == 'activa':
                # Promociones que están vigentes en este momento
                queryset = queryset.filter(
                    fecha_inicio__lte=ahora,
                    fecha_fin__gte=ahora
                )
                print(f"Filtrando por estado: Activas")
            elif estado == 'inactiva':
                # Promociones que aún no han iniciado
                queryset = queryset.filter(fecha_inicio__gt=ahora)
                print(f"Filtrando por estado: Inactivas")
            elif estado == 'expirada':
                # Promociones que ya finalizaron
                queryset = queryset.filter(fecha_fin__lt=ahora)
                print(f"Filtrando por estado: Expiradas")

        # Filtro por producto
        if producto:
            try:
                producto_id = int(producto)
                queryset = queryset.filter(producto_id=producto_id)
                print(f"Filtrando por producto ID: {producto_id}")
            except (ValueError, TypeError):
                print("ID de producto inválido")
                pass

        # Filtro por rango de descuento
        if descuento:
            if descuento == 'bajo':
                queryset = queryset.filter(descuento__lte=20)
                print("Filtrando por descuento bajo (0-20%)")
            elif descuento == 'medio':
                queryset = queryset.filter(descuento__gt=20, descuento__lte=40)
                print("Filtrando por descuento medio (21-40%)")
            elif descuento == 'alto':
                queryset = queryset.filter(descuento__gt=40)
                print("Filtrando por descuento alto (>40%)")

        # Filtro por periodo
        if periodo:
            if periodo == 'proximas':
                # Promociones que iniciarán en los próximos 7 días
                fecha_limite = ahora + timezone.timedelta(days=7)
                queryset = queryset.filter(
                    fecha_inicio__gte=ahora,
                    fecha_inicio__lte=fecha_limite
                )
                print("Filtrando por periodo: Próximas a iniciar")
            elif periodo == 'vigentes':
                # Promociones vigentes hoy
                queryset = queryset.filter(
                    fecha_inicio__lte=ahora,
                    fecha_fin__gte=ahora
                )
                print("Filtrando por periodo: Vigentes hoy")
            elif periodo == 'finalizadas':
                # Promociones que ya terminaron
                queryset = queryset.filter(fecha_fin__lt=ahora)
                print("Filtrando por periodo: Finalizadas")

        print(f"Total de promociones después de aplicar filtros: {queryset.count()}")
        return queryset.order_by('-fecha_inicio')

    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Promociones'

        # Agregar lista de productos para el filtro
        context['productos'] = Producto.objects.all().order_by('nombre')

        # Debug: imprimir productos disponibles
        productos_disponibles = list(context['productos'].values('id_producto', 'nombre'))
        print(f"Productos disponibles: {productos_disponibles}")

        # Pasar valores actuales de filtros al contexto
        context['filtros_actuales'] = {
            'estado': self.request.GET.get('estado', ''),
            'producto': self.request.GET.get('producto', ''),
            'descuento': self.request.GET.get('descuento', ''),
            'periodo': self.request.GET.get('periodo', ''),
        }

        # Debug: imprimir filtros actuales
        print(f"Filtros actuales en contexto: {context['filtros_actuales']}")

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