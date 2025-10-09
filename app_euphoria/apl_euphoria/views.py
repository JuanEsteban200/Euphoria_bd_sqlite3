
from django.db.models import Count, Sum
from django.utils import timezone
from django.db.models.functions import TruncMonth
from datetime import timedelta
from django.shortcuts import render
from django.http import HttpResponse
from apl_euphoria.models import *


# --- DASHBOARD ---
def dashboard(request):
    # Estado legible del pedido (solo si existe)
    estado_pedido_legible = None
    if 'ultimo_pedido' in locals() and ultimo_pedido:
        try:
            estado_pedido_legible = dict(Pedido.ESTADO_CHOICES).get(ultimo_pedido.estado, 'No disponible')
        except Exception:
            estado_pedido_legible = 'No disponible'

    # Estado legible del pago de la última venta (solo si existe)
    estado_pago_venta_legible = None
    if 'ultima_venta' in locals() and ultima_venta:
        try:
            pagos = ultima_venta.pagos.all()
            if pagos.exists():
                estado_pago_venta_legible = pagos.last().get_estado_display()
            else:
                estado_pago_venta_legible = 'Sin pagos registrados'
        except Exception:
            estado_pago_venta_legible = 'No disponible'

    # Contadores
    total_clientes = Cliente.objects.count()
    total_productos = Producto.objects.count()
    total_ventas = Venta.objects.count()
    total_pedidos = Pedido.objects.count()

    # Últimos registros
    ultimo_cliente = Cliente.objects.order_by('-id_cliente').first()
    ultimo_producto = Producto.objects.order_by('-id_producto').first()
    ultima_venta = Venta.objects.order_by('-id_venta').first()
    ultimo_pedido = Pedido.objects.order_by('-id_pedido').first()

    # Gráfica: Ventas por mes (últimos 6 meses) - MODIFICADO
    hoy = timezone.now().date()
    hace_6m = hoy - timedelta(days=180)
    ventas_por_mes = (
        Venta.objects.filter(fecha__gte=hace_6m)
        .annotate(mes=TruncMonth('fecha'))
        .values('mes')
        .annotate(
            total_ventas=Count('id_venta'),
            total_ganancias=Sum('total')  # Nueva: suma de los totales de ventas
        )
        .order_by('mes')
    )
    meses = [v['mes'].strftime('%b %Y') for v in ventas_por_mes]
    ventas_mes = [v['total_ventas'] for v in ventas_por_mes]
    ganancias_mes = [float(v['total_ganancias'] or 0) for v in ventas_por_mes]  # Nuevo array de ganancias

    # Gráfica: Productos por categoría
    productos_categoria = (
        Producto.objects.values('categoria__nombre')
        .annotate(total=Count('id_producto'))
        .order_by('categoria__nombre')
    )
    categorias = [c['categoria__nombre'] for c in productos_categoria]
    productos_cat = [c['total'] for c in productos_categoria]

    # Gráfica: Ventas por método de pago (últimos 6 meses)
    ventas_metodo = (
        Venta.objects.filter(fecha__gte=hace_6m)
        .values('metodo_pago')
        .annotate(total=Count('id_venta'))
        .order_by('metodo_pago')
    )
    metodos_pago = [v['metodo_pago'] or 'Sin método' for v in ventas_metodo]
    ventas_por_metodo = [v['total'] for v in ventas_metodo]

    # Estado de pago de la última venta
    estado_pago_venta = None
    if ultima_venta:
        pagos = ultima_venta.pagos.all()
        if pagos.exists():
            estado_pago_venta = pagos.last().get_estado_display()
        else:
            estado_pago_venta = 'Sin pagos registrados'

    # Estado de pago del último pedido (si tiene venta asociada)
    estado_pago_pedido = None
    if ultimo_pedido:
        venta_pedido = Venta.objects.filter(id_pedido=ultimo_pedido).first()
        if venta_pedido:
            pagos = venta_pedido.pagos.all()
            if pagos.exists():
                estado_pago_pedido = pagos.last().get_estado_display()
            else:
                estado_pago_pedido = 'Sin pagos registrados'
        else:
            estado_pago_pedido = 'No asociado a venta'

    # Productos más vendidos (por cantidad en DetalleVenta)
    productos_mas_vendidos = (
        DetalleVenta.objects.values('producto__nombre')
        .annotate(cantidad=models.Sum('cantidad'))
        .order_by('-cantidad')[:4]
    )

    context = {
        'total_clientes': total_clientes,
        'total_productos': total_productos,
        'total_ventas': total_ventas,
        'total_pedidos': total_pedidos,
        'ultimo_cliente': ultimo_cliente,
        'ultimo_producto': ultimo_producto,
        'ultima_venta': ultima_venta,
        'ultimo_pedido': ultimo_pedido,
        'meses': meses,
        'ventas_mes': ventas_mes,
        'ganancias_mes': ganancias_mes,  # Nueva variable
        'categorias': categorias,
        'productos_cat': productos_cat,
        'metodos_pago': metodos_pago,
        'ventas_por_metodo': ventas_por_metodo,
        'estado_pago_venta': estado_pago_venta,
        'estado_pago_pedido': estado_pago_pedido,
        'estado_pedido_legible': estado_pedido_legible,
        'estado_pago_venta_legible': estado_pago_venta_legible,
        'productos_mas_vendidos': productos_mas_vendidos,
    }
    return render(request, 'dashboard.html', context)
def index(request):
    productos = Producto.objects.all()
    return render(request, 'Pagina_Ventas/Pagina-Ventas.html', {'productos': productos})

def gestion(request):
    return render(request, 'pagina_ventas/home.html')

#--------------------------------------------------------
def login(request):
    return render(request, 'Pagina_ventas/login.html')


def productos(request):
    productos = Producto.objects.all()
    return render(request,'Pagina_ventas/productos.html',{'productos': productos})

def ubicacion(request):
    return render(request,'Pagina_ventas/ubicacion.html')
