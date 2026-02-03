"""
Script de prueba para verificar que las URLs de backups funcionan correctamente
"""
import os
import sys
import django

# Configurar Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from django.urls import reverse

print("=" * 60)
print("🔍 VERIFICANDO URLs DE BACKUPS")
print("=" * 60)

# IDs de ejemplo
backup_id = 1

try:
    # Probar URL de listar
    url_lista = reverse('apl_euphoria:backup_lista')
    print(f"✅ Lista de backups: {url_lista}")

    # Probar URL de crear
    url_crear = reverse('apl_euphoria:backup_crear')
    print(f"✅ Crear backup: {url_crear}")

    # Probar URL de eliminar
    url_eliminar = reverse('apl_euphoria:backup_eliminar', args=[backup_id])
    print(f"✅ Eliminar backup: {url_eliminar}")

    # Probar URL de restaurar
    url_restaurar = reverse('apl_euphoria:backup_restaurar', args=[backup_id])
    print(f"✅ Restaurar backup: {url_restaurar}")

    # Probar URL de cambiar estado
    url_cambiar = reverse('apl_euphoria:backup_cambiar_estado', args=[backup_id])
    print(f"✅ Cambiar estado: {url_cambiar}")

    # Probar URL de descargar
    url_descargar = reverse('apl_euphoria:backup_descargar', args=[backup_id])
    print(f"✅ Descargar backup: {url_descargar}")

    # Probar URL de subir
    url_subir = reverse('apl_euphoria:backup_subir')
    print(f"✅ Subir backup: {url_subir}")

    # Probar URL de limpiar
    url_limpiar = reverse('apl_euphoria:backup_limpiar')
    print(f"✅ Limpiar antiguos: {url_limpiar}")

    print("\n" + "=" * 60)
    print("✅ TODAS LAS URLs SE GENERAN CORRECTAMENTE")
    print("=" * 60)

except Exception as e:
    print("\n" + "=" * 60)
    print(f"❌ ERROR AL GENERAR URLs: {e}")
    print("=" * 60)
    sys.exit(1)
