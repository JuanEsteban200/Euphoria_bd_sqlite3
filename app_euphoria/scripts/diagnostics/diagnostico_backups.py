"""
Script de diagnóstico para verificar el módulo de backups
"""
import os
import sys
import django
from pathlib import Path

# Configurar Django
BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.append(str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

print("="*60)
print("DIAGNÓSTICO DEL MÓDULO DE BACKUPS")
print("="*60)

# 1. Verificar modelo
print("\n1. Verificando modelo Backup...")
try:
    from apl_euphoria.models import Backup
    count = Backup.objects.count()
    print(f"   ✓ Modelo importado correctamente")
    print(f"   ✓ Registros en BD: {count}")
except Exception as e:
    print(f"   ✗ Error: {e}")
    sys.exit(1)

# 2. Verificar URLs
print("\n2. Verificando URLs...")
try:
    from django.urls import reverse
    url = reverse('apl_euphoria:backup_lista')
    print(f"   ✓ URL 'backup_lista' existe: {url}")
except Exception as e:
    print(f"   ✗ Error al resolver URL: {e}")
    sys.exit(1)

# 3. Verificar vista
print("\n3. Verificando vista...")
try:
    from apl_euphoria.Views.respaldos.views import BackupListView
    print(f"   ✓ Vista BackupListView importada")
    print(f"   ✓ Template: {BackupListView.template_name}")
except Exception as e:
    print(f"   ✗ Error al importar vista: {e}")
    sys.exit(1)

# 4. Verificar template
print("\n4. Verificando template...")
template_path = os.path.join(BASE_DIR, 'apl_euphoria', 'templates', 'Respaldosbk', 'Listar.html')
if os.path.exists(template_path):
    size = os.path.getsize(template_path)
    print(f"   ✓ Template existe: {template_path}")
    print(f"   ✓ Tamaño: {size} bytes")
else:
    print(f"   ✗ Template NO existe: {template_path}")

# 5. Verificar permisos de administrador
print("\n5. Verificando administradores...")
try:
    from apl_euphoria.models import Administrador
    admin_count = Administrador.objects.count()
    if admin_count > 0:
        print(f"   ✓ Hay {admin_count} administrador(es)")
        for admin in Administrador.objects.all():
            print(f"      - {admin.nombre} (user: {admin.user.username})")
    else:
        print(f"   ⚠ No hay administradores")
except Exception as e:
    print(f"   ✗ Error: {e}")

# 6. Simular request
print("\n6. Simulando request a la vista...")
try:
    from django.test import RequestFactory
    from django.contrib.auth.models import User
    from apl_euphoria.models import Administrador

    factory = RequestFactory()
    request = factory.get('/backups/')

    # Buscar un usuario administrador
    admin = Administrador.objects.first()
    if admin:
        request.user = admin.user
        print(f"   ✓ Usuario de prueba: {admin.user.username}")
        print(f"   ✓ Es administrador: {hasattr(request.user, 'administrador')}")

        # Intentar acceder a la vista
        view = BackupListView.as_view()
        try:
            response = view(request)
            print(f"   ✓ Vista responde con status: {response.status_code}")
        except Exception as e:
            print(f"   ✗ Error al ejecutar vista: {e}")
    else:
        print(f"   ⚠ No hay administradores para probar")

except Exception as e:
    print(f"   ✗ Error en simulación: {e}")

# 7. Verificar directorio de backups
print("\n7. Verificando directorio de backups...")
backup_dir = os.path.join(BASE_DIR, 'backups')
if os.path.exists(backup_dir):
    print(f"   ✓ Directorio existe: {backup_dir}")
    files = os.listdir(backup_dir)
    print(f"   ✓ Archivos en directorio: {len(files)}")
    if files:
        for f in files[:5]:  # Mostrar solo los primeros 5
            print(f"      - {f}")
else:
    print(f"   ⚠ Directorio no existe (se creará al primer backup)")

print("\n" + "="*60)
print("DIAGNÓSTICO COMPLETADO")
print("="*60)

print("\n📝 PRÓXIMOS PASOS:")
print("1. Inicia el servidor: python manage.py runserver")
print("2. Inicia sesión como administrador")
print("3. Ve a: http://localhost:8000/backups/")
print("4. Deberías ver la página de gestión de backups")
print("\nSi ves un error 403 o redirección, verifica que estés autenticado como administrador.")

