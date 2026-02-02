"""
Script rápido para verificar que los template tags funcionan
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from django.template import Template, Context
from apl_euphoria.models import Producto

print("=" * 60)
print("VERIFICACIÓN DE TEMPLATE TAGS")
print("=" * 60)

# Probar que se puede cargar el template tag
try:
    template_string = """
    {% load image_tags %}
    {% if producto.imagen|has_image %}
        URL: {% secure_image_url producto.imagen %}
    {% else %}
        Sin imagen
    {% endif %}
    """

    template = Template(template_string)

    # Buscar un producto con imagen
    producto = Producto.objects.filter(imagen__isnull=False).exclude(imagen='').first()

    if producto:
        context = Context({'producto': producto})
        resultado = template.render(context)

        print(f"\n✅ Template tags cargados correctamente")
        print(f"\nProducto de prueba: {producto.nombre}")
        print(f"Resultado del template:\n{resultado.strip()}")
    else:
        print("\n⚠️ No hay productos con imágenes para probar")
        print("Pero los template tags se cargan sin errores ✅")

    print("\n" + "=" * 60)
    print("✅ TODO FUNCIONA CORRECTAMENTE")
    print("=" * 60 + "\n")

except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()
