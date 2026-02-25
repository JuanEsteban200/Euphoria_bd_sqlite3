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
    """Devuelve cuántos ventas existen en la base de datos del sistema."""

    from apl_euphoria.models import Venta

    total = Venta.objects.count()
    return f"Tienes {total} ventas registradas."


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


TOOLS_DB = [
    contar_clientes,
    contar_productos,
    contar_ventas,
    consultar_stock_producto,
]
