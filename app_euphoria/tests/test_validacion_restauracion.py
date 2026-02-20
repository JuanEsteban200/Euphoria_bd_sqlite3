#!/usr/bin/env python
"""
Script de prueba para validar el formulario de restauración de backups
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings.dev')
django.setup()

from apl_euphoria.forms import RestaurarBackupForm

def test_confirmacion_correcta():
    """Prueba con confirmación correcta"""
    print("=" * 60)
    print("TEST 1: Confirmación correcta")
    print("=" * 60)

    data = {
        'backup_id': 1,
        'confirmacion_texto': 'RESTAURAR',
        'password': '',
        'forzar_restauracion': False
    }

    form = RestaurarBackupForm(data=data)
    if form.is_valid():
        print("✅ ÉXITO: Formulario válido con confirmación correcta")
        print(f"   Confirmación: {form.cleaned_data['confirmacion_texto']}")
    else:
        print("❌ ERROR: Formulario inválido")
        print(f"   Errores: {form.errors}")
    print()

def test_confirmacion_minusculas():
    """Prueba con confirmación en minúsculas"""
    print("=" * 60)
    print("TEST 2: Confirmación en minúsculas (debe aceptarse)")
    print("=" * 60)

    data = {
        'backup_id': 1,
        'confirmacion_texto': 'restaurar',
        'password': '',
        'forzar_restauracion': False
    }

    form = RestaurarBackupForm(data=data)
    if form.is_valid():
        print("✅ ÉXITO: Formulario válido con confirmación en minúsculas")
        print(f"   Confirmación normalizada: {form.cleaned_data['confirmacion_texto']}")
    else:
        print("❌ ERROR: Formulario inválido")
        print(f"   Errores: {form.errors}")
    print()

def test_confirmacion_incorrecta():
    """Prueba con confirmación incorrecta"""
    print("=" * 60)
    print("TEST 3: Confirmación incorrecta (debe fallar)")
    print("=" * 60)

    data = {
        'backup_id': 1,
        'confirmacion_texto': 'si estoy seguro',
        'password': '',
        'forzar_restauracion': False
    }

    form = RestaurarBackupForm(data=data)
    if form.is_valid():
        print("❌ ERROR: Formulario válido (debería ser inválido)")
    else:
        print("✅ ÉXITO: Formulario rechazado correctamente")
        print(f"   Errores: {form.errors.get('confirmacion_texto', [])}")
    print()

def test_confirmacion_vacia():
    """Prueba con confirmación vacía"""
    print("=" * 60)
    print("TEST 4: Confirmación vacía (debe fallar)")
    print("=" * 60)

    data = {
        'backup_id': 1,
        'confirmacion_texto': '',
        'password': '',
        'forzar_restauracion': False
    }

    form = RestaurarBackupForm(data=data)
    if form.is_valid():
        print("❌ ERROR: Formulario válido (debería ser inválido)")
    else:
        print("✅ ÉXITO: Formulario rechazado correctamente")
        print(f"   Errores: {form.errors.get('confirmacion_texto', [])}")
    print()

def test_confirmacion_con_espacios():
    """Prueba con confirmación con espacios"""
    print("=" * 60)
    print("TEST 5: Confirmación con espacios (debe aceptarse)")
    print("=" * 60)

    data = {
        'backup_id': 1,
        'confirmacion_texto': '  RESTAURAR  ',
        'password': '',
        'forzar_restauracion': False
    }

    form = RestaurarBackupForm(data=data)
    if form.is_valid():
        print("✅ ÉXITO: Formulario válido (espacios removidos automáticamente)")
        print(f"   Confirmación: '{form.cleaned_data['confirmacion_texto']}'")
    else:
        print("❌ ERROR: Formulario inválido")
        print(f"   Errores: {form.errors}")
    print()

def test_backup_id_invalido():
    """Prueba con backup_id inválido"""
    print("=" * 60)
    print("TEST 6: Backup ID inválido (debe fallar)")
    print("=" * 60)

    data = {
        'backup_id': 0,
        'confirmacion_texto': 'RESTAURAR',
        'password': '',
        'forzar_restauracion': False
    }

    form = RestaurarBackupForm(data=data)
    if form.is_valid():
        print("❌ ERROR: Formulario válido (debería ser inválido)")
    else:
        print("✅ ÉXITO: Formulario rechazado correctamente")
        print(f"   Errores: {form.errors.get('backup_id', [])}")
    print()

def main():
    """Ejecutar todas las pruebas"""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 10 + "PRUEBAS DE VALIDACIÓN DE RESTAURACIÓN" + " " * 10 + "║")
    print("╚" + "=" * 58 + "╝")
    print()

    try:
        test_confirmacion_correcta()
        test_confirmacion_minusculas()
        test_confirmacion_incorrecta()
        test_confirmacion_vacia()
        test_confirmacion_con_espacios()
        test_backup_id_invalido()

        print("=" * 60)
        print("✅ TODAS LAS PRUEBAS COMPLETADAS")
        print("=" * 60)
        print()
        print("Resumen:")
        print("- El formulario requiere escribir 'RESTAURAR' para confirmar")
        print("- Acepta mayúsculas, minúsculas y espacios extras")
        print("- Rechaza textos incorrectos o vacíos")
        print("- Valida el ID del backup")
        print()

    except Exception as e:
        print(f"\n❌ ERROR EN LAS PRUEBAS: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()

