from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.decorators.cache import never_cache
from django.shortcuts import redirect, render, get_object_or_404
from apl_euphoria.models import (
    Producto, CategoriaProducto, MarcaCosmetico, Factura,
    AjusteInventario, DetalleVenta, DetallePedido, Compra, Promocion
)
from dal import autocomplete
from apl_euphoria.forms import ProductoForm, AjusteInventarioForm
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.db.models import Exists, OuterRef, Q, Sum, FloatField
from django.db.models.functions import Coalesce
from django.db.models.deletion import ProtectedError
from datetime import datetime
from django.core.exceptions import ValidationError


# Vista para listar productos CON FILTROS - CORREGIDA
class ProductoListView(ListView):
    model = Producto
    template_name = "Productos/lista_productos.html"
    context_object_name = 'productos'

    def get_queryset(self):
        # Anotar cada producto con un indicador de si tiene relaciones
        # CORRECCIÓN: Removemos la anotación de facturas que causa el error
        queryset = self.model.objects.annotate(
            tiene_detalles_venta=Exists(DetalleVenta.objects.filter(producto=OuterRef('pk'))),
            tiene_detalles_pedido=Exists(DetallePedido.objects.filter(producto=OuterRef('pk'))),
            # Comentamos esta línea que causa el error - la verificaremos después en Python
            # tiene_facturas=Exists(Factura.objects.filter(venta__detalles__producto=OuterRef('pk'))),
            tiene_compras=Exists(Compra.objects.filter(producto=OuterRef('pk'))),
            tiene_promociones=Exists(Promocion.objects.filter(producto=OuterRef('pk')))
        )

        # APLICAR FILTROS
        estado = self.request.GET.get('estado', '').strip()
        categoria = self.request.GET.get('categoria', '').strip()
        marca = self.request.GET.get('marca', '').strip()
        stock_bajo = self.request.GET.get('stock_bajo', '').strip()

        # Debug
        print(f"Filtros recibidos - Estado: {estado}, Categoría: {categoria}, Marca: {marca}, Stock: {stock_bajo}")

        # Filtro por estado
        if estado:
            queryset = queryset.filter(estado=estado)
            print(f"Filtrando por estado: {estado}")

        # Filtro por categoría
        if categoria:
            try:
                categoria_id = int(categoria)
                queryset = queryset.filter(categoria_id=categoria_id)
                print(f"Filtrando por categoría ID: {categoria_id}")
                print(f"Productos encontrados: {queryset.count()}")
            except (ValueError, TypeError):
                print("ID de categoría inválido")

        # Filtro por marca
        if marca:
            try:
                marca_id = int(marca)
                queryset = queryset.filter(marca_id=marca_id)
                print(f"Filtrando por marca ID: {marca_id}")
                print(f"Productos encontrados: {queryset.count()}")
            except (ValueError, TypeError):
                print("ID de marca inválido")

        # Filtro por stock bajo
        if stock_bajo:
            if stock_bajo == 'bajo':
                queryset = queryset.filter(cantidades__lte=10)
            elif stock_bajo == 'medio':
                queryset = queryset.filter(cantidades__gt=10, cantidades__lte=30)
            elif stock_bajo == 'alto':
                queryset = queryset.filter(cantidades__gt=30)
            print(f"Filtrando por stock: {stock_bajo}")

        print(f"Total de productos después de filtros: {queryset.count()}")
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Productos'

        # Agregar opciones para los filtros
        context['categorias'] = CategoriaProducto.objects.all()
        context['marcas'] = MarcaCosmetico.objects.all()

        # Pasar valores actuales de filtros
        context['filtros_actuales'] = {
            'estado': self.request.GET.get('estado', ''),
            'categoria': self.request.GET.get('categoria', ''),
            'marca': self.request.GET.get('marca', ''),
            'stock_bajo': self.request.GET.get('stock_bajo', ''),
        }

        print(f"Filtros actuales en contexto: {context['filtros_actuales']}")
        return context

    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)


def pagina_ventas(request):
    """Vista para la página pública de ventas"""
    # Productos destacados: máximo 8 más recientes activos
    productos_destacados = Producto.objects.filter(estado='A').order_by('-id_producto')[:8]

    # Productos más vendidos
    productos_mas_vendidos = (
        Producto.objects.filter(estado='A')
        .annotate(
            total_vendido=Coalesce(
                Sum('detalles__cantidad'),
                0,
                output_field=FloatField()
            )
        )
        .filter(total_vendido__gt=0)
        .order_by('-total_vendido')[:8]
    )

    context = {
        'productos': productos_destacados,
        'productos_destacados': productos_destacados,
        'productos_mas_vendidos': productos_mas_vendidos,
    }

    return render(request, "Pagina_Ventas/Pagina-Ventas.html", context)


# Crear producto
class ProductoCreateView(CreateView):
    model = Producto
    form_class = ProductoForm
    template_name = "Productos/crear.html"
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    permission_required = "apl_euphoria.add_producto"

    def form_valid(self, form):
        messages.success(self.request, '¡Producto creado con éxito!')
        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.FILES.get('imagen') or self.request.POST.get('imagen-clear'):
            messages.warning(
                self.request,
                '⚠️ La imagen cargada se ha perdido debido a errores en el formulario. '
                'Por favor, vuelva a cargar la imagen.'
            )
        return super().form_invalid(form)

    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear Producto'
        return context


class CategoriaAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = CategoriaProducto.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


class MarcaAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = MarcaCosmetico.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


# Editar producto
class ProductoUpdateView(UpdateView):
    model = Producto
    template_name = "Productos/editar.html"
    form_class = ProductoForm
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    permission_required = "apl_euphoria.change_producto"

    def form_valid(self, form):
        messages.success(self.request, '¡Producto editado con éxito!')
        return super().form_valid(form)

    def form_invalid(self, form):
        if self.request.FILES.get('imagen'):
            messages.warning(
                self.request,
                '⚠️ La nueva imagen cargada se ha perdido debido a errores en el formulario. '
                'Por favor, vuelva a cargar la imagen.'
            )
        return super().form_invalid(form)

    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Producto'
        return context


class ProductoDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Producto
    template_name = "Productos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    permission_required = "apl_euphoria.delete_producto"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Producto'
        producto = self.get_object()

        # Obtener el producto con las anotaciones que funcionan
        producto_anotado = Producto.objects.annotate(
            tiene_detalles_venta=Exists(DetalleVenta.objects.filter(producto=OuterRef('pk'))),
            tiene_detalles_pedido=Exists(DetallePedido.objects.filter(producto=OuterRef('pk'))),
            tiene_compras=Exists(Compra.objects.filter(producto=OuterRef('pk'))),
            tiene_promociones=Exists(Promocion.objects.filter(producto=OuterRef('pk')))
        ).get(pk=producto.pk)

        # Verificar facturas manualmente
        tiene_facturas = producto.tiene_relaciones_facturas()

        # Determinar si tiene relaciones
        context['tiene_relaciones'] = (
            producto_anotado.tiene_detalles_venta or
            producto_anotado.tiene_detalles_pedido or
            tiene_facturas or
            producto_anotado.tiene_compras or
            producto_anotado.tiene_promociones
        )

        # Detallar qué relaciones tiene
        relaciones = []
        if producto.detalles.exists():
            relaciones.append(f"Ventas ({producto.detalles.count()})")
        if producto.detalles_pedido.exists():
            relaciones.append(f"Pedidos ({producto.detalles_pedido.count()})")

        # Verificar facturas de forma segura
        try:
            facturas_count = producto.contar_facturas_relacionadas()
            if facturas_count > 0:
                relaciones.append(f"Facturas ({facturas_count})")
        except:
            pass

        if producto.compra_set.exists():
            relaciones.append(f"Compras ({producto.compra_set.count()})")
        if producto.promocion_set.exists():
            relaciones.append(f"Promociones ({producto.promocion_set.count()})")

        context['relaciones'] = relaciones
        context['total_relaciones'] = len(relaciones)

        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        # Usar el método del modelo para verificar relaciones
        tiene_relaciones = self.object.tiene_relaciones()

        if tiene_relaciones:
            messages.error(
                request,
                f'⚠️ No se puede eliminar el producto "{self.object.nombre}" porque está relacionado con otros registros. '
                'El producto ha sido desactivado en su lugar.'
            )
            self.object.estado = 'I'
            self.object.save()
            return redirect(self.success_url)

        try:
            response = super().delete(request, *args, **kwargs)
            messages.success(request, f'✓ Producto "{self.object.nombre}" eliminado correctamente.')
            return response
        except ProtectedError:
            messages.error(
                request,
                f'⚠️ No se puede eliminar el producto "{self.object.nombre}" porque está protegido por el sistema. '
                'El producto ha sido desactivado en su lugar.'
            )
            self.object.estado = 'I'
            self.object.save()
            return redirect(self.success_url)


def producto_detalle_json(request, id_producto):
    """Vista AJAX para obtener detalles del producto"""
    producto = get_object_or_404(Producto, id_producto=id_producto)
    data = {
        'nombre': producto.nombre,
        'precio': str(producto.precio),
        'descripcion': producto.descripcion_breve,
        'imagen_url': producto.imagen.url if producto.imagen else '',
        'cantidades': producto.cantidades,
        'categoria': producto.categoria.nombre if producto.categoria else 'Sin categoría',
        'marca': producto.marca.nombre if producto.marca else 'Sin marca',
        'beneficios': ['Hidratación intensa', 'Protección contra rayos UV', 'Textura ligera']
    }
    return JsonResponse(data)


@login_required
def producto_cambiar_estado(request, pk):
    """Vista para alternar el estado del producto entre Activo/Inactivo"""
    producto = get_object_or_404(Producto, pk=pk)

    if producto.estado == 'A':
        producto.estado = 'I'
        messages.success(request, f'✓ Producto "{producto.nombre}" desactivado correctamente.')
    else:
        producto.estado = 'A'
        messages.success(request, f'✓ Producto "{producto.nombre}" activado correctamente.')

    producto.save()
    return redirect('apl_euphoria:producto_lista')


def ubicacion(request):
    """Vista para mostrar la página de ubicación"""
    return render(request, 'Pagina_Ventas/ubicacion.html')


# Funciones de exportación
def exportar_productos_excel(request):
    """Exportar lista de productos a Excel"""
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Productos"

    # Encabezados
    ws.append(["ID", "Nombre", "Precio", "Cantidad", "Categoría", "Marca", "Descripción", "Estado"])

    # Datos
    productos = Producto.objects.all()
    for p in productos:
        ws.append([
            p.id_producto,
            p.nombre,
            float(p.precio),
            p.cantidades,
            p.categoria.nombre if p.categoria else "",
            p.marca.nombre if p.marca else "",
            p.descripcion_breve or "",
            "Activo" if p.estado == "A" else "Inactivo"
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="productos.xlsx"'
    wb.save(response)
    return response


@login_required
def ajustar_inventario(request, pk):
    """Vista para ajustar la cantidad de inventario de un producto"""
    producto = get_object_or_404(Producto, pk=pk)

    if request.method == 'POST':
        form = AjusteInventarioForm(request.POST, producto=producto)

        if form.is_valid():
            try:
                tipo_ajuste = form.cleaned_data['tipo_ajuste']
                cantidad = form.cleaned_data['cantidad']
                motivo = form.cleaned_data['motivo']

                # Realizar el ajuste
                ajuste = producto.ajustar_cantidad(
                    nueva_cantidad=cantidad,
                    tipo_ajuste=tipo_ajuste,
                    motivo=motivo,
                    usuario=request.user
                )

                # Mensaje de éxito
                if tipo_ajuste == 'establecer':
                    messages.success(
                        request,
                        f'✓ Cantidad establecida en {producto.cantidades} unidades. '
                        f'(Cambio: {ajuste.diferencia:+d})'
                    )
                elif tipo_ajuste == 'incrementar':
                    messages.success(
                        request,
                        f'✓ Se agregaron {cantidad} unidades. '
                        f'Stock actual: {producto.cantidades} unidades.'
                    )
                elif tipo_ajuste == 'decrementar':
                    messages.success(
                        request,
                        f'✓ Se retiraron {cantidad} unidades. '
                        f'Stock actual: {producto.cantidades} unidades.'
                    )

                return redirect('apl_euphoria:producto_lista')

            except ValidationError as e:
                messages.error(request, f'❌ Error: {e.message}')
        else:
            messages.error(request, '❌ Por favor corrija los errores en el formulario.')
    else:
        form = AjusteInventarioForm(producto=producto)

    context = {
        'form': form,
        'producto': producto,
        'titulo': f'Ajustar Inventario - {producto.nombre}'
    }

    return render(request, 'Productos/ajustar_inventario.html', context)


@login_required
def historial_ajustes_inventario(request, pk):
    """Vista para ver el historial de ajustes de inventario de un producto"""
    producto = get_object_or_404(Producto, pk=pk)
    ajustes = AjusteInventario.objects.filter(producto=producto).select_related('usuario')

    # Calcular estadísticas
    total_ajustes = ajustes.count()
    total_incrementos = ajustes.filter(tipo_ajuste='incrementar').count()
    total_decrementos = ajustes.filter(tipo_ajuste='decrementar').count()

    context = {
        'producto': producto,
        'ajustes': ajustes,
        'total_ajustes': total_ajustes,
        'total_incrementos': total_incrementos,
        'total_decrementos': total_decrementos,
        'titulo': f'Historial de Inventario - {producto.nombre}'
    }

    return render(request, 'Productos/historial_inventario.html', context)


@login_required
def ajustar_inventario_rapido(request, pk):
    """Vista AJAX para ajustes rápidos de inventario desde la lista de productos"""
    if request.method == 'POST':
        producto = get_object_or_404(Producto, pk=pk)

        try:
            tipo_ajuste = request.POST.get('tipo_ajuste')
            cantidad = int(request.POST.get('cantidad', 0))
            motivo = request.POST.get('motivo', 'Ajuste rápido desde lista de productos')

            # Realizar el ajuste
            ajuste = producto.ajustar_cantidad(
                nueva_cantidad=cantidad,
                tipo_ajuste=tipo_ajuste,
                motivo=motivo,
                usuario=request.user
            )

            return JsonResponse({
                'success': True,
                'mensaje': f'Inventario actualizado. Stock actual: {producto.cantidades}',
                'nueva_cantidad': producto.cantidades,
                'diferencia': ajuste.diferencia
            })

        except ValidationError as e:
            return JsonResponse({
                'success': False,
                'error': str(e.message)
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)

    return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)