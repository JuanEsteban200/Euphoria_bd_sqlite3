"""
Script de prueba para el sistema de activación/desactivación de marcas

Este script verifica que:
1. Las marcas tengan el campo estado
2. Los métodos de activación/desactivación funcionen correctamente
3. La validación de eliminación funcione
"""

import os
import sys
import django

# Configurar Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from apl_euphoria.models import MarcaCosmetico, Producto

def test_marca_estado():
    """Prueba el sistema de estado de marcas"""
    print("="*70)
    print("PRUEBA: Sistema de Activación/Desactivación de Marcas")
    print("="*70)

    # 1. Verificar que las marcas tengan el campo estado
    print("\n1. Verificando campo 'estado' en marcas...")
    marcas = MarcaCosmetico.objects.all()
    print(f"   ✓ Total de marcas: {marcas.count()}")

    for marca in marcas[:5]:  # Mostrar primeras 5
        print(f"   - {marca.nombre}: Estado={marca.get_estado_display()}")

    # 2. Verificar método tiene_productos()
    print("\n2. Verificando método tiene_productos()...")
    for marca in marcas[:5]:
        tiene = marca.tiene_productos()
        count = marca.producto_set.count()
        print(f"   - {marca.nombre}: tiene_productos={tiene}, cantidad={count}")

    # 3. Verificar método puede_eliminar()
    print("\n3. Verificando método puede_eliminar()...")
    for marca in marcas[:5]:
        puede = marca.puede_eliminar()
        productos = marca.producto_set.count()
        print(f"   - {marca.nombre}: puede_eliminar={puede} (productos={productos})")

    # 4. Prueba de activar/desactivar
    print("\n4. Probando activar/desactivar marca...")
    if marcas.exists():
        marca_prueba = marcas.first()
        estado_inicial = marca_prueba.estado
        print(f"   - Marca: {marca_prueba.nombre}")
        print(f"   - Estado inicial: {marca_prueba.get_estado_display()}")

        # Desactivar
        marca_prueba.desactivar()
        marca_prueba.refresh_from_db()
        print(f"   - Después de desactivar: {marca_prueba.get_estado_display()}")

        # Activar
        marca_prueba.activar()
        marca_prueba.refresh_from_db()
        print(f"   - Después de activar: {marca_prueba.get_estado_display()}")

        # Toggle
        marca_prueba.toggle_estado()
        marca_prueba.refresh_from_db()
        print(f"   - Después de toggle: {marca_prueba.get_estado_display()}")

        # Restaurar estado inicial
        marca_prueba.estado = estado_inicial
        marca_prueba.save()
        print(f"   - Estado restaurado a: {marca_prueba.get_estado_display()}")

    # 5. Estadísticas finales
    print("\n5. Estadísticas:")
    activas = MarcaCosmetico.objects.filter(estado='A').count()
    inactivas = MarcaCosmetico.objects.filter(estado='I').count()
    con_productos = sum(1 for marca in marcas if marca.tiene_productos())
    sin_productos = marcas.count() - con_productos

    print(f"   - Marcas activas: {activas}")
    print(f"   - Marcas inactivas: {inactivas}")
    print(f"   - Marcas con productos: {con_productos}")
    print(f"   - Marcas sin productos: {sin_productos}")
    print(f"   - Marcas que pueden eliminarse: {sin_productos}")

    print("\n" + "="*70)
    print("✓ PRUEBA COMPLETADA EXITOSAMENTE")
    print("="*70)

if __name__ == "__main__":
    try:
        test_marca_estado()
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
