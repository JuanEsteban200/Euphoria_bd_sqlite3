"""
Script simple para probar acceso al módulo de backups
"""
print("Probando acceso al módulo de backups...")
print()

# Test 1: Importar modelo
try:
    import os
    import sys
    import django
    from pathlib import Path

    BASE_DIR = Path(__file__).resolve().parents[2]
    sys.path.append(str(BASE_DIR))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
    django.setup()

    from apl_euphoria.models import Backup
    print("✓ Modelo Backup importado correctamente")
except Exception as e:
    print(f"✗ Error al importar modelo: {e}")
    sys.exit(1)

# Test 2: Verificar URL
try:
    from django.urls import reverse
    url = reverse('apl_euphoria:backup_lista')
    print(f"✓ URL configurada: {url}")
except Exception as e:
    print(f"✗ Error en URL: {e}")
    sys.exit(1)

# Test 3: Verificar Vista
try:
    from apl_euphoria.Views.respaldos.views import BackupListView
    print(f"✓ Vista importada: BackupListView")
except Exception as e:
    print(f"✗ Error al importar vista: {e}")
    sys.exit(1)

# Test 4: Verificar Template
try:
    template_path = os.path.join(BASE_DIR, 'apl_euphoria', 'templates', 'Respaldosbk', 'Listar.html')
    if os.path.exists(template_path):
        print(f"✓ Template encontrado")
    else:
        print(f"✗ Template no encontrado")
        sys.exit(1)
except Exception as e:
    print(f"✗ Error: {e}")
    sys.exit(1)

# Test 5: Contar backups
try:
    count = Backup.objects.count()
    print(f"✓ Backups en BD: {count}")
except Exception as e:
    print(f"✗ Error al contar backups: {e}")

# Test 6: Verificar administradores
try:
    from apl_euphoria.models import Administrador
    admin_count = Administrador.objects.count()
    print(f"✓ Administradores: {admin_count}")

    if admin_count > 0:
        print()
        print("Administradores disponibles:")
        for admin in Administrador.objects.all():
            print(f"  - {admin.nombre} (username: {admin.user.username})")
    else:
        print()
        print("⚠️  NO HAY ADMINISTRADORES")
        print("   Crea un administrador para usar el módulo de backups")
except Exception as e:
    print(f"✗ Error: {e}")

print()
print("="*60)
print("VERIFICACIÓN COMPLETADA")
print("="*60)
print()
print("INSTRUCCIONES:")
print("1. Asegúrate de que el servidor esté corriendo:")
print("   python manage.py runserver")
print()
print("2. Inicia sesión como ADMINISTRADOR (no cliente/vendedor)")
print()
print("3. Ve a:")
print("   http://localhost:8000/backups/")
print()
print("4. Deberías ver la página de 'Gestión de Copias de Seguridad'")
print()

