"""
Script automático para convertir el primer usuario en Administrador
"""

import os
import sys
import django
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.append(str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from django.contrib.auth.models import User
from apl_euphoria.models import Administrador

print("="*60)
print("CONVERSIÓN AUTOMÁTICA A ADMINISTRADOR")
print("="*60)
print()

# Buscar primer usuario que no sea administrador
usuarios = User.objects.all()

if not usuarios.exists():
    print("✗ No hay usuarios en el sistema")
    print("  Crea un usuario primero con: python manage.py createsuperuser")
    sys.exit(1)

print("Usuarios encontrados:")
print()

for user in usuarios:
    es_admin = hasattr(user, 'administrador')
    es_cliente = hasattr(user, 'cliente')
    es_vendedor = hasattr(user, 'vendedor')

    rol = []
    if es_admin:
        rol.append("✓ ADMINISTRADOR")
    if es_cliente:
        rol.append("Cliente")
    if es_vendedor:
        rol.append("Vendedor")
    if not rol:
        rol.append("Sin rol")

    print(f"- {user.username} ({', '.join(rol)})")

print()

# Buscar primer usuario sin rol de administrador
usuario_objetivo = None
for user in usuarios:
    if not hasattr(user, 'administrador'):
        usuario_objetivo = user
        break

if not usuario_objetivo:
    print("✓ TODOS los usuarios ya son administradores")
    print()
    print("Administradores existentes:")
    for admin in Administrador.objects.all():
        print(f"  - {admin.nombre} (username: {admin.user.username})")
    print()
    print("Usa cualquiera de estos usuarios para acceder a:")
    print("http://localhost:8000/backups/")
    sys.exit(0)

print(f"Convirtiendo a '{usuario_objetivo.username}' en administrador...")
print()

try:
    # Crear administrador
    admin = Administrador.objects.create(
        user=usuario_objetivo,
        nombre=usuario_objetivo.get_full_name() or usuario_objetivo.username,
        tipo_documento='CC',
        numero_documento=f'{usuario_objetivo.id}234567',  # Número único basado en ID
        direccion='Dirección administrativa',
        telefono='3001234567'
    )

    print("✓ ¡ÉXITO! Usuario convertido en administrador")
    print()
    print(f"Username: {usuario_objetivo.username}")
    print(f"Nombre: {admin.nombre}")
    print(f"Documento: {admin.tipo_documento} {admin.numero_documento}")
    print()
    print("="*60)
    print("AHORA PUEDES:")
    print("="*60)
    print()
    print(f"1. Inicia sesión con: {usuario_objetivo.username}")
    print("2. Recarga la página (F5)")
    print("3. Verás 'Respaldo' en el sidebar")
    print("4. Accede a: http://localhost:8000/backups/")
    print()

except Exception as e:
    print(f"✗ Error: {e}")

    # Si el error es por número de documento duplicado, intentar con otro
    if 'numero_documento' in str(e).lower():
        print()
        print("Reintentando con otro número de documento...")
        try:
            import random
            admin = Administrador.objects.create(
                user=usuario_objetivo,
                nombre=usuario_objetivo.get_full_name() or usuario_objetivo.username,
                tipo_documento='CC',
                numero_documento=f'{random.randint(100000000, 999999999)}',
                direccion='Dirección administrativa',
                telefono='3001234567'
            )
            print("✓ Administrador creado exitosamente")
        except Exception as e2:
            print(f"✗ Error al reintentar: {e2}")
            sys.exit(1)

