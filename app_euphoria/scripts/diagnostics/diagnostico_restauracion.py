#!/usr/bin/env python
"""
Script de diagnóstico para el sistema de restauración de respaldos
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings.dev')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
django.setup()

from apl_euphoria.models import Respaldo
from apl_euphoria.forms import RestaurarRespaldoForm

print("="*70)
print("🔍 DIAGNÓSTICO DEL SISTEMA DE RESTAURACIÓN")
print("="*70)
print()

# 1. Verificar modelo Respaldo
print("1. Verificando modelo Respaldo...")
try:
    respaldos = Respaldo.objects.all()[:3]
    print(f"   ✅ Modelo Respaldo funcional")
    print(f"   📊 Total respaldos: {Respaldo.objects.count()}")

    if respaldos:
        print(f"\n   Primeros 3 respaldos:")
        for r in respaldos:
            print(f"   - ID: {r.id_respaldo} | {r.nombre_archivo} | Estado: {r.get_estado_display()}")
    else:
        print("   ⚠️  No hay respaldos en la base de datos")
except Exception as e:
    print(f"   ❌ Error: {e}")

print()

# 2. Verificar formulario RestaurarRespaldoForm
print("2. Verificando formulario RestaurarRespaldoForm...")
try:
    form = RestaurarRespaldoForm()
    if 'respaldo_id' in form.fields:
        print(f"   ✅ Campo 'respaldo_id' existe en el formulario")
    else:
        print(f"   ❌ Campo 'respaldo_id' NO existe")
        print(f"   Campos disponibles: {list(form.fields.keys())}")
except Exception as e:
    print(f"   ❌ Error: {e}")

print()

# 3. Verificar URLs
print("3. Verificando configuración de URLs...")
try:
    from django.urls import reverse

    # Probar con el primer respaldo disponible
    respaldo_test = Respaldo.objects.first()
    if respaldo_test:
        url = reverse('apl_euphoria:respaldo_restaurar', kwargs={'respaldo_id': respaldo_test.id_respaldo})
        print(f"   ✅ URL de restauración generada correctamente")
        print(f"   📍 URL: {url}")
    else:
        print("   ⚠️  No hay respaldos para probar la URL")
except Exception as e:
    print(f"   ❌ Error al generar URL: {e}")

print()

# 4. Verificar vista de restauración
print("4. Verificando vista restaurar_respaldo...")
try:
    from apl_euphoria.Views.respaldos.views import restaurar_respaldo
    import inspect

    # Obtener los parámetros de la función
    sig = inspect.signature(restaurar_respaldo)
    params = list(sig.parameters.keys())

    print(f"   ✅ Vista restaurar_respaldo importada")
    print(f"   📝 Parámetros: {params}")

    if 'respaldo_id' in params:
        print(f"   ✅ Vista espera parámetro 'respaldo_id'")
    else:
        print(f"   ❌ Vista NO espera 'respaldo_id'")
except Exception as e:
    print(f"   ❌ Error: {e}")

print()

# 5. Resumen
print("="*70)
print("📋 RESUMEN")
print("="*70)
print()

respaldos_completados = Respaldo.objects.filter(estado='C').count()
respaldos_subidos = Respaldo.objects.filter(origen='S').count()

print(f"✓ Respaldos completados: {respaldos_completados}")
print(f"✓ Respaldos subidos: {respaldos_subidos}")
print()

if respaldos_completados > 0:
    print("✅ El sistema de restauración debería funcionar correctamente")
    print()
    print("Para probar:")
    print("1. Ve a /gestion/respaldos/")
    print("2. Click en el botón 'Restaurar' de cualquier respaldo completado")
    print("3. Verifica que se abra la página de validación")
else:
    print("⚠️  Crea o sube un respaldo primero para poder probar la restauración")

print()
print("="*70)

