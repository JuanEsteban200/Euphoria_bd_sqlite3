#!/usr/bin/env python
"""
Script para limpiar archivos huérfanos y registros sin archivo físico
"""

import os
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings.dev')
django.setup()

from apl_euphoria.models import Backup

print("=" * 70)
print("LIMPIEZA DE ARCHIVOS HUÉRFANOS Y REGISTROS SIN ARCHIVO")
print("=" * 70)

# 1. Eliminar registros sin archivo físico
print(f"\n1️⃣ Eliminando registros sin archivo físico...")
registros_eliminados = 0
for backup in Backup.objects.all():
    if not os.path.exists(backup.ruta_archivo):
        print(f"   - Eliminando registro: ID {backup.id_backup} | {backup.nombre_archivo}")
        backup.delete()
        registros_eliminados += 1

print(f"   ✅ Registros eliminados: {registros_eliminados}")

# 2. Eliminar archivos físicos sin registro en BD
print(f"\n2️⃣ Eliminando archivos físicos sin registro en BD...")
backup_dir = '/app/backups'
archivos_eliminados = 0

if os.path.exists(backup_dir):
    nombres_en_bd = set(Backup.objects.values_list('nombre_archivo', flat=True))
    archivos_fisicos = [f for f in os.listdir(backup_dir) if f.endswith('.sql') or f.endswith('.enc')]

    for archivo in archivos_fisicos:
        if archivo not in nombres_en_bd:
            ruta_completa = os.path.join(backup_dir, archivo)
            try:
                os.remove(ruta_completa)
                print(f"   - Eliminando archivo huérfano: {archivo}")
                archivos_eliminados += 1
            except Exception as e:
                print(f"   ❌ Error al eliminar {archivo}: {e}")

print(f"   ✅ Archivos eliminados: {archivos_eliminados}")

# 3. Eliminar archivos temporales huérfanos
print(f"\n3️⃣ Eliminando archivos temporales huérfanos...")
temp_eliminados = 0

if os.path.exists(backup_dir):
    archivos_temp = [f for f in os.listdir(backup_dir) if f.endswith('.tmp') or f.endswith('.temp')]

    for archivo in archivos_temp:
        ruta_completa = os.path.join(backup_dir, archivo)
        try:
            os.remove(ruta_completa)
            print(f"   - Eliminando archivo temporal: {archivo}")
            temp_eliminados += 1
        except Exception as e:
            print(f"   ❌ Error al eliminar {archivo}: {e}")

print(f"   ✅ Archivos temporales eliminados: {temp_eliminados}")

# 4. Resumen final
print("\n" + "=" * 70)
print("✅ LIMPIEZA COMPLETADA")
print("=" * 70)
print(f"\n📊 Resumen:")
print(f"   - Registros eliminados: {registros_eliminados}")
print(f"   - Archivos huérfanos eliminados: {archivos_eliminados}")
print(f"   - Archivos temporales eliminados: {temp_eliminados}")
print(f"   - Total de elementos limpiados: {registros_eliminados + archivos_eliminados + temp_eliminados}")
print("\n")

# 5. Verificación final
print("🔍 Verificación final:")
total_backups = Backup.objects.count()
print(f"   - Total de backups en BD: {total_backups}")

if os.path.exists(backup_dir):
    archivos_sql = len([f for f in os.listdir(backup_dir) if f.endswith('.sql') or f.endswith('.enc')])
    print(f"   - Total de archivos físicos: {archivos_sql}")

    if total_backups == archivos_sql:
        print(f"   ✅ Sistema sincronizado correctamente")
    else:
        print(f"   ⚠️ Hay {abs(total_backups - archivos_sql)} diferencia(s)")
else:
    print("   ❌ Carpeta de backups no existe")

print("\n")

