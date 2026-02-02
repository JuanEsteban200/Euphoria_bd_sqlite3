# Importación de módulos necesarios de Django
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect
from apl_euphoria.models import Proveedor, CategoriaProducto
from apl_euphoria.forms import ProveedorForm
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.forms import ModelForm
from django.db.models import Q
from apl_euphoria.mixins import PermissionRedirectMixin


# Vista basada en clase para listar Proveedores con filtros
class ProveedorListView(PermissionRedirectMixin, ListView):
    model = Proveedor
    template_name = 'Proveedores/listar_proveedor.html'
    context_object_name = 'proveedores'
    permission_required = 'apl_euphoria.view_proveedor'
    raise_exception = True

    def get_queryset(self):
        """Devuelve queryset filtrado según parámetros GET"""
        qs = self.model.objects.all()
        req = self.request.GET

        # Obtener parámetros de filtrado
        ciudad = (req.get('ciudad') or '').strip()
        categoria = (req.get('categoria') or '').strip()
        buscar = (req.get('buscar') or '').strip()

        # Aplicar filtro de ciudad
        if ciudad:
            qs = qs.filter(ciudad=ciudad)

        # Aplicar filtro de categoría
        if categoria:
            qs = qs.filter(productos_servicios_id=categoria)

        # Aplicar búsqueda general (empresa, NIT o representante)
        if buscar:
            busq = (
                    Q(nombre_Empresa__icontains=buscar) |
                    Q(Nit__icontains=buscar) |
                    Q(representante__icontains=buscar) |
                    Q(telefono__icontains=buscar)
                    
            )
            qs = qs.filter(busq)

        return qs.order_by('-id_proveedor')

    def get_context_data(self, **kwargs):
        """Método para agregar contexto adicional al template"""
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Proveedores'
        context['Proveedor'] = 'Proveedor'

        # Obtener lista de ciudades únicas para el filtro
        context['ciudades'] = Proveedor.objects.values_list('ciudad', flat=True).distinct().order_by('ciudad')

        # Obtener lista de categorías para el filtro
        context['categorias'] = CategoriaProducto.objects.all().order_by('nombre')

        return context

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        """dispatch método para interceptar las peticiones"""
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)


# Vista para crear nuevos proveedores
class ProveedorCreateView(PermissionRedirectMixin, CreateView):
    model = Proveedor
    template_name = 'Proveedores/crear.html'
    form_class = ProveedorForm
    success_url = reverse_lazy('apl_euphoria:proveedor_lista')
    permission_required = 'apl_euphoria.add_proveedor'
    raise_exception = True

    def form_valid(self, form):
        """Mensaje de éxito que se mostrará con SweetAlert2"""
        messages.success(self.request, '¡Proveedor creado con éxito!')
        return super().form_valid(form)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        """Método decorado para interceptar peticiones"""
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        """Maneja peticiones GET (mostrar formulario vacío)"""
        print("Entrando al GET")
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """Maneja peticiones POST (procesar formulario)"""
        print("Entrando al POST")
        return super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        """Agrega contexto adicional al template"""
        context = super().get_context_data(**kwargs)
        context["titulo"] = 'Crear nuevo proveedor'
        context["mensaje"] = 'Ingrese los datos del proveedor'
        return context


# Vista para editar proveedores existentes
class ProveedorUpdateView(PermissionRedirectMixin, UpdateView):
    model = Proveedor
    template_name = 'Proveedores/editar.html'
    form_class = ProveedorForm
    success_url = reverse_lazy('apl_euphoria:proveedor_lista')
    permission_required = 'apl_euphoria.change_proveedor'
    raise_exception = True

    def form_valid(self, form):
        """Mensaje de éxito que se mostrará con SweetAlert2"""
        messages.success(self.request, '¡Proveedor editado exitosamente!')
        return super().form_valid(form)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        """Método decorado para interceptar peticiones"""
        print("Entrando al método dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        """Maneja peticiones GET (mostrar formulario con datos)"""
        print("Método GET ejecutado - mostrar formulario con datos")
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        """Maneja peticiones POST (procesar formulario)"""
        print("Método POST ejecutado - procesar formulario")
        return super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        """Agrega contexto adicional al template"""
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Proveedor'
        context['mensaje'] = 'Actualiza la información del Proveedor'
        return context


# Vista para eliminar proveedores
class ProveedorDeleteView(PermissionRedirectMixin, DeleteView):
    model = Proveedor
    template_name = 'Proveedores/eliminar.html'
    success_url = reverse_lazy('apl_euphoria:proveedor_lista')
    permission_required = 'apl_euphoria.delete_proveedor'
    raise_exception = True
    
    def form_valid(self, form):
        """Mensaje de éxito que se mostrará con SweetAlert2"""
        messages.success(self.request, '¡Proveedor eliminado exitosamente!')
        return super().form_valid(form)

    def dispatch(self, request, *args, **kwargs):
        """Método decorado para interceptar peticiones"""
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        """Agrega contexto adicional al template"""
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Proveedor'
        return context