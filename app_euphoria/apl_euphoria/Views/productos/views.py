from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.decorators.cache import never_cache
from django.shortcuts import redirect,render, get_object_or_404
from apl_euphoria.models import Producto, CategoriaProducto, MarcaCosmetico, Factura, AjusteInventario
from dal import autocomplete
from apl_euphoria.forms import ProductoForm, ProductoVendedorForm, AjusteInventarioForm
from django.contrib import messages
from django.http import JsonResponse, FileResponse, Http404
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.db.models import Exists, OuterRef, Q
from django.db.models.deletion import ProtectedError
from datetime import datetime
from django.core.exceptions import ValidationError
from apl_euphoria.image_utils import verify_image_token, generate_image_token, get_secure_image_url
import os
from django.conf import settings


# Vista para listar productos CON FILTROS CORREGIDOS
class ProductoListView(ListView):
    model = Producto
    template_name = "Productos/lista_productos.html"
    context_object_name = 'productos'

    def get_queryset(self):
        # Anotar cada producto con un indicador de si tiene relaciones
        from apl_euphoria.models import DetalleVenta, DetallePedido, Compra, Promocion

        queryset = self.model.objects.annotate(
            tiene_detalles_venta=Exists(DetalleVenta.objects.filter(producto=OuterRef('pk'))),
            tiene_detalles_pedido=Exists(DetallePedido.objects.filter(producto=OuterRef('pk'))),
            tiene_compras=Exists(Compra.objects.filter(producto=OuterRef('pk'))),
            tiene_promociones=Exists(Promocion.objects.filter(producto=OuterRef('pk')))
        )

        # APLICAR FILTROS CORREGIDOS - USANDO LOS NOMBRES CORRECTOS DE LOS CAMPOS
        estado = self.request.GET.get('estado', '').strip()
        categoria = self.request.GET.get('categoria', '').strip()
        marca = self.request.GET.get('marca', '').strip()
        stock_bajo = self.request.GET.get('stock_bajo', '').strip()

        # Debug: imprimir los valores de los filtros
        print(f"Filtros recibidos - Estado: {estado}, Categoría: {categoria}, Marca: {marca}, Stock: {stock_bajo}")

        # Filtro por estado
        if estado:
            queryset = queryset.filter(estado=estado)
            print(f"Filtrando por estado: {estado}")

        # Filtro por categoría (CORREGIDO - usando el campo correcto 'categoria')
        if categoria:
            try:
                categoria_id = int(categoria)
                queryset = queryset.filter(categoria_id=categoria_id)
                print(f"Filtrando por categoría ID: {categoria_id}")
                # Debug: verificar si hay productos con esta categoría
                productos_filtrados = queryset.count()
                print(f"Productos encontrados después de filtrar por categoría: {productos_filtrados}")

                # Debug adicional: mostrar los productos filtrados
                productos_lista = list(queryset.values('id_producto', 'nombre', 'categoria_id'))
                print(f"Productos filtrados: {productos_lista}")

            except (ValueError, TypeError):
                # Si no es un ID válido, ignorar el filtro
                print("ID de categoría inválido")
                pass

        # Filtro por marca (CORREGIDO - usando el campo correcto 'marca')
        if marca:
            try:
                marca_id = int(marca)
                queryset = queryset.filter(marca_id=marca_id)
                print(f"Filtrando por marca ID: {marca_id}")
                # Debug: verificar si hay productos con esta marca
                productos_filtrados = queryset.count()
                print(f"Productos encontrados después de filtrar por marca: {productos_filtrados}")

                # Debug adicional: mostrar los productos filtrados
                productos_lista = list(queryset.values('id_producto', 'nombre', 'marca_id'))
                print(f"Productos filtrados: {productos_lista}")

            except (ValueError, TypeError):
                # Si no es un ID válido, ignorar el filtro
                print("ID de marca inválido")
                pass

        # Filtro por stock bajo
        if stock_bajo:
            if stock_bajo == 'bajo':
                queryset = queryset.filter(cantidades__lte=10)
                print("Filtrando por stock bajo (≤10)")
            elif stock_bajo == 'medio':
                queryset = queryset.filter(cantidades__gt=10, cantidades__lte=30)
                print("Filtrando por stock medio (11-30)")
            elif stock_bajo == 'alto':
                queryset = queryset.filter(cantidades__gt=30)
                print("Filtrando por stock alto (>30)")

        print(f"Total de productos después de aplicar filtros: {queryset.count()}")
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Productos'

        # Agregar opciones para los filtros
        context['categorias'] = CategoriaProducto.objects.all()
        context['marcas'] = MarcaCosmetico.objects.all()

        # Debug: imprimir categorías y marcas disponibles (CORREGIDO - usando los nombres correctos de campos)
        categorias_disponibles = list(context['categorias'].values('id_categoria', 'nombre'))
        marcas_disponibles = list(context['marcas'].values('id_marca', 'nombre'))
        print(f"Categorías disponibles: {categorias_disponibles}")
        print(f"Marcas disponibles: {marcas_disponibles}")

        # Pasar valores actuales de filtros al contexto
        context['filtros_actuales'] = {
            'estado': self.request.GET.get('estado', ''),
            'categoria': self.request.GET.get('categoria', ''),
            'marca': self.request.GET.get('marca', ''),
            'stock_bajo': self.request.GET.get('stock_bajo', ''),
        }

        # Debug: imprimir filtros actuales
        print(f"Filtros actuales en contexto: {context['filtros_actuales']}")

        return context

    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)


def pagina_ventas(request):
    from django.db.models import Sum, FloatField
    from django.db.models.functions import Coalesce

    # Productos destacados: máximo 8 más recientes activos (4 arriba, 4 abajo)
    productos_destacados = Producto.objects.filter(estado='A').order_by('-id_producto')[:8]

    # Productos más vendidos: agregación por cantidad vendida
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
        'productos': productos_destacados,  # Para compatibilidad con template actual
        'productos_destacados': productos_destacados,
        'productos_mas_vendidos': productos_mas_vendidos,
    }

    return render(request, "Pagina_Ventas/Pagina-Ventas.html", context)

def pagina_nosotros(request):
    """
    Vista para la página 'Nosotros' de la tienda Euphoria.
    Muestra información sobre la misión, valores y características de la tienda.
    """
    return render(request, "Pagina_Ventas/nosotros.html")

# crear producto
class ProductoCreateView(CreateView):
    model = Producto
    form_class = ProductoForm
    template_name = "Productos/crear.html"
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    permission_required = "apl_euphoria.add_producto"

    def get_form_class(self):
        """Usa formulario restringido si el usuario es vendedor."""
        try:
            from customlogin.models import UserRole
            user_role = UserRole.objects.filter(user=self.request.user).first()
            if user_role and user_role.role == 'VENDEDOR':
                return ProductoVendedorForm
        except Exception:
            pass
        return ProductoForm

    def get_initial(self):
        initial = super().get_initial()
        # Para vendedores, si no hay precio inicial se deja vacío para que lo ingresen
        return initial

    def form_valid(self, form):
        messages.success(self.request, '¡Producto creado con éxito!')
        return super().form_valid(form)

    def form_invalid(self, form):
        # Verificar si se había cargado una imagen pero se perdió por errores de validación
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
        # Indicar si es vendedor para mostrar nota en template
        try:
            from customlogin.models import UserRole
            user_role = UserRole.objects.filter(user=self.request.user).first()
            context['es_vendedor'] = user_role and user_role.role == 'VENDEDOR'
        except Exception:
            context['es_vendedor'] = False
        return context

    def crear_producto(request):
        if request.method == 'POST':
            form = ProductoForm(request.POST, request.FILES)
            if form.is_valid():
                form.save()
                messages.success(request, 'Producto creado exitosamente.')
                return redirect('apl_euphoria:producto_lista')
        else:
            form = ProductoForm()
        return render(request, 'apl_euphoria/crear.html', {'form': form})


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


class ProductoUpdateView(UpdateView):
    model = Producto
    template_name = "Productos/editar.html"
    form_class = ProductoForm
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    permission_required = "apl_euphoria.change_producto"

    def _es_vendedor(self):
        try:
            from customlogin.models import UserRole
            ur = UserRole.objects.filter(user=self.request.user).first()
            return ur and ur.role == 'VENDEDOR'
        except Exception:
            return False

    def get_form_class(self):
        """Usa formulario restringido si el usuario es vendedor."""
        if self._es_vendedor():
            return ProductoVendedorForm
        return ProductoForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['is_edit_mode'] = True
        return kwargs

    def form_valid(self, form):
        # No permitir cambios en cantidades desde el formulario de edición
        if 'cantidades' in form.changed_data:
            form.instance.cantidades = self.get_object().cantidades
            messages.warning(
                self.request,
                '⚠️ El campo cantidad no puede modificarse desde aquí. Usa "Ajustar Inventario" para cambiar el stock.'
            )
        # Proteger precio si es vendedor
        if self._es_vendedor() and 'precio' in form.changed_data:
            form.instance.precio = self.get_object().precio
        messages.success(self.request, '¡Producto editado con éxito!')
        return super().form_valid(form)

    def form_invalid(self, form):
        # Verificar si se había cargado una imagen nueva pero se perdió por errores de validación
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
        context['es_vendedor'] = self._es_vendedor()
        return context

    def editar_producto(request, id_producto):
        producto = get_object_or_404(Producto, id_producto=id_producto)
        if request.method == 'POST':
            form = ProductoForm(request.POST, request.FILES, instance=producto)
            if form.is_valid():
                form.save()
                messages.success(request, 'Producto actualizado exitosamente.')
                return redirect('apl_euphoria:producto_lista')
        else:
            form = ProductoForm(instance=producto)
        return render(request, 'apl_euphoria/editar.html', {'form': form})


class ProductoDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Producto
    template_name = "Productos/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:producto_lista')
    permission_required = "apl_euphoria.delete_producto"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Producto'
        producto = self.get_object()
        context['tiene_relaciones'] = producto.tiene_relaciones()

        relaciones = []
        # Usar los nombres correctos según los related_name definidos en los modelos
        if hasattr(producto, 'detalles') and producto.detalles.exists():
            relaciones.append(f"Detalles de Venta ({producto.detalles.count()})")
        if hasattr(producto, 'detalles_pedido') and producto.detalles_pedido.exists():
            relaciones.append(f"Detalles de Pedido ({producto.detalles_pedido.count()})")
        if hasattr(producto, 'compra_set') and producto.compra_set.exists():
            relaciones.append(f"Compras ({producto.compra_set.count()})")
        if hasattr(producto, 'promocion_set') and producto.promocion_set.exists():
            relaciones.append(f"Promociones ({producto.promocion_set.count()})")

        context['relaciones'] = relaciones
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        if self.object.tiene_relaciones():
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
        except ProtectedError as e:
            messages.error(
                request,
                f'⚠️ No se puede eliminar el producto "{self.object.nombre}" porque está protegido por el sistema. '
                'El producto ha sido desactivado en su lugar.'
            )
            self.object.estado = 'I'
            self.object.save()
            return redirect(self.success_url)


def producto_detalle_json(request, id_producto):
    """API JSON para obtener detalles de un producto con imágenes seguras"""
    try:
        producto = Producto.objects.get(id_producto=id_producto)

        # Generar URL segura para la imagen
        imagen_url = ''
        if producto.imagen and producto.imagen.name:
            try:
                token = generate_image_token(producto.imagen.name)
                from django.urls import reverse
                imagen_url = request.build_absolute_uri(reverse('apl_euphoria:secure_image', kwargs={'token': token}))
            except Exception as e:
                print(f"Error generando URL de imagen: {e}")
                # Intentar usar URL estática como fallback
                try:
                    imagen_url = request.build_absolute_uri(producto.imagen.url)
                except:
                    imagen_url = ''

        data = {
            'success': True,
            'nombre': producto.nombre,
            'precio': float(producto.precio),
            'descripcion': producto.descripcion_breve or 'Sin descripción disponible',
            'imagen_url': imagen_url,
            'cantidades': producto.cantidades,
            'categoria': producto.categoria.nombre if producto.categoria else 'Sin categoría',
            'marca': producto.marca.nombre if producto.marca else 'Sin marca',
            'beneficios': ['Hidratación intensa', 'Protección contra rayos UV', 'Textura ligera']
        }
        return JsonResponse(data)
    except Producto.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Producto no encontrado'
        }, status=404)
    except Exception as e:
        print(f"Error en producto_detalle_json: {e}")
        return JsonResponse({
            'success': False,
            'error': 'Error al cargar el producto'
        }, status=500)



@login_required
def producto_cambiar_estado(request, pk):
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
    return render(request, 'Pagina_Ventas/../../templates/Secciones/ubicacion.html')


# Funciones de exportación
def exportar_productos_excel(request):
    from openpyxl import Workbook
    from django.http import HttpResponse

    wb = Workbook()
    ws = wb.active
    ws.title = "Productos"

    ws.append(["ID", "Nombre", "Precio", "Cantidad", "Categoría", "Marca", "Descripción", "Estado"])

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
    """
    Vista para ajustar la cantidad de inventario de un producto
    """
    producto = get_object_or_404(Producto, pk=pk)

    if request.method == 'POST':
        form = AjusteInventarioForm(request.POST, producto=producto)

        if form.is_valid():
            try:
                tipo_ajuste = form.cleaned_data['tipo_ajuste']
                cantidad = form.cleaned_data['cantidad']
                motivo = form.cleaned_data['motivo']

                # Realizar el ajuste usando el método del modelo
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
    """
    Vista para ver el historial de ajustes de inventario de un producto
    """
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
    """
    Vista AJAX para ajustes rápidos de inventario desde la lista de productos
    """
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


def producto_detalle_page(request, id_producto):
    """Vista para mostrar la página de detalle del producto con carrusel de imágenes"""
    producto = get_object_or_404(Producto, id_producto=id_producto)

    # Recopilar todas las imágenes disponibles del producto (objetos, no URLs)
    imagenes = []
    if producto.imagen:
        imagenes.append(producto.imagen)
    if producto.imagen_2:
        imagenes.append(producto.imagen_2)
    if producto.imagen_3:
        imagenes.append(producto.imagen_3)

    # Obtener productos relacionados de la misma marca
    productos_relacionados = Producto.objects.filter(
        marca=producto.marca,
        estado='A'
    ).exclude(
        id_producto=producto.id_producto
    ).order_by('-id_producto')[:10]

    context = {
        'producto': producto,
        'imagenes': imagenes,
        'productos_relacionados': productos_relacionados,
    }

    return render(request, 'Productos/detalle_producto.html', context)


def secure_image_view(request, token):
    """
    Vista para servir imágenes de productos de forma segura usando tokens firmados.
    El token verifica que la solicitud es válida y no ha expirado.
    """
    # Verificar el token
    image_path = verify_image_token(token)

    if not image_path:
        raise Http404("Imagen no encontrada o token inválido")

    # Construir la ruta completa del archivo
    full_path = os.path.join(settings.MEDIA_ROOT, image_path)

    # Verificar que el archivo existe
    if not os.path.exists(full_path):
        raise Http404("Imagen no encontrada")

    # Verificar que la ruta está dentro de MEDIA_ROOT (seguridad)
    real_path = os.path.realpath(full_path)
    media_root = os.path.realpath(settings.MEDIA_ROOT)

    if not real_path.startswith(media_root):
        raise Http404("Acceso denegado")

    # Servir el archivo
    try:
        return FileResponse(open(full_path, 'rb'))
    except Exception as e:
        raise Http404("Error al cargar la imagen")

