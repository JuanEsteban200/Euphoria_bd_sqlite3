from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.contrib import messages
from django.views.generic import ListView
from apl_euphoria.models import Compra, Producto, Proveedor, Administrador
from dal import autocomplete
from apl_euphoria.forms import CompraForm
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from datetime import datetime, timedelta
from django.utils import timezone

# --- Inicio: comprobación rápida de esquema para carrito_pedidocarrito.activo ---
from django.db import connection, OperationalError as DBOperationalError

def ensure_carrito_activo_column(auto_fix=True):
    """
    Comprueba si la tabla carrito_pedidocarrito tiene la columna 'activo'.
    En SQLite (entorno de desarrollo) puede intentar añadirla con ALTER TABLE.
    Recomendado: arreglar mediante migraciones (makemigrations + migrate).
    """
    try:
        with connection.cursor() as cursor:
            try:
                cursor.execute("PRAGMA table_info('carrito_pedidocarrito');")
            except Exception as e:
                print(f"[carrito-check] No se pudo ejecutar PRAGMA table_info: {e}")
                return False
            rows = cursor.fetchall()
            cols = [row[1] for row in rows]  # pragma: cid,name,type,...
            if 'activo' in cols:
                # columna presente -> OK
                return True
            # columna ausente
            print("[carrito-check] AVISO: columna 'activo' no encontrada en carrito_pedidocarrito.")
            print("[carrito-check] Sugerencia: ejecutar 'python manage.py makemigrations carrito' y 'python manage.py migrate'.")
            if not auto_fix:
                return False
            # Intentar añadir columna (solo para SQLite/dev). Si falla, el usuario debe migrar.
            try:
                cursor.execute("ALTER TABLE carrito_pedidocarrito ADD COLUMN activo BOOLEAN NOT NULL DEFAULT 1;")
                print("[carrito-check] Columna 'activo' añadida automáticamente (ALTER TABLE).")
                return True
            except Exception as e:
                print(f"[carrito-check] No se pudo añadir la columna automáticamente: {e}")
                print("[carrito-check] Corregir creando la migración apropiada y aplicándola.")
                return False
    except DBOperationalError as e:
        print(f"[carrito-check] Error operativo al comprobar la BD: {e}")
        return False

# Ejecutar la comprobación en import. Si no quiere la auto-corrección, cambie auto_fix a False.
ensure_carrito_activo_column(auto_fix=True)
# --- Fin: comprobación rápida de esquema para carrito_pedidocarrito.activo ---


class CompraListView(ListView):
    model = Compra
    template_name = "Compras/listar_compras.html"
    context_object_name = 'compra_list'

    def get_queryset(self):
        queryset = self.model.objects.all()

        # Obtener parámetros de filtros
        proveedor = self.request.GET.get('proveedor', '').strip()
        producto = self.request.GET.get('producto', '').strip()
        administrador = self.request.GET.get('administrador', '').strip()
        periodo = self.request.GET.get('periodo', '').strip()

        # Debug: imprimir los valores de los filtros
        print(
            f"Filtros recibidos - Proveedor: {proveedor}, Producto: {producto}, Administrador: {administrador}, Periodo: {periodo}")

        # Filtro por proveedor
        if proveedor:
            try:
                proveedor_id = int(proveedor)
                queryset = queryset.filter(proveedor_id=proveedor_id)
                print(f"Filtrando por proveedor ID: {proveedor_id}")
            except (ValueError, TypeError):
                print("ID de proveedor inválido")
                pass

        # Filtro por producto
        if producto:
            try:
                producto_id = int(producto)
                queryset = queryset.filter(producto_id=producto_id)
                print(f"Filtrando por producto ID: {producto_id}")
            except (ValueError, TypeError):
                print("ID de producto inválido")
                pass

        # Filtro por administrador
        if administrador:
            try:
                administrador_id = int(administrador)
                queryset = queryset.filter(administrador_id=administrador_id)
                print(f"Filtrando por administrador ID: {administrador_id}")
            except (ValueError, TypeError):
                print("ID de administrador inválido")
                pass

        # Filtro por periodo (fecha)
        if periodo:
            hoy = timezone.now().date()
            if periodo == 'hoy':
                queryset = queryset.filter(fecha_compra=hoy)
                print("Filtrando por periodo: Hoy")
            elif periodo == 'semana':
                fecha_inicio = hoy - timedelta(days=7)
                queryset = queryset.filter(fecha_compra__gte=fecha_inicio, fecha_compra__lte=hoy)
                print("Filtrando por periodo: Última semana")
            elif periodo == 'mes':
                fecha_inicio = hoy - timedelta(days=30)
                queryset = queryset.filter(fecha_compra__gte=fecha_inicio, fecha_compra__lte=hoy)
                print("Filtrando por periodo: Último mes")
            elif periodo == 'trimestre':
                fecha_inicio = hoy - timedelta(days=90)
                queryset = queryset.filter(fecha_compra__gte=fecha_inicio, fecha_compra__lte=hoy)
                print("Filtrando por periodo: Último trimestre")

        print(f"Total de compras después de aplicar filtros: {queryset.count()}")
        return queryset.order_by('-fecha_compra')

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'COMPRAS'

        # Agregar listas para los filtros
        context['proveedores'] = Proveedor.objects.all().order_by('nombre_Empresa')
        context['productos'] = Producto.objects.all().order_by('nombre')
        context['administradores'] = Administrador.objects.all().order_by('nombre')

        # Debug: imprimir datos disponibles
        proveedores_disponibles = list(context['proveedores'].values('id_proveedor', 'nombre_Empresa'))
        productos_disponibles = list(context['productos'].values('id_producto', 'nombre'))
        administradores_disponibles = list(context['administradores'].values('id_administrador', 'nombre'))
        print(f"Proveedores disponibles: {proveedores_disponibles}")
        print(f"Productos disponibles: {productos_disponibles}")
        print(f"Administradores disponibles: {administradores_disponibles}")

        # Pasar valores actuales de filtros al contexto
        context['filtros_actuales'] = {
            'proveedor': self.request.GET.get('proveedor', ''),
            'producto': self.request.GET.get('producto', ''),
            'administrador': self.request.GET.get('administrador', ''),
            'periodo': self.request.GET.get('periodo', ''),
        }

        # Debug: imprimir filtros actuales
        print(f"Filtros actuales en contexto: {context['filtros_actuales']}")

        return context


class CompraCreateView(CreateView):
    model = Compra
    template_name = "Compras/crear.html"
    form_class = CompraForm
    success_url = reverse_lazy('apl_euphoria:compra_lista')

    # Mensaje de SweetAlert2
    def form_valid(self, form):
        messages.success(self.request, '¡Compra creada con éxito!')
        return super().form_valid(form)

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

    template_name = "Compras/editar.html"
    form_class = CompraForm
    success_url = reverse_lazy('apl_euphoria:compra_lista')
    
    #formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡Compra editada con éxito!')
        return super().form_valid(form)

    template_name = "compra/editar.html"
    fields = '__all__'
    success_url = reverse_lazy('apl_euphoria:compra_Lista')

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