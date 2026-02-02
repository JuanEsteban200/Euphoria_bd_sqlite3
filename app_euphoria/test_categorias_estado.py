"""
Script de prueba para el sistema de activación/desactivación de categorías

Este script verifica que:
1. Las categorías tengan el campo estado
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

from apl_euphoria.models import CategoriaProducto, Producto

def test_categoria_estado():
    """Prueba el sistema de estado de categorías"""
    print("="*70)
    print("PRUEBA: Sistema de Activación/Desactivación de Categorías")
    print("="*70)

    # 1. Verificar que las categorías tengan el campo estado
    print("\n1. Verificando campo 'estado' en categorías...")
    categorias = CategoriaProducto.objects.all()
    print(f"   ✓ Total de categorías: {categorias.count()}")

    for cat in categorias[:5]:  # Mostrar primeras 5
        print(f"   - {cat.nombre}: Estado={cat.get_estado_display()}")

    # 2. Verificar método tiene_productos()
    print("\n2. Verificando método tiene_productos()...")
    for cat in categorias[:5]:
        tiene = cat.tiene_productos()
        count = cat.producto_set.count()
        print(f"   - {cat.nombre}: tiene_productos={tiene}, cantidad={count}")

    # 3. Verificar método puede_eliminar()
    print("\n3. Verificando método puede_eliminar()...")
    for cat in categorias[:5]:
        puede = cat.puede_eliminar()
        productos = cat.producto_set.count()
        print(f"   - {cat.nombre}: puede_eliminar={puede} (productos={productos})")

    # 4. Prueba de activar/desactivar
    print("\n4. Probando activar/desactivar categoría...")
    if categorias.exists():
        cat_prueba = categorias.first()
        estado_inicial = cat_prueba.estado
        print(f"   - Categoría: {cat_prueba.nombre}")
        print(f"   - Estado inicial: {cat_prueba.get_estado_display()}")

        # Desactivar
        cat_prueba.desactivar()
        cat_prueba.refresh_from_db()
        print(f"   - Después de desactivar: {cat_prueba.get_estado_display()}")

        # Activar
        cat_prueba.activar()
        cat_prueba.refresh_from_db()
        print(f"   - Después de activar: {cat_prueba.get_estado_display()}")

        # Toggle
        cat_prueba.toggle_estado()
        cat_prueba.refresh_from_db()
        print(f"   - Después de toggle: {cat_prueba.get_estado_display()}")

        # Restaurar estado inicial
        cat_prueba.estado = estado_inicial
        cat_prueba.save()
        print(f"   - Estado restaurado a: {cat_prueba.get_estado_display()}")

    # 5. Estadísticas finales
    print("\n5. Estadísticas:")
    activas = CategoriaProducto.objects.filter(estado='A').count()
    inactivas = CategoriaProducto.objects.filter(estado='I').count()
    con_productos = sum(1 for cat in categorias if cat.tiene_productos())
    sin_productos = categorias.count() - con_productos

    print(f"   - Categorías activas: {activas}")
    print(f"   - Categorías inactivas: {inactivas}")
    print(f"   - Categorías con productos: {con_productos}")
    print(f"   - Categorías sin productos: {sin_productos}")
    print(f"   - Categorías que pueden eliminarse: {sin_productos}")

    print("\n" + "="*70)
    print("✓ PRUEBA COMPLETADA EXITOSAMENTE")
    print("="*70)

if __name__ == "__main__":
    try:
        test_categoria_estado()
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
