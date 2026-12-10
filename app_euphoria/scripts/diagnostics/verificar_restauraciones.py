"""
Script para verificar que el sistema de restauraciones está correctamente configurado
"""
import os
import sys
import django

# Configurar Django
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(BASE_DIR)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from apl_euphoria.models import Backup, RestauracionPendiente
from django.urls import reverse

print("=" * 80)
print("🔍 VERIFICACIÓN DEL SISTEMA DE RESTAURACIONES")
print("=" * 80)

# 1. Verificar modelo RestauracionPendiente
print("\n1️⃣ Verificando modelo RestauracionPendiente...")
try:
    total = RestauracionPendiente.objects.count()
    pendientes = RestauracionPendiente.objects.filter(estado='P').count()
    print(f"   ✅ Modelo existe")
    print(f"   📊 Total restauraciones: {total}")
    print(f"   ⏳ Pendientes: {pendientes}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# 2. Verificar URLs
print("\n2️⃣ Verificando URLs configuradas...")
try:
    urls = [
        ('backup_lista', []),
        ('backup_restaurar', [1]),
        ('restauraciones_pendientes', []),
        ('aceptar_restauracion', [1]),
        ('cancelar_restauracion', [1]),
    ]

    for name, args in urls:
        try:
            url = reverse(f'apl_euphoria:{name}', args=args)
            print(f"   ✅ {name:30} → {url}")
        except Exception as e:
            print(f"   ❌ {name:30} → ERROR: {e}")
except Exception as e:
    print(f"   ❌ Error al verificar URLs: {e}")

# 3. Verificar templates
print("\n3️⃣ Verificando templates...")
templates = [
    'apl_euphoria/templates/Respaldosbk/Listar.html',
    'apl_euphoria/templates/Respaldosbk/validar_restauracion.html',
    'apl_euphoria/templates/Respaldosbk/restauraciones_pendientes.html',
]

for template in templates:
    path = os.path.join(BASE_DIR, template)
    if os.path.exists(path):
        size = os.path.getsize(path)
        print(f"   ✅ {os.path.basename(template):35} ({size:,} bytes)")
    else:
        print(f"   ❌ {os.path.basename(template):35} NO EXISTE")

# 4. Verificar vistas
print("\n4️⃣ Verificando vistas importadas...")
try:
    from apl_euphoria.Views.respaldos.views import (
        BackupListView,
        restaurar_backup,
        restauraciones_pendientes_lista,
        aceptar_restauracion,
        cancelar_restauracion
    )
    print(f"   ✅ BackupListView")
    print(f"   ✅ restaurar_backup")
    print(f"   ✅ restauraciones_pendientes_lista")
    print(f"   ✅ aceptar_restauracion")
    print(f"   ✅ cancelar_restauracion")
except ImportError as e:
    print(f"   ❌ Error al importar vistas: {e}")

# 5. Verificar BackupManager
print("\n5️⃣ Verificando BackupManager...")
try:
    from apl_euphoria.backup_utils import RespaldoManager

    metodos = [
        'crear_backup_completo',
        'restaurar_backup',
        'validar_backup_completo',
    ]

    for metodo in metodos:
        if hasattr(BackupManager, metodo):
            print(f"   ✅ BackupManager.{metodo}")
        else:
            print(f"   ❌ BackupManager.{metodo} NO EXISTE")
except ImportError as e:
    print(f"   ❌ Error al importar BackupManager: {e}")

# 6. Verificar backups disponibles
print("\n6️⃣ Verificando backups en la base de datos...")
try:
    total_backups = Backup.objects.count()
    completados = Backup.objects.filter(estado='C').count()
    encriptados = Backup.objects.filter(encriptado=True).count()

    print(f"   📦 Total backups: {total_backups}")
    print(f"   ✅ Completados: {completados}")
    print(f"   🔒 Encriptados: {encriptados}")

    if total_backups > 0:
        ultimo = Backup.objects.order_by('-fecha_creacion').first()
        print(f"   📅 Último backup: {ultimo.nombre_archivo}")
        print(f"      Versión: v{ultimo.version}")
        print(f"      Estado: {ultimo.get_estado_display()}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# 7. Verificar MySQL
print("\n7️⃣ Verificando MySQL disponible...")
import shutil
mysql_path = shutil.which('mysql')
if mysql_path:
    print(f"   ✅ MySQL encontrado: {mysql_path}")
else:
    print(f"   ⚠️ MySQL no encontrado en PATH")
    print(f"      Búscalo manualmente en: C:\\xampp\\mysql\\bin\\mysql.exe")

print("\n" + "=" * 80)
print("✅ VERIFICACIÓN COMPLETA")
print("=" * 80)

print("\n📋 PRÓXIMOS PASOS PARA PROBAR:")
print("1. Ve a http://localhost:8000/gestion/backups/")
print("2. Clic en botón 'Restaurar' de cualquier backup")
print("3. Completa el formulario de validación")
print("4. Serás redirigido a /gestion/backups/restauraciones-pendientes/")
print("5. Haz clic en 'ACEPTAR' para ejecutar la restauración")
print("\n⚠️ IMPORTANTE: La restauración NO se ejecuta automáticamente.")
print("   Debes ir a 'Restauraciones Pendientes' y hacer clic en 'ACEPTAR'")

