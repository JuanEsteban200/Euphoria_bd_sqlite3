from __future__ import annotations

try:
    from langchain.tools import tool as _lc_tool
except Exception:  # pragma: no cover
    _lc_tool = None


def tool(func):
    """Decorador compatible.

    Si langchain está instalado, usa langchain.tools.tool.
    Si no, deja la función tal cual y le agrega un .run({'arg': ...}) mínimo.
    """

    if _lc_tool is not None:
        return _lc_tool(func)

    def _run(kwargs):
        kwargs = kwargs or {}
        return func(**kwargs)

    setattr(func, "run", _run)
    return func


def _normalizar_texto(s: str) -> str:
    return " ".join((s or "").strip().split())


@tool
def contar_clientes() -> str:
    """Devuelve cuántos clientes existen en la base de datos del sistema."""

    from apl_euphoria.models import Cliente

    total = Cliente.objects.count()
    return f"Tienes {total} clientes registrados."


@tool
def contar_productos(solo_activos: bool = True) -> str:
    """Devuelve cuántos productos existen en la base de datos.

    Args:
        solo_activos: Si es True, cuenta solo productos con estado='A'.
    """

    from apl_euphoria.models import Producto

    qs = Producto.objects.all()
    if solo_activos:
        qs = qs.filter(estado="A")
    total = qs.count()
    if solo_activos:
        return f"Tienes {total} productos activos."
    return f"Tienes {total} productos en total (activos e inactivos)."


@tool
def contar_ventas() -> str:
    """Devuelve cuántas ventas existen en la base de datos del sistema."""

    from apl_euphoria.models import Venta

    total = Venta.objects.count()
    web = Venta.objects.filter(id_pedido_web__isnull=False).count()
    presencial = Venta.objects.filter(id_pedido_web__isnull=True).count()
    return f"Tienes {total} ventas registradas (presenciales: {presencial}, pedido web: {web})."


@tool
def contar_ventas_desglose() -> str:
    """Devuelve cuántas ventas hay y las desglosa en presencial vs pedido web."""

    from apl_euphoria.models import Venta

    total = Venta.objects.count()
    web = Venta.objects.filter(id_pedido_web__isnull=False).count()
    presencial = Venta.objects.filter(id_pedido_web__isnull=True).count()

    return (
        f"Tienes {total} ventas registradas. "
        f"Presenciales: {presencial}. Por pedido web: {web}."
    )


@tool
def contar_pagos() -> str:
    """Devuelve cuántos pagos existen en la base de datos del sistema."""

    from apl_euphoria.models import PagoNuevo

    total = PagoNuevo.objects.count()
    return f"Tienes {total} pagos registrados."


@tool
def contar_pedidos(solo_activos: bool = True) -> str:
    """Devuelve cuántos pedidos (web) existen en la base de datos.

    Nota: En este proyecto, los pedidos del e-commerce se almacenan en `carrito.models.PedidoCarrito`.

    Args:
        solo_activos: Si es True, cuenta solo pedidos con `activo=True` (si el campo existe).
    """

    from carrito.models import PedidoCarrito

    qs = PedidoCarrito.objects.all()
    if solo_activos and hasattr(PedidoCarrito, "activo"):
        qs = qs.filter(activo=True)

    total = qs.count()
    if solo_activos and hasattr(PedidoCarrito, "activo"):
        return f"Tienes {total} pedidos activos."
    return f"Tienes {total} pedidos registrados."


@tool
def pedidos_resumen_estados(solo_activos: bool = True) -> str:
    """Resumen de pedidos por estados relevantes (envío y pago).

    Interpreta los estados comunes que el usuario suele pedir:
    - Pendiente / En tránsito / Cancelado (estado de envío)
    - Pagado (estado de pago)

    Nota: los pedidos son de `carrito.models.PedidoCarrito`.
    """

    from carrito.models import PedidoCarrito

    qs = PedidoCarrito.objects.all()
    if solo_activos and hasattr(PedidoCarrito, "activo"):
        qs = qs.filter(activo=True)

    # Envío
    pendientes_envio = qs.filter(estado_envio="pendiente").count()
    transito_envio = qs.filter(estado_envio="en_transito").count()
    cancelados_envio = qs.filter(estado_envio="cancelado").count()

    # Pago
    pagados = qs.filter(estado_pago="pagado").count()

    total = qs.count()

    return (
        f"Pedidos: {total}. "
        f"Pendientes: {pendientes_envio}. En tránsito: {transito_envio}. "
        f"Pagados: {pagados}. Cancelados: {cancelados_envio}."
    )


@tool
def inventario_total(solo_activos: bool = True) -> str:
    """Devuelve el inventario total (suma del stock `cantidades`) de productos.

    Args:
        solo_activos: Si es True, suma solo productos con estado='A'.
    """

    from django.db.models import Sum

    from apl_euphoria.models import Producto

    qs = Producto.objects.all()
    if solo_activos:
        qs = qs.filter(estado="A")

    total_stock = qs.aggregate(total=Sum("cantidades")).get("total") or 0
    if solo_activos:
        return f"El inventario total (productos activos) es de {total_stock} unidades."
    return f"El inventario total (activos e inactivos) es de {total_stock} unidades."


@tool
def consultar_stock_producto(nombre_producto: str) -> str:
    """Consulta el stock (campo `cantidades`) de un producto por nombre aproximado.

    No devuelve información sensible; solo el nombre del producto y su stock.
    """

    from apl_euphoria.models import Producto

    nombre_producto = _normalizar_texto(nombre_producto)
    if not nombre_producto:
        return "Dime el nombre del producto para consultar el stock."

    # Búsqueda simple, priorizando productos activos
    producto = (
        Producto.objects.filter(nombre__icontains=nombre_producto, estado="A").order_by("nombre").first()
        or Producto.objects.filter(nombre__icontains=nombre_producto).order_by("-estado", "nombre").first()
    )

    if not producto:
        return f"No encontré un producto que coincida con '{nombre_producto}'."

    return f"Stock de '{producto.nombre}': {producto.cantidades} unidades."


@tool
def ingresos_semana(solo_pagadas: bool = True) -> str:
    """Suma de ingresos de los últimos 7 días (incluyendo hoy)."""

    from datetime import timedelta

    from django.db.models import Sum
    from django.utils import timezone

    from apl_euphoria.models import Venta

    hoy = timezone.localdate()
    desde = hoy - timedelta(days=6)

    qs = Venta.objects.filter(fecha__range=(desde, hoy))
    if solo_pagadas:
        qs = qs.filter(estado_pago="PA")

    total = qs.aggregate(s=Sum("total")).get("s") or 0
    return f"Ingresos de la semana (del {desde} al {hoy}): {total}."


@tool
def ingresos_mes(solo_pagadas: bool = True) -> str:
    """Suma de ingresos del mes actual (desde el día 1 hasta hoy)."""

    from django.db.models import Sum
    from django.utils import timezone

    from apl_euphoria.models import Venta

    hoy = timezone.localdate()
    desde = hoy.replace(day=1)

    qs = Venta.objects.filter(fecha__range=(desde, hoy))
    if solo_pagadas:
        qs = qs.filter(estado_pago="PA")

    total = qs.aggregate(s=Sum("total")).get("s") or 0
    return f"Ingresos del mes (del {desde} al {hoy}): {total}."


@tool
def productos_vendidos_semana(top_n: int = 10) -> str:
    """Lista los productos vendidos en los últimos 7 días (por cantidad), top N."""

    from datetime import timedelta

    from django.db.models import Sum
    from django.utils import timezone

    from apl_euphoria.models import DetalleVenta

    hoy = timezone.localdate()
    desde = hoy - timedelta(days=6)

    filas = (
        DetalleVenta.objects.filter(venta__fecha__range=(desde, hoy))
        .values("producto__nombre")
        .annotate(cantidad=Sum("cantidad"))
        .order_by("-cantidad")
    )

    filas = list(filas[: max(1, int(top_n or 10))])
    if not filas:
        return f"No hay productos vendidos en la semana (del {desde} al {hoy})."

    lines = [f"Productos vendidos en la semana (del {desde} al {hoy}):"]
    for i, f in enumerate(filas, start=1):
        lines.append(f"{i}) {f['producto__nombre']}: {f['cantidad']} unidades")
    return "\n".join(lines)


@tool
def ultimos_usuarios_registrados(limite: int = 5) -> str:
    """Devuelve los últimos usuarios (Django auth.User) registrados."""

    from django.contrib.auth.models import User

    limite = max(1, min(int(limite or 5), 20))
    qs = User.objects.all().order_by("-date_joined")[:limite]
    if not qs:
        return "No hay usuarios registrados."

    lines = [f"Últimos {limite} usuarios registrados:"]
    for u in qs:
        nombre = (u.get_full_name() or "").strip() or u.username
        lines.append(f"- {nombre} (usuario: {u.username})")
    return "\n".join(lines)


@tool
def productos_stock_bajo(umbral: int = 5, solo_activos: bool = True, limite: int = 20) -> str:
    """Lista productos con stock (cantidades) <= umbral."""

    from apl_euphoria.models import Producto

    umbral = int(umbral or 0)
    limite = max(1, min(int(limite or 20), 50))

    qs = Producto.objects.all()
    if solo_activos:
        qs = qs.filter(estado="A")

    qs = qs.filter(cantidades__lte=umbral).order_by("cantidades", "nombre")[:limite]
    if not qs:
        return f"No hay productos con stock menor o igual a {umbral}."

    lines = [f"Productos con stock bajo (<= {umbral}):"]
    for p in qs:
        lines.append(f"- {p.nombre}: {p.cantidades}")
    return "\n".join(lines)


# ============================================================
# MÓDULO PQR
# ============================================================

@tool
def contar_pqr() -> str:
    """Devuelve cuántos PQR (Peticiones, Quejas, Reclamos, Sugerencias) hay registrados."""
    from apl_euphoria.models import Pqr
    total = Pqr.objects.count()
    return f"Hay {total} PQR registrados en el sistema."


@tool
def pqr_por_tipo() -> str:
    """Resumen de PQR agrupados por tipo (Petición, Queja, Reclamo, Sugerencia)."""
    from django.db.models import Count
    from apl_euphoria.models import Pqr
    tipos_labels = {
        'PETICION': 'Peticiones', 'QUEJA': 'Quejas',
        'RECLAMO': 'Reclamos', 'SUGERENCIA': 'Sugerencias',
    }
    qs = Pqr.objects.values('tipo_solicitud').annotate(total=Count('id_pqr')).order_by('-total')
    if not qs:
        return "No hay PQR registrados."
    lines = ["Resumen de PQR por tipo:"]
    for row in qs:
        label = tipos_labels.get(row['tipo_solicitud'], row['tipo_solicitud'])
        lines.append(f"- {label}: {row['total']}")
    return "\n".join(lines)


@tool
def pqr_por_estado() -> str:
    """Resumen de PQR agrupados por estado (Pendiente, En proceso, Respondido)."""
    from django.db.models import Count
    from apl_euphoria.models import Pqr
    estados_labels = {
        'PENDIENTE': 'Pendientes', 'EN_PROCESO': 'En proceso', 'RESPONDIDO': 'Respondidos',
    }
    qs = Pqr.objects.values('estado').annotate(total=Count('id_pqr')).order_by('-total')
    if not qs:
        return "No hay PQR registrados."
    lines = ["Resumen de PQR por estado:"]
    for row in qs:
        label = estados_labels.get(row['estado'], row['estado'])
        lines.append(f"- {label}: {row['total']}")
    return "\n".join(lines)


@tool
def pqr_pendientes() -> str:
    """Lista los PQR pendientes más recientes (hasta 10)."""
    from apl_euphoria.models import Pqr
    qs = Pqr.objects.filter(estado='PENDIENTE').order_by('-fecha_creacion')[:10]
    if not qs:
        return "No hay PQR pendientes."
    lines = ["PQR pendientes (más recientes):"]
    for p in qs:
        fecha = p.fecha_creacion.strftime('%d/%m/%Y') if p.fecha_creacion else '-'
        lines.append(f"- [{p.tipo_solicitud}] {p.nombre} ({fecha})")
    return "\n".join(lines)


# ============================================================
# MÓDULO PROVEEDORES
# ============================================================

@tool
def contar_proveedores() -> str:
    """Devuelve cuántos proveedores hay registrados en el sistema."""
    from apl_euphoria.models import Proveedor
    return f"Hay {Proveedor.objects.count()} proveedores registrados."


@tool
def listar_proveedores(limite: int = 10) -> str:
    """Lista los proveedores registrados en el sistema."""
    from apl_euphoria.models import Proveedor
    limite = max(1, min(int(limite or 10), 50))
    qs = Proveedor.objects.order_by('nombre_Empresa')[:limite]
    if not qs:
        return "No hay proveedores registrados."
    lines = [f"Proveedores registrados:"]
    for p in qs:
        lines.append(f"- {p.nombre_Empresa} | NIT: {p.Nit} | Ciudad: {p.ciudad}")
    return "\n".join(lines)


# ============================================================
# MÓDULO COMPRAS
# ============================================================

@tool
def contar_compras() -> str:
    """Devuelve cuántas compras hay registradas y su desglose por estado."""
    from django.db.models import Count
    from apl_euphoria.models import Compra
    total = Compra.objects.count()
    estados = Compra.objects.values('estado').annotate(total=Count('id_compra'))
    lines = [f"Total de compras: {total}."]
    for row in estados:
        lines.append(f"- {row['estado'].capitalize()}: {row['total']}")
    return "\n".join(lines)


@tool
def compras_recientes(limite: int = 10) -> str:
    """Lista las compras más recientes con proveedor y producto."""
    from apl_euphoria.models import Compra
    limite = max(1, min(int(limite or 10), 50))
    qs = Compra.objects.select_related('proveedor', 'producto').order_by('-fecha_compra')[:limite]
    if not qs:
        return "No hay compras registradas."
    lines = [f"Últimas {limite} compras:"]
    for c in qs:
        total = c.cantidad * c.precio_unitario
        lines.append(
            f"- [{c.fecha_compra}] {c.producto.nombre} x{c.cantidad} "
            f"(${total:.0f}) — {c.proveedor.nombre_Empresa} [{c.estado}]"
        )
    return "\n".join(lines)


@tool
def gasto_compras_mes() -> str:
    """Calcula el total gastado en compras recibidas en el mes actual."""
    from django.utils import timezone
    from apl_euphoria.models import Compra
    hoy = timezone.localdate()
    desde = hoy.replace(day=1)
    qs = Compra.objects.filter(fecha_compra__range=(desde, hoy), estado='recibida')
    total = sum(c.cantidad * c.precio_unitario for c in qs)
    return f"Gasto en compras recibidas del mes ({desde} al {hoy}): ${total:,.0f}."


# ============================================================
# MÓDULO FACTURAS
# ============================================================

@tool
def contar_facturas() -> str:
    """Devuelve cuántas facturas hay y su desglose por estado."""
    from django.db.models import Count
    from apl_euphoria.models import Factura
    total = Factura.objects.count()
    estados = Factura.objects.values('estado').annotate(total=Count('id'))
    lines = [f"Total de facturas: {total}."]
    for row in estados:
        label = 'Completadas' if row['estado'] == 'completada' else 'Pendientes'
        lines.append(f"- {label}: {row['total']}")
    return "\n".join(lines)


@tool
def facturas_pendientes(limite: int = 10) -> str:
    """Lista las facturas con estado pendiente."""
    from apl_euphoria.models import Factura
    limite = max(1, min(int(limite or 10), 50))
    qs = Factura.objects.filter(estado='pendiente').order_by('-fecha_emision')[:limite]
    if not qs:
        return "No hay facturas pendientes."
    lines = [f"Facturas pendientes:"]
    for f in qs:
        fecha = f.fecha_emision.strftime('%d/%m/%Y') if f.fecha_emision else '-'
        lines.append(f"- {f.numero_factura} | {f.nombre_cliente} | ${f.total:,.0f} | {fecha}")
    return "\n".join(lines)


@tool
def ingresos_facturas_mes() -> str:
    """Suma de totales de facturas completadas en el mes actual."""
    from django.db.models import Sum
    from django.utils import timezone
    from apl_euphoria.models import Factura
    hoy = timezone.localdate()
    desde = hoy.replace(day=1)
    total = (
        Factura.objects
        .filter(estado='completada', fecha_emision__date__range=(desde, hoy))
        .aggregate(s=Sum('total'))
        .get('s') or 0
    )
    return f"Total facturado (completado) del mes ({desde} al {hoy}): ${total:,.0f}."


# ============================================================
# MÓDULO VENDEDORES
# ============================================================

@tool
def contar_vendedores() -> str:
    """Devuelve cuántos vendedores hay y su desglose por estado."""
    from apl_euphoria.models import Vendedor
    total = Vendedor.objects.count()
    activos = Vendedor.objects.filter(estado='A').count()
    inactivos = Vendedor.objects.filter(estado='I').count()
    suspendidos = Vendedor.objects.filter(estado='S').count()
    return f"Vendedores: {total} total. Activos: {activos}, Inactivos: {inactivos}, Suspendidos: {suspendidos}."


@tool
def listar_vendedores() -> str:
    """Lista los vendedores activos del sistema."""
    from apl_euphoria.models import Vendedor
    qs = Vendedor.objects.filter(estado='A').order_by('nombre_completo')
    if not qs:
        return "No hay vendedores activos."
    lines = ["Vendedores activos:"]
    for v in qs:
        lines.append(f"- {v.nombre_completo} | Tel: {v.telefono}")
    return "\n".join(lines)


@tool
def ranking_vendedores(limite: int = 5) -> str:
    """Ranking de vendedores por número de ventas realizadas."""
    from django.db.models import Count
    from apl_euphoria.models import Venta
    limite = max(1, min(int(limite or 5), 20))
    qs = (
        Venta.objects.filter(id_vendedor__isnull=False)
        .values('id_vendedor__nombre_completo')
        .annotate(total_ventas=Count('id_venta'))
        .order_by('-total_ventas')[:limite]
    )
    if not qs:
        return "No hay ventas registradas con vendedor asignado."
    lines = [f"Top {limite} vendedores por ventas:"]
    for i, row in enumerate(qs, 1):
        lines.append(f"{i}. {row['id_vendedor__nombre_completo']}: {row['total_ventas']} ventas")
    return "\n".join(lines)


# ============================================================
# MÓDULO ADMINISTRADORES
# ============================================================

@tool
def contar_administradores() -> str:
    """Devuelve cuántos administradores hay registrados."""
    from apl_euphoria.models import Administrador
    return f"Hay {Administrador.objects.count()} administradores registrados."

# ============================================================
# MÓDULO CATEGORÍAS Y MARCAS
# ============================================================

@tool
def contar_categorias() -> str:
    """Devuelve cuántas categorías de productos hay."""
    from apl_euphoria.models import CategoriaProducto
    total = CategoriaProducto.objects.count()
    activas = CategoriaProducto.objects.filter(estado='A').count()
    return f"Categorías: {total} total ({activas} activas)."


@tool
def listar_categorias() -> str:
    """Lista las categorías de productos activas."""
    from apl_euphoria.models import CategoriaProducto
    qs = CategoriaProducto.objects.filter(estado='A').order_by('nombre')
    if not qs:
        return "No hay categorías activas."
    lines = ["Categorías activas:"]
    for c in qs:
        lines.append(f"- {c.nombre}")
    return "\n".join(lines)


@tool
def contar_marcas() -> str:
    """Devuelve cuántas marcas cosméticas hay."""
    from apl_euphoria.models import MarcaCosmetico
    total = MarcaCosmetico.objects.count()
    activas = MarcaCosmetico.objects.filter(estado='A').count()
    return f"Marcas cosméticas: {total} total ({activas} activas)."


@tool
def listar_marcas() -> str:
    """Lista las marcas cosméticas activas."""
    from apl_euphoria.models import MarcaCosmetico
    qs = MarcaCosmetico.objects.filter(estado='A').order_by('nombre')
    if not qs:
        return "No hay marcas activas."
    lines = ["Marcas activas:"]
    for m in qs:
        lines.append(f"- {m.nombre}")
    return "\n".join(lines)


# ============================================================
# MÓDULO AJUSTES DE INVENTARIO
# ============================================================

@tool
def ultimos_ajustes_inventario(limite: int = 10) -> str:
    """Lista los últimos ajustes de inventario realizados."""
    from apl_euphoria.models import AjusteInventario
    limite = max(1, min(int(limite or 10), 30))
    qs = AjusteInventario.objects.select_related('producto', 'usuario').order_by('-fecha_ajuste')[:limite]
    if not qs:
        return "No hay ajustes de inventario registrados."
    lines = [f"Últimos {limite} ajustes de inventario:"]
    for a in qs:
        signo = '+' if a.diferencia > 0 else ''
        usuario = a.usuario.get_full_name() or a.usuario.username if a.usuario else 'Sistema'
        fecha = a.fecha_ajuste.strftime('%d/%m/%Y %H:%M') if a.fecha_ajuste else '-'
        lines.append(
            f"- [{fecha}] {a.producto.nombre}: {a.cantidad_anterior}→{a.cantidad_nueva} ({signo}{a.diferencia}) | {a.tipo_ajuste} | {usuario}"
        )
    return "\n".join(lines)


@tool
def resumen_ajustes_inventario() -> str:
    """Resumen de ajustes de inventario agrupados por tipo."""
    from django.db.models import Count, Sum
    from apl_euphoria.models import AjusteInventario
    qs = (
        AjusteInventario.objects
        .values('tipo_ajuste')
        .annotate(cantidad=Count('id_ajuste'), diferencia_total=Sum('diferencia'))
        .order_by('-cantidad')
    )
    if not qs:
        return "No hay ajustes de inventario registrados."
    total = AjusteInventario.objects.count()
    lines = [f"Resumen de ajustes de inventario (Total: {total}):"]
    for row in qs:
        lines.append(
            f"- {row['tipo_ajuste'].capitalize()}: {row['cantidad']} ajustes | "
            f"Diferencia total: {row['diferencia_total']:+d}"
        )
    return "\n".join(lines)


# ============================================================
# ANÁLISIS Y ESTADÍSTICAS (puro ORM + Python, sin IA externa)
# ============================================================

@tool
def resumen_general_sistema() -> str:
    """Resumen ejecutivo del sistema: totales de todos los módulos principales."""
    from apl_euphoria.models import (
        Cliente, Producto, Venta, PagoNuevo, Factura,
        Proveedor, Compra, Pqr, Vendedor, Administrador, CategoriaProducto, MarcaCosmetico
    )
    try:
        from carrito.models import PedidoCarrito
        pedidos_web = PedidoCarrito.objects.count()
    except Exception:
        pedidos_web = 'N/A'

    lineas = ["📊 Resumen general del sistema Euphoria:"]
    lineas.append(f"👥 Clientes: {Cliente.objects.count()}")
    lineas.append(f"📦 Productos activos: {Producto.objects.filter(estado='A').count()}")
    lineas.append(f"💰 Ventas: {Venta.objects.count()} (Pagadas: {Venta.objects.filter(estado_pago='PA').count()})")
    lineas.append(f"🛒 Pedidos web: {pedidos_web}")
    lineas.append(f"🧾 Facturas: {Factura.objects.count()} (Pendientes: {Factura.objects.filter(estado='pendiente').count()})")
    lineas.append(f"💳 Pagos: {PagoNuevo.objects.count()}")
    lineas.append(f"🚚 Proveedores: {Proveedor.objects.count()}")
    lineas.append(f"📋 Compras: {Compra.objects.count()}")
    lineas.append(f"📣 PQR: {Pqr.objects.count()} (Pendientes: {Pqr.objects.filter(estado='PENDIENTE').count()})")
    lineas.append(f"👔 Vendedores activos: {Vendedor.objects.filter(estado='A').count()}")
    return "\n".join(lineas)


@tool
def tendencia_ventas_ultimas_semanas(semanas: int = 4) -> str:
    """Compara las ventas de las últimas N semanas (máximo 8)."""
    from datetime import timedelta
    from django.db.models import Sum, Count
    from django.utils import timezone
    from apl_euphoria.models import Venta
    semanas = max(1, min(int(semanas or 4), 8))
    hoy = timezone.localdate()
    lines = [f"Tendencia de ventas — últimas {semanas} semanas:"]
    for i in range(semanas - 1, -1, -1):
        fin = hoy - timedelta(days=i * 7)
        inicio = fin - timedelta(days=6)
        qs = Venta.objects.filter(fecha__range=(inicio, fin))
        total_ventas = qs.count()
        total_ingresos = qs.filter(estado_pago='PA').aggregate(s=Sum('total')).get('s') or 0
        semana_label = f"{inicio.strftime('%d/%m')} - {fin.strftime('%d/%m')}"
        lines.append(f"  {semana_label}: {total_ventas} ventas | Ingresos: ${total_ingresos:,.0f}")
    return "\n".join(lines)


@tool
def top_clientes_por_compras(limite: int = 5) -> str:
    """Lista los clientes que más han comprado (por número de ventas)."""
    from django.db.models import Count, Sum
    from apl_euphoria.models import Venta
    limite = max(1, min(int(limite or 5), 20))
    qs = (
        Venta.objects.filter(id_cliente__isnull=False)
        .values('id_cliente__nombre_completo')
        .annotate(num_compras=Count('id_venta'), total_gastado=Sum('total'))
        .order_by('-num_compras')[:limite]
    )
    if not qs:
        return "No hay ventas con clientes registrados."
    lines = [f"Top {limite} clientes por número de compras:"]
    for i, row in enumerate(qs, 1):
        nombre = row['id_cliente__nombre_completo'] or 'Sin nombre'
        lines.append(f"{i}. {nombre}: {row['num_compras']} compras | Total: ${row['total_gastado'] or 0:,.0f}")
    return "\n".join(lines)


@tool
def productos_mas_vendidos(limite: int = 10) -> str:
    """Lista los productos más vendidos en todos los tiempos (por unidades)."""
    from django.db.models import Sum
    from apl_euphoria.models import DetalleVenta
    limite = max(1, min(int(limite or 10), 30))
    qs = (
        DetalleVenta.objects.values('producto__nombre')
        .annotate(total_unidades=Sum('cantidad'))
        .order_by('-total_unidades')[:limite]
    )
    if not qs:
        return "No hay ventas registradas."
    lines = [f"Top {limite} productos más vendidos (histórico):"]
    for i, row in enumerate(qs, 1):
        lines.append(f"{i}. {row['producto__nombre']}: {row['total_unidades']} unidades")
    return "\n".join(lines)


@tool
def pedidos_presencial_vs_web() -> str:
    """Compara pedidos/ventas presenciales vs originados desde la web."""
    from apl_euphoria.models import Venta, Pedido
    total_ventas = Venta.objects.count()
    ventas_web = Venta.objects.filter(id_pedido_web__isnull=False).count()
    ventas_presencial = Venta.objects.filter(id_pedido_web__isnull=True).count()
    pedidos_adm = Pedido.objects.filter(origen='ADM').count()
    pedidos_web = Pedido.objects.filter(origen='WEB').count()

    return (
        f"Ventas ({total_ventas} total): Presenciales: {ventas_presencial} | Web: {ventas_web}.\n"

    )


TOOLS_DB = [
    # Originales
    contar_clientes,
    contar_productos,
    contar_ventas,
    contar_ventas_desglose,
    contar_pagos,
    contar_pedidos,
    pedidos_resumen_estados,
    ingresos_semana,
    ingresos_mes,
    productos_vendidos_semana,
    ultimos_usuarios_registrados,
    productos_stock_bajo,
    inventario_total,
    consultar_stock_producto,
    # PQR
    contar_pqr,
    pqr_por_tipo,
    pqr_por_estado,
    pqr_pendientes,
    # Proveedores
    contar_proveedores,
    listar_proveedores,
    # Compras
    contar_compras,
    compras_recientes,
    gasto_compras_mes,
    # Facturas
    contar_facturas,
    facturas_pendientes,
    ingresos_facturas_mes,
    # Vendedores
    contar_vendedores,
    listar_vendedores,
    ranking_vendedores,
    # Administradores
    contar_administradores,
    # Categorías y Marcas
    contar_categorias,
    listar_categorias,
    contar_marcas,
    listar_marcas,
    # Ajustes de Inventario
    ultimos_ajustes_inventario,
    resumen_ajustes_inventario,
    # Análisis y Estadísticas
    resumen_general_sistema,
    tendencia_ventas_ultimas_semanas,
    top_clientes_por_compras,
    productos_mas_vendidos,
    pedidos_presencial_vs_web,
]
