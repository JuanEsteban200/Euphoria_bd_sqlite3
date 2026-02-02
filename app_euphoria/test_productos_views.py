"""
Script de prueba para verificar las consultas de productos destacados y más vendidos
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from apl_euphoria.models import Producto
from django.db.models import Sum, FloatField
from django.db.models.functions import Coalesce

print("="*60)
print("PRUEBA DE CONSULTAS DE PRODUCTOS")
print("="*60)

# Productos destacados: máximo 8 más recientes activos
print("\n1. PRODUCTOS DESTACADOS (8 productos - 4 arriba, 4 abajo):")
productos_destacados = Producto.objects.filter(estado='A').order_by('-id_producto')[:8]
print(f"   Total encontrados: {productos_destacados.count()}")
for i, producto in enumerate(productos_destacados, 1):
    fila = "Primera fila" if i <= 4 else "Segunda fila"
    print(f"   {i}. {producto.nombre} - ID: {producto.id_producto} - Stock: {producto.cantidades} ({fila})")

# Productos más vendidos
print("\n2. PRODUCTOS MÁS VENDIDOS (8 productos con más ventas):")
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
print(f"   Total encontrados: {productos_mas_vendidos.count()}")
for i, producto in enumerate(productos_mas_vendidos, 1):
    fila = "Primera fila" if i <= 4 else "Segunda fila"
    print(f"   {i}. {producto.nombre} - Vendidos: {producto.total_vendido} - Stock: {producto.cantidades} ({fila})")

print("\n" + "="*60)
print("PRUEBA COMPLETADA")
print("="*60)
