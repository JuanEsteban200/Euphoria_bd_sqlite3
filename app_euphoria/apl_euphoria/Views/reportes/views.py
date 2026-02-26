# ========================================
# VISTAS DE REPORTES
# ========================================

from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime
import json


# ==================== VISTA PRINCIPAL ====================

@login_required
@permission_required('apl_euphoria.view_administrador', raise_exception=True)
def respaldo_index(request):
    """Vista principal del módulo de Respaldo y Reportes"""

    # Obtener reportes guardados del usuario
    reportes = ReportePersonalizado.objects.filter(
        usuario=request.user,
        activo=True
    ).order_by('-ultima_ejecucion')

    # Estadísticas - CORREGIDO: Incluir pedidos de carrito
    total_pedidos_locales = Pedido.objects.count()
    total_pedidos_web = 0

    try:
        from django.apps import apps
        if apps.is_installed('carrito'):
            PedidoCarrito = apps.get_model('carrito', 'PedidoCarrito')
            total_pedidos_web = PedidoCarrito.objects.count()
    except:
        pass

    stats = {
        'total_ventas': Venta.objects.count(),
        'total_pedidos': total_pedidos_locales + total_pedidos_web,  # CORREGIDO
        'total_pagos': PagoNuevo.objects.count(),
        'total_productos': Producto.objects.count(),
        'total_compras': Compra.objects.count(),
        'total_facturas': Factura.objects.count(),
    }

    context = {
        'reportes': reportes,
        'stats': stats,
    }

    return render(request, 'respaldo/respaldo_index.html', context)


# ==================== VENTAS ====================
from datetime import datetime


@login_required
@permission_required('apl_euphoria.view_venta', raise_exception=True)
def respaldo_ventas(request):
    """Vista para exportar ventas con filtros personalizados"""

    ventas = Venta.objects.all().select_related(
        'id_vendedor', 'id_cliente', 'id_pedido', 'id_pedido_web'
    ).prefetch_related('detalles__producto')

    filtros_aplicados = {}

    # Filtro por tipo de venta
    tipo_venta = request.GET.get('tipo_venta')
    if tipo_venta == 'presencial':
        ventas = ventas.filter(id_pedido_web__isnull=True)
        filtros_aplicados['Tipo'] = 'Presencial'
    elif tipo_venta == 'pedido_web':
        ventas = ventas.filter(id_pedido_web__isnull=False)
        filtros_aplicados['Tipo'] = 'Pedido Web'

    # Filtro por estado de pago
    estado_pago = request.GET.get('estado_pago')
    if estado_pago:
        ventas = ventas.filter(estado_pago=estado_pago)
        filtros_aplicados['Estado'] = dict(Venta.ESTADO_PAGO_CHOICES).get(estado_pago)

    # Filtro por fecha - CORREGIDO ✅
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            ventas = ventas.filter(fecha__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            ventas = ventas.filter(fecha__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    # Filtro por vendedor
    vendedor_id = request.GET.get('vendedor')
    if vendedor_id:
        ventas = ventas.filter(id_vendedor_id=vendedor_id)
        try:
            vendedor = Vendedor.objects.get(id_vendedor=vendedor_id)
            filtros_aplicados['Vendedor'] = vendedor.nombre_completo
        except:
            pass

    # Filtro por cliente
    cliente_id = request.GET.get('cliente')
    if cliente_id:
        ventas = ventas.filter(id_cliente_id=cliente_id)
        try:
            cliente = Cliente.objects.get(id_cliente=cliente_id)
            filtros_aplicados['Cliente'] = cliente.nombre_completo
        except:
            pass

    ventas = ventas.order_by('-fecha')
    vista_previa = ventas[:10]
    total_registros = ventas.count()

    vendedores = Vendedor.objects.filter(estado='A').order_by('nombre_completo')
    clientes = Cliente.objects.all().order_by('nombre_completo')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_productos = request.GET.get('incluir_productos') == 'on'
        incluir_cliente = request.GET.get('incluir_cliente') == 'on'
        incluir_vendedor = request.GET.get('incluir_vendedor') == 'on'

        if formato == 'excel':
            return exportar_ventas_excel(ventas, incluir_productos, incluir_cliente, incluir_vendedor,
                                         filtros_aplicados)
        elif formato == 'pdf':
            return exportar_ventas_pdf(ventas, incluir_productos, incluir_cliente, incluir_vendedor, filtros_aplicados)

    context = {
        'ventas': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'vendedores': vendedores,
        'clientes': clientes,
        'estados_pago': Venta.ESTADO_PAGO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_ventas.html', context)


# ==================== PEDIDOS ====================
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@login_required
@permission_required('apl_euphoria.view_pedido', raise_exception=True)
def respaldo_pedidos(request):
    """Vista para exportar pedidos - INCLUYE PEDIDOS LOCALES Y WEB"""

    # ✅ DEPURACIÓN: Verificar si hay pedidos en la base de datos
    total_pedidos_locales_db = Pedido.objects.filter(activo=True).count()
    print(f"=== DEPURACIÓN: Total pedidos locales en DB: {total_pedidos_locales_db}")

    # ✅ Obtener pedidos locales
    pedidos_locales = Pedido.objects.filter(activo=True).select_related(
        'id_cliente', 'id_vendedor'
    ).prefetch_related('detalles__producto')

    print(f"Pedidos locales después de queryset: {pedidos_locales.count()}")

    # ✅ Obtener pedidos del carrito (web)
    pedidos_web = []
    total_pedidos_web_db = 0
    try:
        from carrito.models import PedidoCarrito
        total_pedidos_web_db = PedidoCarrito.objects.filter(activo=True).count()
        print(f"Total pedidos web en DB: {total_pedidos_web_db}")

        pedidos_web = PedidoCarrito.objects.filter(activo=True).select_related(
            'cliente'
        ).prefetch_related('detalles__producto')

        print(f"Pedidos web después de queryset: {pedidos_web.count()}")
    except ImportError as e:
        print(f"Error importando PedidoCarrito: {e}")
        pass
    except Exception as e:
        print(f"Error obteniendo pedidos web: {e}")

    # ✅ Crear lista unificada
    todos_los_pedidos = []

    # Agregar pedidos locales
    for p in pedidos_locales:
        try:
            # Depuración: Ver datos del pedido local
            print(f"Procesando pedido local ID: {p.id_pedido}, Fecha: {p.fecha}, Total: {p.total}")

            # Obtener nombre del cliente de forma segura
            cliente_nombre = "—"
            if p.id_cliente:
                try:
                    cliente_nombre = getattr(p.id_cliente, 'nombre_completo', str(p.id_cliente))
                except:
                    cliente_nombre = f"Cliente ID: {p.id_cliente.id}"

            todos_los_pedidos.append({
                'tipo': 'local',
                'objeto': p,
                'id': p.id_pedido,
                'fecha': p.fecha,
                'cliente_nombre': cliente_nombre,
                'estado_envio': p.estado_envio or 'pendiente',
                'estado_pago': p.estado_pago or 'pendiente',
                'metodo_pago_display': p.get_metodo_pago_display() if p.metodo_pago else "No especificado",
                'metodo_pago': p.metodo_pago,  # Agregar el valor raw para filtros
                'total': float(p.total) if p.total else 0,
            })
        except Exception as e:
            print(f"Error procesando pedido local {getattr(p, 'id_pedido', 'desconocido')}: {e}")
            continue

    # Agregar pedidos web
    for p in pedidos_web:
        try:
            # Depuración: Ver datos del pedido web
            print(f"Procesando pedido web ID: {p.numero_pedido}, Fecha: {p.fecha_creacion}, Total: {p.total}")

            # Obtener nombre del cliente de forma segura
            cliente_nombre = "—"
            if hasattr(p, 'cliente') and p.cliente:
                try:
                    cliente_nombre = getattr(p.cliente, 'nombre_completo', str(p.cliente))
                except:
                    cliente_nombre = f"Cliente ID: {p.cliente.id}"
            elif hasattr(p, 'nombre_completo') and p.nombre_completo:
                cliente_nombre = p.nombre_completo

            todos_los_pedidos.append({
                'tipo': 'web',
                'objeto': p,
                'id': p.numero_pedido,
                'fecha': p.fecha_creacion,
                'cliente_nombre': cliente_nombre,
                'estado_envio': p.estado_envio or 'pendiente',
                'estado_pago': p.estado_pago or 'pendiente',
                'metodo_pago_display': p.get_metodo_pago_display() if p.metodo_pago else "No especificado",
                'metodo_pago': p.metodo_pago,  # Agregar el valor raw para filtros
                'total': float(p.total) if p.total else 0,
            })
        except Exception as e:
            print(f"Error procesando pedido web {getattr(p, 'numero_pedido', 'desconocido')}: {e}")
            continue

    print(f"Total de pedidos unificados antes de filtros: {len(todos_los_pedidos)}")

    # Ordenar por fecha (manejar fechas nulas)
    todos_los_pedidos.sort(
        key=lambda x: x['fecha'] if x['fecha'] else datetime.min,
        reverse=True
    )

    filtros_aplicados = {}

    # ✅ APLICAR FILTROS
    pedidos_filtrados = todos_los_pedidos.copy()
    print(f"Pedidos antes de filtros: {len(pedidos_filtrados)}")

    # Filtro por estado de envío
    estado_envio = request.GET.get('estado_envio')
    if estado_envio and estado_envio.strip():
        pedidos_filtrados = [p for p in pedidos_filtrados if p.get('estado_envio') == estado_envio]
        # Obtener el label del estado
        estado_label = dict(Pedido.ESTADO_ENVIO_CHOICES).get(estado_envio, estado_envio.title())
        filtros_aplicados['Estado Envío'] = estado_label
        print(f"Después de filtro estado_envio={estado_envio}: {len(pedidos_filtrados)} pedidos")

    # Filtro por estado de pago
    estado_pago = request.GET.get('estado_pago')
    if estado_pago and estado_pago.strip():
        pedidos_filtrados = [p for p in pedidos_filtrados if p.get('estado_pago') == estado_pago]
        estado_pago_map = {
            'pagado': 'Pagado',
            'pendiente': 'Pendiente',
            'no_pagado': 'No Pagado',
            'pendiente_aprobacion': 'Pendiente Aprobación',
            'reembolsado': 'Reembolsado'
        }
        filtros_aplicados['Estado Pago'] = estado_pago_map.get(estado_pago, estado_pago.title())
        print(f"Después de filtro estado_pago={estado_pago}: {len(pedidos_filtrados)} pedidos")

    # Filtro por fecha
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio and fecha_inicio.strip():
        try:
            fecha_inicio_dt = datetime.strptime(fecha_inicio, '%Y-%m-%d')
            pedidos_filtrados = [
                p for p in pedidos_filtrados
                if p.get('fecha') and hasattr(p['fecha'], 'date') and p['fecha'].date() >= fecha_inicio_dt.date()
            ]
            filtros_aplicados['Desde'] = fecha_inicio
            print(f"Después de filtro fecha_inicio={fecha_inicio}: {len(pedidos_filtrados)} pedidos")
        except Exception as e:
            print(f"Error en filtro fecha_inicio: {e}")

    if fecha_fin and fecha_fin.strip():
        try:
            fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d')
            pedidos_filtrados = [
                p for p in pedidos_filtrados
                if p.get('fecha') and hasattr(p['fecha'], 'date') and p['fecha'].date() <= fecha_fin_dt.date()
            ]
            filtros_aplicados['Hasta'] = fecha_fin
            print(f"Después de filtro fecha_fin={fecha_fin}: {len(pedidos_filtrados)} pedidos")
        except Exception as e:
            print(f"Error en filtro fecha_fin: {e}")

    # Filtro por método de pago
    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago and metodo_pago.strip():
        # Usar el campo 'metodo_pago' que agregamos al diccionario
        pedidos_filtrados = [p for p in pedidos_filtrados if p.get('metodo_pago') == metodo_pago]
        metodo_label = dict(Pedido.METODO_PAGO_CHOICES).get(metodo_pago, metodo_pago)
        filtros_aplicados['Método Pago'] = metodo_label
        print(f"Después de filtro metodo_pago={metodo_pago}: {len(pedidos_filtrados)} pedidos")

    print(f"Total pedidos después de todos los filtros: {len(pedidos_filtrados)}")

    # Vista previa (primeros 10)
    vista_previa = pedidos_filtrados[:10]
    total_registros = len(pedidos_filtrados)

    # ✅ EXPORTAR - PASAR LA LISTA DIRECTAMENTE
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_productos = request.GET.get('incluir_productos') == 'on'
        incluir_cliente = request.GET.get('incluir_cliente') == 'on'

        if formato == 'excel':
            return exportar_pedidos_excel(pedidos_filtrados, incluir_productos, incluir_cliente, filtros_aplicados)
        elif formato == 'pdf':
            return exportar_pedidos_pdf(pedidos_filtrados, incluir_productos, incluir_cliente, filtros_aplicados)

    # Depuración final
    print(f"=== FIN DEPURACIÓN ===")
    print(f"Enviando al template: {len(vista_previa)} pedidos de vista previa, total {total_registros}")

    context = {
        'pedidos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'estados_envio': Pedido.ESTADO_ENVIO_CHOICES,
        'estados_pago': Pedido.ESTADO_PAGO_CHOICES,
        'metodos_pago': Pedido.METODO_PAGO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_pedidos.html', context)


# ==================== PAGOS ====================

@login_required
@permission_required('apl_euphoria.view_pagonuevo', raise_exception=True)
def respaldo_pagos(request):
    """Vista para exportar pagos con filtros personalizados"""

    pagos = PagoNuevo.objects.all().select_related('venta', 'cliente')

    filtros_aplicados = {}

    # Filtro por estado
    estado = request.GET.get('estado')
    if estado:
        pagos = pagos.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(EstadoPago.choices).get(estado)

    # Filtro por método de pago - CORREGIDO
    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago:
        pagos = pagos.filter(metodo_pago=metodo_pago)
        filtros_aplicados['Método'] = dict(metodoPago.choices).get(metodo_pago)

    # Filtro por fecha - CORREGIDO ✅
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            pagos = pagos.filter(fecha_pago__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            pagos = pagos.filter(fecha_pago__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    pagos = pagos.order_by('-fecha_creacion')
    vista_previa = pagos[:10]
    total_registros = pagos.count()

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_venta = request.GET.get('incluir_venta') == 'on'
        incluir_cliente = request.GET.get('incluir_cliente') == 'on'

        if formato == 'excel':
            return exportar_pagos_excel(pagos, incluir_venta, incluir_cliente, filtros_aplicados)
        elif formato == 'pdf':
            return HttpResponse("PDF en desarrollo", content_type="text/plain")

    context = {
        'pagos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'estados': EstadoPago.choices,
        'metodos_pago': metodoPago.choices,
    }

    return render(request, 'respaldo/respaldo_pagos.html', context)


# ==================== PRODUCTOS ====================

@login_required
@permission_required('apl_euphoria.view_producto', raise_exception=True)
def respaldo_productos(request):
    """Vista para exportar productos con filtros personalizados"""

    productos = Producto.objects.all().select_related('categoria', 'marca')

    filtros_aplicados = {}

    estado = request.GET.get('estado')
    if estado:
        productos = productos.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(Producto.ESTADO_CHOICES).get(estado)

    categoria_id = request.GET.get('categoria')
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
        try:
            categoria = CategoriaProducto.objects.get(id_categoria=categoria_id)
            filtros_aplicados['Categoría'] = categoria.nombre
        except:
            pass

    marca_id = request.GET.get('marca')
    if marca_id:
        productos = productos.filter(marca_id=marca_id)
        try:
            marca = MarcaCosmetico.objects.get(id_marca=marca_id)
            filtros_aplicados['Marca'] = marca.nombre
        except:
            pass

    stock = request.GET.get('stock')
    if stock == 'sin_stock':
        productos = productos.filter(cantidades=0)
        filtros_aplicados['Stock'] = 'Sin stock'
    elif stock == 'bajo_stock':
        productos = productos.filter(cantidades__lte=10, cantidades__gt=0)
        filtros_aplicados['Stock'] = 'Bajo stock'
    elif stock == 'con_stock':
        productos = productos.filter(cantidades__gt=10)
        filtros_aplicados['Stock'] = 'Con stock'

    productos = productos.order_by('nombre')
    vista_previa = productos[:10]
    total_registros = productos.count()

    categorias = CategoriaProducto.objects.all().order_by('nombre')
    marcas = MarcaCosmetico.objects.all().order_by('nombre')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_categoria = request.GET.get('incluir_categoria') == 'on'
        incluir_marca = request.GET.get('incluir_marca') == 'on'

        if formato == 'excel':
            return exportar_productos_excel(productos, incluir_categoria, incluir_marca, filtros_aplicados)
        elif formato == 'pdf':
            return HttpResponse("PDF en desarrollo", content_type="text/plain")

    context = {
        'productos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'categorias': categorias,
        'marcas': marcas,
        'estados': Producto.ESTADO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_productos.html', context)


# ==================== COMPRAS ====================

@login_required
@permission_required('apl_euphoria.view_compra', raise_exception=True)
def respaldo_compras(request):
    """Vista para exportar compras con filtros personalizados"""

    compras = Compra.objects.all().select_related('proveedor', 'producto', 'administrador')

    filtros_aplicados = {}

    estado = request.GET.get('estado')
    if estado:
        compras = compras.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(Compra.ESTADO_CHOICES).get(estado)

    proveedor_id = request.GET.get('proveedor')
    if proveedor_id:
        compras = compras.filter(proveedor_id=proveedor_id)
        try:
            proveedor = Proveedor.objects.get(id_proveedor=proveedor_id)
            filtros_aplicados['Proveedor'] = proveedor.nombre_Empresa
        except:
            pass

    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago:
        compras = compras.filter(metodo_pago=metodo_pago)
        filtros_aplicados['Método'] = dict(Compra.METODO_PAGO_CHOICES).get(metodo_pago)

    # Filtro por fecha - CORREGIDO ✅
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            compras = compras.filter(fecha__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            compras = compras.filter(fecha__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    compras = compras.order_by('-fecha_compra')
    vista_previa = compras[:10]
    total_registros = compras.count()

    proveedores = Proveedor.objects.all().order_by('nombre_Empresa')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_producto = request.GET.get('incluir_producto') == 'on'
        incluir_proveedor = request.GET.get('incluir_proveedor') == 'on'

        if formato == 'excel':
            return exportar_compras_excel(compras, incluir_producto, incluir_proveedor, filtros_aplicados)
        elif formato == 'pdf':
            return HttpResponse("PDF en desarrollo", content_type="text/plain")

    context = {
        'compras': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'proveedores': proveedores,
        'estados': Compra.ESTADO_CHOICES,
        'metodos_pago': Compra.METODO_PAGO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_compras.html', context)


# ==================== FACTURAS ====================

from django.utils import timezone
from datetime import datetime


@login_required
@permission_required('apl_euphoria.view_factura', raise_exception=True)
def respaldo_facturas(request):
    """Vista para exportar facturas - SOLO COMPLETADAS - COPIADO DE LISTAR FACTURAS"""

    print("\n" + "=" * 80)
    print("🔍 DEPURACIÓN - RESPALDO FACTURAS")
    print("=" * 80)
    print(f"📋 Parámetros GET: {dict(request.GET)}")

    # ✅ Solo facturas completadas
    facturas = Factura.objects.filter(estado='completada').select_related('venta')
    print(f"📊 Facturas iniciales: {facturas.count()}")

    filtros_aplicados = {}

    # === FILTRO POR FECHAS - COPIADO EXACTO DE views/facturas/views.py ===
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d')
            fecha_inicio_obj = timezone.make_aware(fecha_inicio_obj)
            facturas = facturas.filter(fecha_emision__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
            print(f"✅ Filtro inicio: {fecha_inicio_obj} → {facturas.count()} facturas")
        except (ValueError, TypeError) as e:
            print(f"❌ Error fecha_inicio: {e}")

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d')
            fecha_fin_obj = fecha_fin_obj.replace(hour=23, minute=59, second=59)
            fecha_fin_obj = timezone.make_aware(fecha_fin_obj)
            facturas = facturas.filter(fecha_emision__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
            print(f"✅ Filtro fin: {fecha_fin_obj} → {facturas.count()} facturas")
        except (ValueError, TypeError) as e:
            print(f"❌ Error fecha_fin: {e}")

    print(f"📊 TOTAL FINAL: {facturas.count()} facturas")
    print(f"🔍 Filtros: {filtros_aplicados}")
    print("=" * 80 + "\n")

    facturas = facturas.order_by('-fecha_emision')
    vista_previa = facturas[:10]
    total_registros = facturas.count()

    print(f"📄 Enviando al template: {len(vista_previa)} facturas")
    if vista_previa:
        for f in vista_previa:
            print(f"   - {f.numero_factura} | {f.fecha_emision.date()} | {f.nombre_cliente}")

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_venta = request.GET.get('incluir_venta') == 'on'

        if formato == 'excel':
            return exportar_facturas_excel(facturas, incluir_venta, filtros_aplicados)
        elif formato == 'pdf':
            return exportar_facturas_pdf(facturas, incluir_venta, filtros_aplicados)

    context = {
        'facturas': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
    }

    return render(request, 'respaldo/respaldo_facturas.html', context)


# ==================== FUNCIONES DE EXPORTACIÓN EXCEL ====================

def exportar_ventas_excel(ventas, incluir_productos, incluir_cliente, incluir_vendedor, filtros):
    """Exporta ventas a Excel - CORREGIDO"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Ventas"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    ws.merge_cells('A1:J1')
    ws['A1'] = 'REPORTE DE VENTAS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:J{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:J{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Tipo', 'Estado', 'Método', 'Total']

    if incluir_vendedor:
        headers.append('Vendedor')
    if incluir_cliente:
        headers.extend(['Cliente', 'Email'])
    if incluir_productos:
        headers.append('Productos')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for venta in ventas:
        col = 1

        ws.cell(row=row, column=col, value=venta.id_venta).border = border
        col += 1

        ws.cell(row=row, column=col, value=venta.fecha.strftime('%d/%m/%Y')).border = border
        col += 1

        tipo = "Pedido Web" if venta.id_pedido_web else "Presencial"
        ws.cell(row=row, column=col, value=tipo).border = border
        col += 1

        ws.cell(row=row, column=col, value=venta.get_estado_pago_display()).border = border
        col += 1

        metodo = venta.get_metodo_pago_display() if venta.metodo_pago else "—"
        ws.cell(row=row, column=col, value=metodo).border = border
        col += 1

        total = Decimal(str(venta.total)) if venta.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        if incluir_vendedor:
            if venta.id_pedido_web:
                vendedor = "Venta Web"
            else:
                vendedor = venta.id_vendedor.nombre_completo if venta.id_vendedor else "Sin vendedor"
            ws.cell(row=row, column=col, value=vendedor).border = border
            col += 1

        if incluir_cliente:
            cliente = venta.id_cliente.nombre_completo if venta.id_cliente else "Cliente Ocasional"
            ws.cell(row=row, column=col, value=cliente).border = border
            col += 1

            email = venta.id_cliente.user.email if venta.id_cliente and venta.id_cliente.user else "—"
            ws.cell(row=row, column=col, value=email).border = border
            col += 1

        if incluir_productos:
            productos = venta.detalles.all()
            productos_text = ", ".join([f"{d.producto.nombre} (x{d.cantidad})" for d in productos])
            ws.cell(row=row, column=col, value=productos_text).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL VENTAS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=ventas.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL RECAUDADO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=ventas_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_pedidos_excel(pedidos, incluir_productos, incluir_cliente, filtros):
    """Exporta pedidos a Excel (compatible con queryset o lista de dicts)"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pedidos"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:J1')
    ws['A1'] = 'REPORTE DE PEDIDOS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:J{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:J{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Estado Envío', 'Estado Pago', 'Método', 'Total', 'Dirección']

    if incluir_cliente:
        headers.extend(['Cliente', 'Teléfono'])
    if incluir_productos:
        headers.append('Productos')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    # Helper para saber si recibimos una lista de dicts
    recibe_dicts = isinstance(pedidos, (list, tuple))

    for pedido in pedidos:
        col = 1

        # Normalizar acceso: si es dict, extraer valores; si es objeto, usar atributos
        if isinstance(pedido, dict):
            obj = pedido.get('objeto')
            id_val = pedido.get('id') or (getattr(obj, 'id_pedido', '—') if obj else '—')
            fecha_val = pedido.get('fecha') or (getattr(obj, 'fecha', None) if obj else None)
            # Estado envío y pago: tratar de mapear al label
            estado_envio_raw = pedido.get('estado_envio')
            estado_envio_label = dict(Pedido.ESTADO_ENVIO_CHOICES).get(estado_envio_raw, estado_envio_raw or '—')
            estado_pago_raw = pedido.get('estado_pago')
            estado_pago_label = dict(Pedido.ESTADO_PAGO_CHOICES).get(estado_pago_raw, estado_pago_raw or '—')
            metodo_pago_label = pedido.get('metodo_pago_display') or (obj.get_metodo_pago_display() if obj and hasattr(obj, 'get_metodo_pago_display') else '—')
            total_val = pedido.get('total') if pedido.get('total') is not None else (getattr(obj, 'total', 0) if obj else 0)
            direccion = pedido.get('direccion_entrega') or (getattr(obj, 'direccion_entrega', '—') if obj else '—')
            cliente_nombre = pedido.get('cliente_nombre') or (getattr(obj, 'id_cliente', None) and getattr(obj.id_cliente, 'nombre_completo', '—'))
            telefono_contacto = pedido.get('telefono_contacto') or (getattr(obj, 'telefono_contacto', '—') if obj else '—')
            detalles_obj = getattr(obj, 'detalles', None) if obj else None
        else:
            obj = pedido
            id_val = getattr(pedido, 'id_pedido', '—')
            fecha_val = getattr(pedido, 'fecha', None)
            estado_envio_label = dict(Pedido.ESTADO_ENVIO_CHOICES).get(getattr(pedido, 'estado_envio', None), getattr(pedido, 'estado_envio', '—'))
            estado_pago_label = dict(Pedido.ESTADO_PAGO_CHOICES).get(getattr(pedido, 'estado_pago', None), getattr(pedido, 'estado_pago', '—'))
            metodo_pago_label = pedido.get_metodo_pago_display() if hasattr(pedido, 'get_metodo_pago_display') else '—'
            total_val = getattr(pedido, 'total', 0)
            direccion = getattr(pedido, 'direccion_entrega', '—')
            cliente_nombre = getattr(pedido.id_cliente, 'nombre_completo', '—') if getattr(pedido, 'id_cliente', None) else '—'
            telefono_contacto = getattr(pedido, 'telefono_contacto', '—') if hasattr(pedido, 'telefono_contacto') else '—'
            detalles_obj = getattr(pedido, 'detalles', None)

        # ID
        ws.cell(row=row, column=col, value=id_val).border = border
        col += 1

        # Fecha
        fecha_str = fecha_val.strftime('%d/%m/%Y') if fecha_val and hasattr(fecha_val, 'strftime') else (str(fecha_val) if fecha_val else '—')
        ws.cell(row=row, column=col, value=fecha_str).border = border
        col += 1

        # Estado Envío
        ws.cell(row=row, column=col, value=estado_envio_label).border = border
        col += 1

        # Estado Pago
        ws.cell(row=row, column=col, value=estado_pago_label).border = border
        col += 1

        # Método
        ws.cell(row=row, column=col, value=metodo_pago_label).border = border
        col += 1

        # Total
        try:
            total_decimal = Decimal(str(total_val)) if total_val is not None else Decimal('0.00')
        except Exception:
            total_decimal = Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total_decimal))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total_decimal

        # Dirección
        ws.cell(row=row, column=col, value=direccion or '—').border = border
        col += 1

        # Cliente y Teléfono
        if incluir_cliente:
            ws.cell(row=row, column=col, value=cliente_nombre or '—').border = border
            col += 1

            ws.cell(row=row, column=col, value=telefono_contacto or '—').border = border
            col += 1

        # Productos
        if incluir_productos:
            productos_text = '—'
            # Intentar extraer desde el objeto si existe
            try:
                if detalles_obj is not None:
                    # detalles_obj puede ser un RelatedManager o lista
                    detalles = detalles_obj.all() if hasattr(detalles_obj, 'all') else detalles_obj
                    productos_text = ", ".join([f"{d.producto.nombre} (x{d.cantidad})" for d in detalles]) if detalles else '—'
                else:
                    productos_text = pedido.get('productos_text') if isinstance(pedido, dict) and pedido.get('productos_text') else '—'
            except Exception:
                productos_text = '—'

            ws.cell(row=row, column=col, value=productos_text).border = border
            col += 1

        row += 1

    # Ajustar anchos de columnas
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL PEDIDOS:").font = Font(bold=True)
    # conteo seguro
    try:
        total_count = pedidos.count() if hasattr(pedidos, 'count') else len(pedidos)
    except Exception:
        total_count = len(pedidos) if isinstance(pedidos, (list, tuple)) else '—'
    ws.cell(row=summary_row, column=2, value=total_count)

    ws.cell(row=summary_row + 1, column=1, value="TOTAL MONTO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=pedidos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_pagos_excel(pagos, incluir_venta, incluir_cliente, filtros):
    """Exporta pagos a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pagos"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:H1')
    ws['A1'] = 'REPORTE DE PAGOS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:H{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:H{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Estado', 'Método', 'Monto', 'Referencia']

    if incluir_venta:
        headers.append('ID Venta')
    if incluir_cliente:
        headers.append('Cliente')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for pago in pagos:
        col = 1

        ws.cell(row=row, column=col, value=pago.id_pago).border = border
        col += 1

        ws.cell(row=row, column=col,
                value=pago.fecha_pago.strftime('%d/%m/%Y') if pago.fecha_pago else "—").border = border
        col += 1

        ws.cell(row=row, column=col, value=pago.get_estado_display()).border = border
        col += 1

        ws.cell(row=row, column=col, value=pago.get_metodo_pago_display()).border = border
        col += 1

        monto = Decimal(str(pago.monto_total)) if pago.monto_total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(monto))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += monto

        ws.cell(row=row, column=col, value=pago.referencia_pago or "—").border = border
        col += 1

        if incluir_venta:
            ws.cell(row=row, column=col, value=pago.venta.id_venta if pago.venta else "—").border = border
            col += 1

        if incluir_cliente:
            cliente = pago.cliente.nombre_completo if pago.cliente else "—"
            ws.cell(row=row, column=col, value=cliente).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL PAGOS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=pagos.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL RECAUDADO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=pagos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_productos_excel(productos, incluir_categoria, incluir_marca, filtros):
    """Exporta productos a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Productos"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:G1')
    ws['A1'] = 'REPORTE DE PRODUCTOS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:G{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:G{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Nombre', 'Precio', 'Stock', 'Estado']

    if incluir_categoria:
        headers.append('Categoría')
    if incluir_marca:
        headers.append('Marca')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1

    for producto in productos:
        col = 1

        ws.cell(row=row, column=col, value=producto.id_producto).border = border
        col += 1

        ws.cell(row=row, column=col, value=producto.nombre).border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(producto.precio))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        ws.cell(row=row, column=col, value=producto.cantidades).border = border
        col += 1

        ws.cell(row=row, column=col, value=producto.get_estado_display()).border = border
        col += 1

        if incluir_categoria:
            categoria = producto.categoria.nombre if producto.categoria else "—"
            ws.cell(row=row, column=col, value=categoria).border = border
            col += 1

        if incluir_marca:
            marca = producto.marca.nombre if producto.marca else "—"
            ws.cell(row=row, column=col, value=marca).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL PRODUCTOS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=productos.count())

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=productos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_compras_excel(compras, incluir_producto, incluir_proveedor, filtros):
    """Exporta compras a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Compras"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:H1')
    ws['A1'] = 'REPORTE DE COMPRAS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:H{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:H{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Estado', 'Cantidad', 'Precio Unit.', 'Total']

    if incluir_producto:
        headers.append('Producto')
    if incluir_proveedor:
        headers.append('Proveedor')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for compra in compras:
        col = 1

        ws.cell(row=row, column=col, value=compra.id_compra).border = border
        col += 1

        ws.cell(row=row, column=col, value=compra.fecha_compra.strftime('%d/%m/%Y')).border = border
        col += 1

        ws.cell(row=row, column=col, value=compra.get_estado_display()).border = border
        col += 1

        ws.cell(row=row, column=col, value=compra.cantidad).border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(compra.precio_unitario))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        total = Decimal(str(compra.total)) if compra.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        if incluir_producto:
            producto = compra.producto.nombre if compra.producto else "—"
            ws.cell(row=row, column=col, value=producto).border = border
            col += 1

        if incluir_proveedor:
            proveedor = compra.proveedor.nombre_Empresa if compra.proveedor else "—"
            ws.cell(row=row, column=col, value=proveedor).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL COMPRAS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=compras.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL INVERTIDO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=compras_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_facturas_excel(facturas, incluir_venta, filtros):
    """Exporta facturas a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Facturas"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:G1')
    ws['A1'] = 'REPORTE DE FACTURAS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:G{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:G{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['Número', 'Fecha', 'Cliente', 'Subtotal', 'Impuesto', 'Total']

    if incluir_venta:
        headers.append('ID Venta')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for factura in facturas:
        col = 1

        ws.cell(row=row, column=col, value=factura.numero_factura).border = border
        col += 1

        ws.cell(row=row, column=col, value=factura.fecha_emision.strftime('%d/%m/%Y %H:%M')).border = border
        col += 1

        ws.cell(row=row, column=col, value=factura.nombre_cliente).border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(factura.subtotal))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(factura.impuesto))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        total = Decimal(str(factura.total)) if factura.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        if incluir_venta:
            ws.cell(row=row, column=col, value=factura.venta.id_venta if factura.venta else "—").border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL FACTURAS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=facturas.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL FACTURADO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=facturas_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


# ==================== IMPORTS PARA RESPALDO ====================
from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpResponse
from django.shortcuts import render
from django.db.models import Sum, F, Q
from decimal import Decimal
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime, timedelta
from django.utils import timezone

# IMPORTS PARA PDF
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER

from apl_euphoria.models import (
    Venta, Pedido, PagoNuevo, Producto, Compra, Factura,
    Vendedor, Cliente, Proveedor, CategoriaProducto, MarcaCosmetico,
    EstadoPago, metodoPago
)


# ==================== VISTA INDEX ====================

@login_required
@permission_required('apl_euphoria.view_administrador', raise_exception=True)
def respaldo_index(request):
    """Vista principal del módulo de Respaldo y Reportes"""

    # ✅ CORREGIDO: Contar solo pedidos activos
    total_pedidos_locales = Pedido.objects.filter(activo=True).count()
    total_pedidos_web = 0

    # Intentar obtener pedidos del carrito si existe la app
    try:
        from django.apps import apps
        if apps.is_installed('carrito'):
            PedidoCarrito = apps.get_model('carrito', 'PedidoCarrito')
            # Si tu modelo PedidoCarrito también tiene campo 'activo', úsalo
            total_pedidos_web = PedidoCarrito.objects.count()
    except:
        pass

    stats = {
        'total_ventas': Venta.objects.count(),
        'total_pedidos': total_pedidos_locales + total_pedidos_web,  # ✅ Suma de ambos
        'total_pagos': PagoNuevo.objects.count(),
        'total_productos': Producto.objects.count(),
        'total_compras': Compra.objects.count(),
        'total_facturas': Factura.objects.filter(estado='completada').count(),
    }

    context = {'stats': stats}
    return render(request, 'respaldo/respaldo_index.html', context)


# ==================== PAGOS ====================

@login_required
@permission_required('apl_euphoria.view_pagonuevo', raise_exception=True)
def respaldo_pagos(request):
    """Vista para exportar pagos con filtros personalizados - CORREGIDO"""

    pagos = PagoNuevo.objects.all().select_related('venta', 'cliente')

    filtros_aplicados = {}

    # Filtro por estado
    estado = request.GET.get('estado')
    if estado:
        pagos = pagos.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(EstadoPago.choices).get(estado)

    # Filtro por método de pago
    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago:
        pagos = pagos.filter(metodo_pago=metodo_pago)
        filtros_aplicados['Método'] = dict(metodoPago.choices).get(metodo_pago)

    # Filtro por fecha - MÉTODO CORRECTO
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_dt = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            pagos = pagos.filter(fecha_pago__gte=fecha_inicio_dt)
            filtros_aplicados['Desde'] = fecha_inicio_dt.strftime('%d/%m/%Y')
        except:
            pass

    if fecha_fin:
        try:
            fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            pagos = pagos.filter(fecha_pago__lte=fecha_fin_dt)
            filtros_aplicados['Hasta'] = fecha_fin_dt.strftime('%d/%m/%Y')
        except:
            pass

    pagos = pagos.order_by('-fecha_creacion')
    vista_previa = pagos[:10]
    total_registros = pagos.count()

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_venta = request.GET.get('incluir_venta') == 'on'
        incluir_cliente = request.GET.get('incluir_cliente') == 'on'

        if formato == 'excel':
            return exportar_pagos_excel(pagos, incluir_venta, incluir_cliente, filtros_aplicados)
        elif formato == 'pdf':
            return exportar_pagos_pdf(pagos, incluir_venta, incluir_cliente, filtros_aplicados)

    context = {
        'pagos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'estados': EstadoPago.choices,
        'metodos_pago': metodoPago.choices,
    }

    return render(request, 'respaldo/respaldo_pagos.html', context)


# ==================== PRODUCTOS ====================

@login_required
@permission_required('apl_euphoria.view_producto', raise_exception=True)
def respaldo_productos(request):
    """Vista para exportar productos con filtros personalizados"""

    productos = Producto.objects.all().select_related('categoria', 'marca')

    filtros_aplicados = {}

    estado = request.GET.get('estado')
    if estado:
        productos = productos.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(Producto.ESTADO_CHOICES).get(estado)

    categoria_id = request.GET.get('categoria')
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
        try:
            categoria = CategoriaProducto.objects.get(id_categoria=categoria_id)
            filtros_aplicados['Categoría'] = categoria.nombre
        except:
            pass

    marca_id = request.GET.get('marca')
    if marca_id:
        productos = productos.filter(marca_id=marca_id)
        try:
            marca = MarcaCosmetico.objects.get(id_marca=marca_id)
            filtros_aplicados['Marca'] = marca.nombre
        except:
            pass

    stock = request.GET.get('stock')
    if stock == 'sin_stock':
        productos = productos.filter(cantidades=0)
        filtros_aplicados['Stock'] = 'Sin stock'
    elif stock == 'bajo_stock':
        productos = productos.filter(cantidades__lte=10, cantidades__gt=0)
        filtros_aplicados['Stock'] = 'Bajo stock'
    elif stock == 'con_stock':
        productos = productos.filter(cantidades__gt=10)
        filtros_aplicados['Stock'] = 'Con stock'

    productos = productos.order_by('nombre')
    vista_previa = productos[:10]
    total_registros = productos.count()

    categorias = CategoriaProducto.objects.all().order_by('nombre')
    marcas = MarcaCosmetico.objects.all().order_by('nombre')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_categoria = request.GET.get('incluir_categoria') == 'on'
        incluir_marca = request.GET.get('incluir_marca') == 'on'

        if formato == 'excel':
            return exportar_productos_excel(productos, incluir_categoria, incluir_marca, filtros_aplicados)
        elif formato == 'pdf':
            return HttpResponse("PDF en desarrollo", content_type="text/plain")

    context = {
        'productos': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'categorias': categorias,
        'marcas': marcas,
        'estados': Producto.ESTADO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_productos.html', context)


# ==================== COMPRAS ====================

@login_required
@permission_required('apl_euphoria.view_compra', raise_exception=True)
def respaldo_compras(request):
    """Vista para exportar compras con filtros personalizados"""

    compras = Compra.objects.all().select_related('proveedor', 'producto', 'administrador')

    filtros_aplicados = {}

    estado = request.GET.get('estado')
    if estado:
        compras = compras.filter(estado=estado)
        filtros_aplicados['Estado'] = dict(Compra.ESTADO_CHOICES).get(estado)

    proveedor_id = request.GET.get('proveedor')
    if proveedor_id:
        compras = compras.filter(proveedor_id=proveedor_id)
        try:
            proveedor = Proveedor.objects.get(id_proveedor=proveedor_id)
            filtros_aplicados['Proveedor'] = proveedor.nombre_Empresa
        except:
            pass

    metodo_pago = request.GET.get('metodo_pago')
    if metodo_pago:
        compras = compras.filter(metodo_pago=metodo_pago)
        filtros_aplicados['Método'] = dict(Compra.METODO_PAGO_CHOICES).get(metodo_pago)

    # Filtro por fecha - CORREGIDO ✅
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            compras = compras.filter(fecha__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            compras = compras.filter(fecha__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
        except ValueError:
            pass

    compras = compras.order_by('-fecha_compra')
    vista_previa = compras[:10]
    total_registros = compras.count()

    proveedores = Proveedor.objects.all().order_by('nombre_Empresa')

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_producto = request.GET.get('incluir_producto') == 'on'
        incluir_proveedor = request.GET.get('incluir_proveedor') == 'on'

        if formato == 'excel':
            return exportar_compras_excel(compras, incluir_producto, incluir_proveedor, filtros_aplicados)
        elif formato == 'pdf':
            return HttpResponse("PDF en desarrollo", content_type="text/plain")

    context = {
        'compras': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
        'proveedores': proveedores,
        'estados': Compra.ESTADO_CHOICES,
        'metodos_pago': Compra.METODO_PAGO_CHOICES,
    }

    return render(request, 'respaldo/respaldo_compras.html', context)


# ==================== FACTURAS ====================

from django.utils import timezone
from datetime import datetime


@login_required
@permission_required('apl_euphoria.view_factura', raise_exception=True)
def respaldo_facturas(request):
    """Vista para exportar facturas - SOLO COMPLETADAS - COPIADO DE LISTAR FACTURAS"""

    print("\n" + "=" * 80)
    print("🔍 DEPURACIÓN - RESPALDO FACTURAS")
    print("=" * 80)
    print(f"📋 Parámetros GET: {dict(request.GET)}")

    # ✅ Solo facturas completadas
    facturas = Factura.objects.filter(estado='completada').select_related('venta')
    print(f"📊 Facturas iniciales: {facturas.count()}")

    filtros_aplicados = {}

    # === FILTRO POR FECHAS - COPIADO EXACTO DE views/facturas/views.py ===
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')

    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d')
            fecha_inicio_obj = timezone.make_aware(fecha_inicio_obj)
            facturas = facturas.filter(fecha_emision__gte=fecha_inicio_obj)
            filtros_aplicados['Desde'] = fecha_inicio_obj.strftime('%d/%m/%Y')
            print(f"✅ Filtro inicio: {fecha_inicio_obj} → {facturas.count()} facturas")
        except (ValueError, TypeError) as e:
            print(f"❌ Error fecha_inicio: {e}")

    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d')
            fecha_fin_obj = fecha_fin_obj.replace(hour=23, minute=59, second=59)
            fecha_fin_obj = timezone.make_aware(fecha_fin_obj)
            facturas = facturas.filter(fecha_emision__lte=fecha_fin_obj)
            filtros_aplicados['Hasta'] = fecha_fin_obj.strftime('%d/%m/%Y')
            print(f"✅ Filtro fin: {fecha_fin_obj} → {facturas.count()} facturas")
        except (ValueError, TypeError) as e:
            print(f"❌ Error fecha_fin: {e}")

    print(f"📊 TOTAL FINAL: {facturas.count()} facturas")
    print(f"🔍 Filtros: {filtros_aplicados}")
    print("=" * 80 + "\n")

    facturas = facturas.order_by('-fecha_emision')
    vista_previa = facturas[:10]
    total_registros = facturas.count()

    print(f"📄 Enviando al template: {len(vista_previa)} facturas")
    if vista_previa:
        for f in vista_previa:
            print(f"   - {f.numero_factura} | {f.fecha_emision.date()} | {f.nombre_cliente}")

    # Exportar
    if 'export' in request.GET:
        formato = request.GET.get('formato', 'excel')
        incluir_venta = request.GET.get('incluir_venta') == 'on'

        if formato == 'excel':
            return exportar_facturas_excel(facturas, incluir_venta, filtros_aplicados)
        elif formato == 'pdf':
            return exportar_facturas_pdf(facturas, incluir_venta, filtros_aplicados)

    context = {
        'facturas': vista_previa,
        'total_registros': total_registros,
        'filtros_aplicados': filtros_aplicados,
    }

    return render(request, 'respaldo/respaldo_facturas.html', context)


# ==================== FUNCIONES DE EXPORTACIÓN EXCEL ====================

def exportar_ventas_excel(ventas, incluir_productos, incluir_cliente, incluir_vendedor, filtros):
    """Exporta ventas a Excel - CORREGIDO"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Ventas"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    ws.merge_cells('A1:J1')
    ws['A1'] = 'REPORTE DE VENTAS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:J{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:J{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Tipo', 'Estado', 'Método', 'Total']

    if incluir_vendedor:
        headers.append('Vendedor')
    if incluir_cliente:
        headers.extend(['Cliente', 'Email'])
    if incluir_productos:
        headers.append('Productos')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for venta in ventas:
        col = 1

        ws.cell(row=row, column=col, value=venta.id_venta).border = border
        col += 1

        ws.cell(row=row, column=col, value=venta.fecha.strftime('%d/%m/%Y')).border = border
        col += 1

        tipo = "Pedido Web" if venta.id_pedido_web else "Presencial"
        ws.cell(row=row, column=col, value=tipo).border = border
        col += 1

        ws.cell(row=row, column=col, value=venta.get_estado_pago_display()).border = border
        col += 1

        metodo = venta.get_metodo_pago_display() if venta.metodo_pago else "—"
        ws.cell(row=row, column=col, value=metodo).border = border
        col += 1

        total = Decimal(str(venta.total)) if venta.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        if incluir_vendedor:
            if venta.id_pedido_web:
                vendedor = "Venta Web"
            else:
                vendedor = venta.id_vendedor.nombre_completo if venta.id_vendedor else "Sin vendedor"
            ws.cell(row=row, column=col, value=vendedor).border = border
            col += 1

        if incluir_cliente:
            cliente = venta.id_cliente.nombre_completo if venta.id_cliente else "Cliente Ocasional"
            ws.cell(row=row, column=col, value=cliente).border = border
            col += 1

            email = venta.id_cliente.user.email if venta.id_cliente and venta.id_cliente.user else "—"
            ws.cell(row=row, column=col, value=email).border = border
            col += 1

        if incluir_productos:
            productos = venta.detalles.all()
            productos_text = ", ".join([f"{d.producto.nombre} (x{d.cantidad})" for d in productos])
            ws.cell(row=row, column=col, value=productos_text).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL VENTAS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=ventas.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL RECAUDADO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=ventas_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_pedidos_excel(pedidos, incluir_productos, incluir_cliente, filtros):
    """Exporta pedidos a Excel (compatible con queryset o lista de dicts)"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pedidos"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:J1')
    ws['A1'] = 'REPORTE DE PEDIDOS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:J{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:J{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Estado Envío', 'Estado Pago', 'Método', 'Total', 'Dirección']

    if incluir_cliente:
        headers.extend(['Cliente', 'Teléfono'])
    if incluir_productos:
        headers.append('Productos')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    # Helper para saber si recibimos una lista de dicts
    recibe_dicts = isinstance(pedidos, (list, tuple))

    for pedido in pedidos:
        col = 1

        # Normalizar acceso: si es dict, extraer valores; si es objeto, usar atributos
        if isinstance(pedido, dict):
            obj = pedido.get('objeto')
            id_val = pedido.get('id') or (getattr(obj, 'id_pedido', '—') if obj else '—')
            fecha_val = pedido.get('fecha') or (getattr(obj, 'fecha', None) if obj else None)
            # Estado envío y pago: tratar de mapear al label
            estado_envio_raw = pedido.get('estado_envio')
            estado_envio_label = dict(Pedido.ESTADO_ENVIO_CHOICES).get(estado_envio_raw, estado_envio_raw or '—')
            estado_pago_raw = pedido.get('estado_pago')
            estado_pago_label = dict(Pedido.ESTADO_PAGO_CHOICES).get(estado_pago_raw, estado_pago_raw or '—')
            metodo_pago_label = pedido.get('metodo_pago_display') or (obj.get_metodo_pago_display() if obj and hasattr(obj, 'get_metodo_pago_display') else '—')
            total_val = pedido.get('total') if pedido.get('total') is not None else (getattr(obj, 'total', 0) if obj else 0)
            direccion = pedido.get('direccion_entrega') or (getattr(obj, 'direccion_entrega', '—') if obj else '—')
            cliente_nombre = pedido.get('cliente_nombre') or (getattr(obj, 'id_cliente', None) and getattr(obj.id_cliente, 'nombre_completo', '—'))
            telefono_contacto = pedido.get('telefono_contacto') or (getattr(obj, 'telefono_contacto', '—') if obj else '—')
            detalles_obj = getattr(obj, 'detalles', None) if obj else None
        else:
            obj = pedido
            id_val = getattr(pedido, 'id_pedido', '—')
            fecha_val = getattr(pedido, 'fecha', None)
            estado_envio_label = dict(Pedido.ESTADO_ENVIO_CHOICES).get(getattr(pedido, 'estado_envio', None), getattr(pedido, 'estado_envio', '—'))
            estado_pago_label = dict(Pedido.ESTADO_PAGO_CHOICES).get(getattr(pedido, 'estado_pago', None), getattr(pedido, 'estado_pago', '—'))
            metodo_pago_label = pedido.get_metodo_pago_display() if hasattr(pedido, 'get_metodo_pago_display') else '—'
            total_val = getattr(pedido, 'total', 0)
            direccion = getattr(pedido, 'direccion_entrega', '—')
            cliente_nombre = getattr(pedido.id_cliente, 'nombre_completo', '—') if getattr(pedido, 'id_cliente', None) else '—'
            telefono_contacto = getattr(pedido, 'telefono_contacto', '—') if hasattr(pedido, 'telefono_contacto') else '—'
            detalles_obj = getattr(pedido, 'detalles', None)

        # ID
        ws.cell(row=row, column=col, value=id_val).border = border
        col += 1

        # Fecha
        fecha_str = fecha_val.strftime('%d/%m/%Y') if fecha_val and hasattr(fecha_val, 'strftime') else (str(fecha_val) if fecha_val else '—')
        ws.cell(row=row, column=col, value=fecha_str).border = border
        col += 1

        # Estado Envío
        ws.cell(row=row, column=col, value=estado_envio_label).border = border
        col += 1

        # Estado Pago
        ws.cell(row=row, column=col, value=estado_pago_label).border = border
        col += 1

        # Método
        ws.cell(row=row, column=col, value=metodo_pago_label).border = border
        col += 1

        # Total
        try:
            total_decimal = Decimal(str(total_val)) if total_val is not None else Decimal('0.00')
        except Exception:
            total_decimal = Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total_decimal))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total_decimal

        # Dirección
        ws.cell(row=row, column=col, value=direccion or '—').border = border
        col += 1

        # Cliente y Teléfono
        if incluir_cliente:
            ws.cell(row=row, column=col, value=cliente_nombre or '—').border = border
            col += 1

            ws.cell(row=row, column=col, value=telefono_contacto or '—').border = border
            col += 1

        # Productos
        if incluir_productos:
            productos_text = '—'
            # Intentar extraer desde el objeto si existe
            try:
                if detalles_obj is not None:
                    # detalles_obj puede ser un RelatedManager o lista
                    detalles = detalles_obj.all() if hasattr(detalles_obj, 'all') else detalles_obj
                    productos_text = ", ".join([f"{d.producto.nombre} (x{d.cantidad})" for d in detalles]) if detalles else '—'
                else:
                    productos_text = pedido.get('productos_text') if isinstance(pedido, dict) and pedido.get('productos_text') else '—'
            except Exception:
                productos_text = '—'

            ws.cell(row=row, column=col, value=productos_text).border = border
            col += 1

        row += 1

    # Ajustar anchos de columnas
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL PEDIDOS:").font = Font(bold=True)
    # conteo seguro
    try:
        total_count = pedidos.count() if hasattr(pedidos, 'count') else len(pedidos)
    except Exception:
        total_count = len(pedidos) if isinstance(pedidos, (list, tuple)) else '—'
    ws.cell(row=summary_row, column=2, value=total_count)

    ws.cell(row=summary_row + 1, column=1, value="TOTAL MONTO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=pedidos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_pagos_excel(pagos, incluir_venta, incluir_cliente, filtros):
    """Exporta pagos a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pagos"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:H1')
    ws['A1'] = 'REPORTE DE PAGOS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:H{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:H{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Estado', 'Método', 'Monto', 'Referencia']

    if incluir_venta:
        headers.append('ID Venta')
    if incluir_cliente:
        headers.append('Cliente')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for pago in pagos:
        col = 1

        ws.cell(row=row, column=col, value=pago.id_pago).border = border
        col += 1

        ws.cell(row=row, column=col,
                value=pago.fecha_pago.strftime('%d/%m/%Y') if pago.fecha_pago else "—").border = border
        col += 1

        ws.cell(row=row, column=col, value=pago.get_estado_display()).border = border
        col += 1

        ws.cell(row=row, column=col, value=pago.get_metodo_pago_display()).border = border
        col += 1

        monto = Decimal(str(pago.monto_total)) if pago.monto_total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(monto))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += monto

        ws.cell(row=row, column=col, value=pago.referencia_pago or "—").border = border
        col += 1

        if incluir_venta:
            ws.cell(row=row, column=col, value=pago.venta.id_venta if pago.venta else "—").border = border
            col += 1

        if incluir_cliente:
            cliente = pago.cliente.nombre_completo if pago.cliente else "—"
            ws.cell(row=row, column=col, value=cliente).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL PAGOS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=pagos.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL RECAUDADO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=pagos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_productos_excel(productos, incluir_categoria, incluir_marca, filtros):
    """Exporta productos a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Productos"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:G1')
    ws['A1'] = 'REPORTE DE PRODUCTOS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:G{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:G{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Nombre', 'Precio', 'Stock', 'Estado']

    if incluir_categoria:
        headers.append('Categoría')
    if incluir_marca:
        headers.append('Marca')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1

    for producto in productos:
        col = 1

        ws.cell(row=row, column=col, value=producto.id_producto).border = border
        col += 1

        ws.cell(row=row, column=col, value=producto.nombre).border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(producto.precio))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        ws.cell(row=row, column=col, value=producto.cantidades).border = border
        col += 1

        ws.cell(row=row, column=col, value=producto.get_estado_display()).border = border
        col += 1

        if incluir_categoria:
            categoria = producto.categoria.nombre if producto.categoria else "—"
            ws.cell(row=row, column=col, value=categoria).border = border
            col += 1

        if incluir_marca:
            marca = producto.marca.nombre if producto.marca else "—"
            ws.cell(row=row, column=col, value=marca).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL PRODUCTOS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=productos.count())

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=productos_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_compras_excel(compras, incluir_producto, incluir_proveedor, filtros):
    """Exporta compras a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Compras"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:H1')
    ws['A1'] = 'REPORTE DE COMPRAS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:H{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:H{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['ID', 'Fecha', 'Estado', 'Cantidad', 'Precio Unit.', 'Total']

    if incluir_producto:
        headers.append('Producto')
    if incluir_proveedor:
        headers.append('Proveedor')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for compra in compras:
        col = 1

        ws.cell(row=row, column=col, value=compra.id_compra).border = border
        col += 1

        ws.cell(row=row, column=col, value=compra.fecha_compra.strftime('%d/%m/%Y')).border = border
        col += 1

        ws.cell(row=row, column=col, value=compra.get_estado_display()).border = border
        col += 1

        ws.cell(row=row, column=col, value=compra.cantidad).border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(compra.precio_unitario))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        total = Decimal(str(compra.total)) if compra.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        if incluir_producto:
            producto = compra.producto.nombre if compra.producto else "—"
            ws.cell(row=row, column=col, value=producto).border = border
            col += 1

        if incluir_proveedor:
            proveedor = compra.proveedor.nombre_Empresa if compra.proveedor else "—"
            ws.cell(row=row, column=col, value=proveedor).border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL COMPRAS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=compras.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL INVERTIDO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=compras_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


def exportar_facturas_excel(facturas, incluir_venta, filtros):
    """Exporta facturas a Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Facturas"

    header_fill = PatternFill(start_color="6B4FA3", end_color="6B4FA3", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'),
                    bottom=Side(style='thin'))

    ws.merge_cells('A1:G1')
    ws['A1'] = 'REPORTE DE FACTURAS - EUPHORIA'
    ws['A1'].font = Font(bold=True, size=14, color="6B4FA3")
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

    row = 3

    if filtros:
        ws.merge_cells(f'A{row}:G{row}')
        filtros_text = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        ws[f'A{row}'] = f'Filtros: {filtros_text}'
        ws[f'A{row}'].font = Font(italic=True, size=9)
        row += 1

    ws.merge_cells(f'A{row}:G{row}')
    ws[f'A{row}'] = f'Generado: {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    ws[f'A{row}'].font = Font(italic=True, size=9)
    row += 2

    headers = ['Número', 'Fecha', 'Cliente', 'Subtotal', 'Impuesto', 'Total']

    if incluir_venta:
        headers.append('ID Venta')

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center', vertical='center')

    row += 1
    total_general = Decimal('0.00')

    for factura in facturas:
        col = 1

        ws.cell(row=row, column=col, value=factura.numero_factura).border = border
        col += 1

        ws.cell(row=row, column=col, value=factura.fecha_emision.strftime('%d/%m/%Y %H:%M')).border = border
        col += 1

        ws.cell(row=row, column=col, value=factura.nombre_cliente).border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(factura.subtotal))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        cell = ws.cell(row=row, column=col, value=float(factura.impuesto))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1

        total = Decimal(str(factura.total)) if factura.total else Decimal('0.00')
        cell = ws.cell(row=row, column=col, value=float(total))
        cell.number_format = '$#,##0.00'
        cell.border = border
        col += 1
        total_general += total

        if incluir_venta:
            ws.cell(row=row, column=col, value=factura.venta.id_venta if factura.venta else "—").border = border
            col += 1

        row += 1

    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    summary_row = row + 1
    ws.cell(row=summary_row, column=1, value="TOTAL FACTURAS:").font = Font(bold=True)
    ws.cell(row=summary_row, column=2, value=facturas.count())

    ws.cell(row=summary_row + 1, column=1, value="TOTAL FACTURADO:").font = Font(bold=True)
    ws.cell(row=summary_row + 1, column=2, value=float(total_general))
    ws.cell(row=summary_row + 1, column=2).number_format = '$#,##0.00'

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename=facturas_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    wb.save(response)
    return response


# ==================== FUNCIONES PDF (LAS QUE TE FALTAN) ====================

def exportar_ventas_pdf(ventas, incluir_productos, incluir_cliente, incluir_vendedor, filtros):
    """Exporta ventas a PDF"""

    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=ventas_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()

    # Título
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, spaceAfter=10, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE VENTAS - EUPHORIA", title_style))

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle('Subtitle', fontSize=11, textColor=colors.HexColor('#555555'), alignment=TA_CENTER,
                                    spaceAfter=20)
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    # Filtros
    if filtros:
        filtros_texto = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        filtros_style = ParagraphStyle('Filtros', parent=styles['Normal'], fontSize=10,
                                       textColor=colors.HexColor('#666666'), alignment=TA_CENTER, spaceAfter=15)
        elements.append(Paragraph(f"<b>Filtros aplicados:</b> {filtros_texto}", filtros_style))

    elements.append(Spacer(1, 0.2 * inch))

    # Tabla
    if ventas.count() > 0:
        headers = ['ID', 'FECHA', 'TIPO', 'ESTADO', 'TOTAL']
        if incluir_vendedor:
            headers.append('VENDEDOR')
        if incluir_cliente:
            headers.append('CLIENTE')

        data = [headers]
        total_recaudado = Decimal('0.00')

        for venta in ventas:
            try:
                row = []
                row.append(str(venta.id_venta)[:10])
                row.append(venta.fecha.strftime("%d/%m/%Y") if venta.fecha else "—")
                row.append("Web" if venta.id_pedido_web else "Presencial")

                estado_map = {'PA': 'Pagado', 'PE': 'Pendiente', 'PC': 'Parcial', 'CA': 'Cancelado'}
                row.append(estado_map.get(venta.estado_pago or '', str(venta.estado_pago or '')[:12]))

                total = Decimal(str(venta.total)) if venta.total else Decimal('0.00')
                row.append(f"${total:,.2f}")
                total_recaudado += total

                if incluir_vendedor:
                    vendedor = "Venta Web" if venta.id_pedido_web else (
                        venta.id_vendedor.nombre_completo[:20] if venta.id_vendedor else "Sin vendedor")
                    row.append(vendedor)

                if incluir_cliente:
                    row.append(venta.id_cliente.nombre_completo[:20] if venta.id_cliente else "Ocasional")

                data.append(row)
            except Exception as e:
                print(f"Error con venta {venta.id_venta}: {e}")
                continue

        col_widths = [0.8 * inch, 1.2 * inch, 1.0 * inch, 1.0 * inch, 1.0 * inch]
        if incluir_vendedor:
            col_widths.append(1.2 * inch)
        if incluir_cliente:
            col_widths.append(1.2 * inch)

        table = Table(data, colWidths=col_widths, repeatRows=1)
        table_style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
            ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor("#8B4FA3")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FAF0FA'), colors.white]),
        ])
        table.setStyle(table_style)
        elements.append(table)

        # Resumen
        elements.append(Spacer(1, 0.4 * inch))
        summary_data = [
            ['RESUMEN DE VENTAS'],
            [f'Total de ventas: {ventas.count()}'],
            [f'Total recaudado: ${total_recaudado:,.2f}']
        ]
        summary_table = Table(summary_data, colWidths=[4.5 * inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ]))
        elements.append(summary_table)

    doc.build(elements)
    return response


def exportar_pedidos_pdf(pedidos, incluir_productos, incluir_cliente, filtros):
    """Exporta pedidos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=pedidos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE PEDIDOS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if pedidos.count() > 0:
        data = [['ID', 'FECHA', 'CLIENTE', 'ESTADO ENVÍO', 'ESTADO PAGO', 'TOTAL']]
        total_monto = Decimal('0.00')

        for pedido in pedidos:
            total = Decimal(str(pedido.total)) if pedido.total else Decimal('0.00')
            total_monto += total
            data.append([
                str(pedido.id_pedido),
                pedido.fecha.strftime("%d/%m/%Y") if pedido.fecha else "—",
                pedido.id_cliente.nombre_completo[:20] if pedido.id_cliente else "—",
                pedido.get_estado_envio_display() if hasattr(pedido, 'get_estado_envio_display') else "—",
                pedido.get_estado_pago_display() if hasattr(pedido, 'get_estado_pago_display') else "—",
                f"${total:,.2f}"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_pagos_pdf(pagos, incluir_venta, incluir_cliente, filtros):
    """Exporta pagos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=pagos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE PAGOS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if pagos.count() > 0:
        data = [['ID', 'FECHA', 'CLIENTE', 'MÉTODO', 'MONTO', 'ESTADO']]
        total_recaudado = Decimal('0.00')

        for pago in pagos:
            monto = Decimal(str(pago.monto_total)) if pago.monto_total else Decimal('0.00')
            total_recaudado += monto
            data.append([
                str(pago.id_pago),
                pago.fecha_pago.strftime("%d/%m/%Y") if pago.fecha_pago else "—",
                pago.cliente.nombre_completo[:20] if pago.cliente else "—",
                pago.get_metodo_pago_display() if hasattr(pago, 'get_metodo_pago_display') else "—",
                f"${monto:,.2f}",
                pago.get_estado_display() if hasattr(pago, 'get_estado_display') else "—"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_productos_pdf(productos, incluir_categoria, incluir_marca, filtros):
    """Exporta productos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=productos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE PRODUCTOS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if productos.count() > 0:
        data = [['ID', 'NOMBRE', 'PRECIO', 'STOCK', 'CATEGORÍA', 'MARCA', 'ESTADO']]

        for producto in productos:
            precio = Decimal(str(producto.precio)) if producto.precio else Decimal('0.00')
            data.append([
                str(producto.id_producto),
                producto.nombre[:25],
                f"${precio:,.2f}",
                str(producto.cantidades),
                producto.categoria.nombre[:15] if producto.categoria else "—",
                producto.marca.nombre[:15] if producto.marca else "—",
                "Activo" if producto.estado == 'A' else "Inactivo"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_compras_pdf(compras, incluir_producto, incluir_proveedor, filtros):
    """Exporta compras a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=compras_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE COMPRAS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if compras.count() > 0:
        data = [['ID', 'FECHA', 'PROVEEDOR', 'PRODUCTO', 'CANTIDAD', 'PRECIO UNIT.', 'TOTAL']]
        total_invertido = Decimal('0.00')

        for compra in compras:
            precio_unit = Decimal(str(compra.precio_unitario)) if compra.precio_unitario else Decimal('0.00')
            total = precio_unit * compra.cantidad
            total_invertido += total

            data.append([
                str(compra.id_compra),
                compra.fecha_compra.strftime("%d/%m/%Y") if compra.fecha_compra else "—",
                compra.proveedor.nombre_Empresa[:20] if compra.proveedor else "—",
                compra.producto.nombre[:20] if compra.producto else "—",
                str(compra.cantidad),
                f"${precio_unit:,.2f}",
                f"${total:,.2f}"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_facturas_pdf(facturas, incluir_venta, filtros):
    """Exporta facturas a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=facturas_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE FACTURAS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if facturas.count() > 0:
        data = [['NÚMERO', 'FECHA', 'CLIENTE', 'ESTADO', 'SUBTOTAL', 'TOTAL']]
        total_facturado = Decimal('0.00')

        for factura in facturas:
            subtotal = Decimal(str(factura.subtotal)) if factura.subtotal else Decimal('0.00')
            total = Decimal(str(factura.total)) if factura.total else Decimal('0.00')
            total_facturado += total

            data.append([
                factura.numero_factura,
                factura.fecha_emision.strftime("%d/%m/%Y") if factura.fecha_emision else "—",
                factura.nombre_cliente[:25] if factura.nombre_cliente else "—",
                "Completada",
                f"${subtotal:,.2f}",
                f"${total:,.2f}"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


# ==================== FUNCIÓN AUXILIAR ====================

def obtener_fecha_spanish_colombia():
    """Obtiene la fecha actual en español de Colombia"""
    meses = {
        1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
        5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
        9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre'
    }
    ahora = timezone.now()
    return f"{ahora.day} de {meses[ahora.month]} de {ahora.year}"


# ==================== FUNCIONES EXCEL (LAS QUE YA TIENES) ====================
# Aquí van tus funciones Excel que ya tienes funcionando
# exportar_ventas_excel, exportar_pedidos_excel, etc.


# ==================== FUNCIONES PDF (LAS QUE TE FALTAN) ====================

def exportar_ventas_pdf(ventas, incluir_productos, incluir_cliente, incluir_vendedor, filtros):
    """Exporta ventas a PDF"""

    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=ventas_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'

    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()

    # Título
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, spaceAfter=10, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE VENTAS - EUPHORIA", title_style))

    fecha = obtener_fecha_spanish_colombia()
    subtitle_style = ParagraphStyle('Subtitle', fontSize=11, textColor=colors.HexColor('#555555'), alignment=TA_CENTER,
                                    spaceAfter=20)
    elements.append(Paragraph(f"Reporte generado el {fecha}", subtitle_style))
    elements.append(Spacer(1, 0.2 * inch))

    # Filtros
    if filtros:
        filtros_texto = ' | '.join([f"{k}: {v}" for k, v in filtros.items()])
        filtros_style = ParagraphStyle('Filtros', parent=styles['Normal'], fontSize=10,
                                       textColor=colors.HexColor('#666666'), alignment=TA_CENTER, spaceAfter=15)
        elements.append(Paragraph(f"<b>Filtros aplicados:</b> {filtros_texto}", filtros_style))

    elements.append(Spacer(1, 0.2 * inch))

    # Tabla
    if ventas.count() > 0:
        headers = ['ID', 'FECHA', 'TIPO', 'ESTADO', 'TOTAL']
        if incluir_vendedor:
            headers.append('VENDEDOR')
        if incluir_cliente:
            headers.append('CLIENTE')

        data = [headers]
        total_recaudado = Decimal('0.00')

        for venta in ventas:
            try:
                row = []
                row.append(str(venta.id_venta)[:10])
                row.append(venta.fecha.strftime("%d/%m/%Y") if venta.fecha else "—")
                row.append("Web" if venta.id_pedido_web else "Presencial")

                estado_map = {'PA': 'Pagado', 'PE': 'Pendiente', 'PC': 'Parcial', 'CA': 'Cancelado'}
                row.append(estado_map.get(venta.estado_pago or '', str(venta.estado_pago or '')[:12]))

                total = Decimal(str(venta.total)) if venta.total else Decimal('0.00')
                row.append(f"${total:,.2f}")
                total_recaudado += total

                if incluir_vendedor:
                    vendedor = "Venta Web" if venta.id_pedido_web else (
                        venta.id_vendedor.nombre_completo[:20] if venta.id_vendedor else "Sin vendedor")
                    row.append(vendedor)

                if incluir_cliente:
                    row.append(venta.id_cliente.nombre_completo[:20] if venta.id_cliente else "Ocasional")

                data.append(row)
            except Exception as e:
                print(f"Error con venta {venta.id_venta}: {e}")
                continue

        col_widths = [0.8 * inch, 1.2 * inch, 1.0 * inch, 1.0 * inch, 1.0 * inch]
        if incluir_vendedor:
            col_widths.append(1.2 * inch)
        if incluir_cliente:
            col_widths.append(1.2 * inch)

        table = Table(data, colWidths=col_widths, repeatRows=1)
        table_style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
            ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor("#8B4FA3")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#FAF0FA'), colors.white]),
        ])
        table.setStyle(table_style)
        elements.append(table)

        # Resumen
        elements.append(Spacer(1, 0.4 * inch))
        summary_data = [
            ['RESUMEN DE VENTAS'],
            [f'Total de ventas: {ventas.count()}'],
            [f'Total recaudado: ${total_recaudado:,.2f}']
        ]
        summary_table = Table(summary_data, colWidths=[4.5 * inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ]))
        elements.append(summary_table)

    doc.build(elements)
    return response


def exportar_pedidos_pdf(pedidos, incluir_productos, incluir_cliente, filtros):
    """Exporta pedidos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=pedidos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE PEDIDOS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if pedidos.count() > 0:
        data = [['ID', 'FECHA', 'CLIENTE', 'ESTADO ENVÍO', 'ESTADO PAGO', 'TOTAL']]
        total_monto = Decimal('0.00')

        for pedido in pedidos:
            total = Decimal(str(pedido.total)) if pedido.total else Decimal('0.00')
            total_monto += total
            data.append([
                str(pedido.id_pedido),
                pedido.fecha.strftime("%d/%m/%Y") if pedido.fecha else "—",
                pedido.id_cliente.nombre_completo[:20] if pedido.id_cliente else "—",
                pedido.get_estado_envio_display() if hasattr(pedido, 'get_estado_envio_display') else "—",
                pedido.get_estado_pago_display() if hasattr(pedido, 'get_estado_pago_display') else "—",
                f"${total:,.2f}"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_pagos_pdf(pagos, incluir_venta, incluir_cliente, filtros):
    """Exporta pagos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=pagos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE PAGOS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if pagos.count() > 0:
        data = [['ID', 'FECHA', 'CLIENTE', 'MÉTODO', 'MONTO', 'ESTADO']]
        total_recaudado = Decimal('0.00')

        for pago in pagos:
            monto = Decimal(str(pago.monto_total)) if pago.monto_total else Decimal('0.00')
            total_recaudado += monto
            data.append([
                str(pago.id_pago),
                pago.fecha_pago.strftime("%d/%m/%Y") if pago.fecha_pago else "—",
                pago.cliente.nombre_completo[:20] if pago.cliente else "—",
                pago.get_metodo_pago_display() if hasattr(pago, 'get_metodo_pago_display') else "—",
                f"${monto:,.2f}",
                pago.get_estado_display() if hasattr(pago, 'get_estado_display') else "—"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_productos_pdf(productos, incluir_categoria, incluir_marca, filtros):
    """Exporta productos a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=productos_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE PRODUCTOS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if productos.count() > 0:
        data = [['ID', 'NOMBRE', 'PRECIO', 'STOCK', 'CATEGORÍA', 'MARCA', 'ESTADO']]

        for producto in productos:
            precio = Decimal(str(producto.precio)) if producto.precio else Decimal('0.00')
            data.append([
                str(producto.id_producto),
                producto.nombre[:25],
                f"${precio:,.2f}",
                str(producto.cantidades),
                producto.categoria.nombre[:15] if producto.categoria else "—",
                producto.marca.nombre[:15] if producto.marca else "—",
                "Activo" if producto.estado == 'A' else "Inactivo"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_compras_pdf(compras, incluir_producto, incluir_proveedor, filtros):
    """Exporta compras a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=compras_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE COMPRAS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if compras.count() > 0:
        data = [['ID', 'FECHA', 'PROVEEDOR', 'PRODUCTO', 'CANTIDAD', 'PRECIO UNIT.', 'TOTAL']]
        total_invertido = Decimal('0.00')

        for compra in compras:
            precio_unit = Decimal(str(compra.precio_unitario)) if compra.precio_unitario else Decimal('0.00')
            total = precio_unit * compra.cantidad
            total_invertido += total

            data.append([
                str(compra.id_compra),
                compra.fecha_compra.strftime("%d/%m/%Y") if compra.fecha_compra else "—",
                compra.proveedor.nombre_Empresa[:20] if compra.proveedor else "—",
                compra.producto.nombre[:20] if compra.producto else "—",
                str(compra.cantidad),
                f"${precio_unit:,.2f}",
                f"${total:,.2f}"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response


def exportar_facturas_pdf(facturas, incluir_venta, filtros):
    """Exporta facturas a PDF"""
    response = HttpResponse(content_type='application/pdf')
    response[
        'Content-Disposition'] = f'attachment; filename=facturas_euphoria_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
    doc = SimpleDocTemplate(response, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=40,
                            bottomMargin=30)

    elements = []
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=24, textColor=colors.HexColor('#8B4FA3'),
                                 alignment=TA_CENTER, fontName='Helvetica-Bold')
    elements.append(Paragraph("REPORTE DE FACTURAS - EUPHORIA", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    if facturas.count() > 0:
        data = [['NÚMERO', 'FECHA', 'CLIENTE', 'ESTADO', 'SUBTOTAL', 'TOTAL']]
        total_facturado = Decimal('0.00')

        for factura in facturas:
            subtotal = Decimal(str(factura.subtotal)) if factura.subtotal else Decimal('0.00')
            total = Decimal(str(factura.total)) if factura.total else Decimal('0.00')
            total_facturado += total

            data.append([
                factura.numero_factura,
                factura.fecha_emision.strftime("%d/%m/%Y") if factura.fecha_emision else "—",
                factura.nombre_cliente[:25] if factura.nombre_cliente else "—",
                "Completada",
                f"${subtotal:,.2f}",
                f"${total:,.2f}"
            ])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#8B4FA3")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)

    doc.build(elements)
    return response

