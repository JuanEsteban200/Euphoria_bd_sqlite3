"""
Script de prueba para verificar el sistema de imágenes seguras
"""
import os
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from apl_euphoria.models import Producto
from apl_euphoria.image_utils import (
    generate_image_token,
    verify_image_token,
    get_secure_image_url,
    generate_secure_filename
)
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
import io

def test_generate_secure_filename():
    """Prueba la generación de nombres seguros"""
    print("\n" + "="*60)
    print("TEST 1: Generación de nombres seguros")
    print("="*60)

    # Crear una instancia mock de producto
    class MockInstance:
        pass

    instance = MockInstance()

    # Probar con diferentes extensiones
    test_files = [
        "mi_producto.jpg",
        "imagen-con-espacios.png",
        "MAYUSCULAS.JPEG",
        "archivo.webp"
    ]

    for filename in test_files:
        secure_name = generate_secure_filename(instance, filename)
        print(f"Original: {filename:30} -> Seguro: {secure_name}")

    print("✅ Test 1 completado\n")


def test_token_generation_and_verification():
    """Prueba generación y verificación de tokens"""
    print("\n" + "="*60)
    print("TEST 2: Generación y Verificación de Tokens")
    print("="*60)

    test_path = "productos/IMG_abc123def456.jpg"

    # Generar token
    token = generate_image_token(test_path, expiry_hours=24)
    print(f"Token generado: {token[:50]}...")

    # Verificar token
    verified_path = verify_image_token(token)
    print(f"Ruta verificada: {verified_path}")

    if verified_path == test_path:
        print("✅ El token se verificó correctamente")
    else:
        print("❌ Error: El token no se verificó correctamente")

    # Probar token inválido
    invalid_token = "token_invalido_12345"
    verified_invalid = verify_image_token(invalid_token)

    if verified_invalid is None:
        print("✅ Token inválido rechazado correctamente")
    else:
        print("❌ Error: Token inválido aceptado")

    print("✅ Test 2 completado\n")


def test_producto_con_imagen():
    """Prueba el sistema con productos reales"""
    print("\n" + "="*60)
    print("TEST 3: Productos con Imágenes")
    print("="*60)

    # Buscar productos con imágenes
    productos_con_imagen = Producto.objects.filter(imagen__isnull=False).exclude(imagen='')[:5]

    print(f"Encontrados {productos_con_imagen.count()} productos con imágenes\n")

    for producto in productos_con_imagen:
        print(f"Producto: {producto.nombre}")
        print(f"  - Ruta imagen: {producto.imagen.name if producto.imagen else 'Sin imagen'}")

        if producto.imagen:
            # Generar URL segura
            token = generate_image_token(producto.imagen.name)
            print(f"  - Token generado: {token[:40]}...")

            # Verificar que el archivo existe
            if os.path.exists(producto.imagen.path):
                print(f"  - ✅ Archivo existe en: {producto.imagen.path}")
            else:
                print(f"  - ❌ Archivo NO existe en: {producto.imagen.path}")

        print()

    print("✅ Test 3 completado\n")


def test_secure_image_url():
    """Prueba la generación de URLs seguras"""
    print("\n" + "="*60)
    print("TEST 4: Generación de URLs Seguras")
    print("="*60)

    productos = Producto.objects.filter(imagen__isnull=False).exclude(imagen='')[:3]

    for producto in productos:
        if producto.imagen:
            url = get_secure_image_url(producto.imagen)
            print(f"Producto: {producto.nombre}")
            print(f"  URL segura: {url}")
            print()

    print("✅ Test 4 completado\n")


def test_estadisticas():
    """Muestra estadísticas del sistema"""
    print("\n" + "="*60)
    print("ESTADÍSTICAS DEL SISTEMA")
    print("="*60)

    total_productos = Producto.objects.count()
    productos_con_imagen = Producto.objects.filter(imagen__isnull=False).exclude(imagen='').count()
    productos_con_imagen_2 = Producto.objects.filter(imagen_2__isnull=False).exclude(imagen_2='').count()
    productos_con_imagen_3 = Producto.objects.filter(imagen_3__isnull=False).exclude(imagen_3='').count()

    print(f"Total de productos: {total_productos}")
    print(f"Productos con imagen principal: {productos_con_imagen}")
    print(f"Productos con imagen 2: {productos_con_imagen_2}")
    print(f"Productos con imagen 3: {productos_con_imagen_3}")
    print(f"\nCobertura de imágenes: {(productos_con_imagen/total_productos*100):.1f}%")

    # Verificar archivos en disco
    media_root = os.path.join(os.path.dirname(os.path.dirname(__file__)), '../media', 'productos')
    if os.path.exists(media_root):
        archivos = [f for f in os.listdir(media_root) if os.path.isfile(os.path.join(media_root, f))]
        archivos_img = [f for f in archivos if f.startswith('IMG_')]

        print(f"\nArchivos en media/productos: {len(archivos)}")
        print(f"Archivos con formato genérico (IMG_*): {len(archivos_img)}")

        if archivos_img:
            print("\nEjemplos de nombres genéricos:")
            for archivo in archivos_img[:5]:
                print(f"  - {archivo}")

    print("\n" + "="*60)


if __name__ == "__main__":
    print("\n")
    print("╔" + "="*58 + "╗")
    print("║" + " "*15 + "PRUEBAS DE IMÁGENES SEGURAS" + " "*15 + "║")
    print("╚" + "="*58 + "╝")

    try:
        # Ejecutar todos los tests
        test_generate_secure_filename()
        test_token_generation_and_verification()
        test_producto_con_imagen()
        test_secure_image_url()
        test_estadisticas()

        print("\n" + "="*60)
        print("✅ TODOS LOS TESTS COMPLETADOS EXITOSAMENTE")
        print("="*60 + "\n")

    except Exception as e:
        print(f"\n❌ ERROR EN LOS TESTS: {str(e)}")
        import traceback
        traceback.print_exc()
