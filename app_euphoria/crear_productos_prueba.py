import os
import django
import sys

sys.path.insert(0, '.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings.dev')
django.setup()

from apl_euphoria.models import Producto
from decimal import Decimal
import random

print("Creando 1000 productos de prueba...")

categorias = ["Labiales", "Bases", "Sombras", "Perfumes", "Cremas", "Máscaras", "Correctores"]

for i in range(1, 1001):
    Producto.objects.create(
        nombre=f"Producto Test {i}",
        precio=Decimal(str(random.randint(5000, 150000))),
        cantidades=random.randint(0, 100),
        descripcion=f"Descripción del producto de prueba número {i}",
    )
    if i % 100 == 0:
        print(f"✅ {i} productos creados...")

print("🎉 1000 productos creados exitosamente")