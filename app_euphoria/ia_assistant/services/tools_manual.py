from langchain.tools import tool


@tool
def consultar_stock(producto: str):
    """Utiliza esta herramienta cuando necesites saber cuántas existencias 
    hay de un producto específico en el sistema de gestión."""

    # Aquí integrarías con tus modelos de Django
    # Ejemplo: pro = Producto.objects.filter(nombre__icontains=producto).first()
    # return f"Hay {pro.stock} unidades"

    return f"Simulación: El producto '{producto}' tiene 24 unidades en bodega."


tools = [consultar_stock]