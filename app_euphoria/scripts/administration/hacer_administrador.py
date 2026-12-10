"""
Script para convertir tu usuario actual en Administrador.
Ejecutar desde app_euphoria: python scripts/administration/hacer_administrador.py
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

from django.contrib.auth.models import User
from apl_euphoria.models import Administrador

print("="*60)
print("CONVERTIR USUARIO EN ADMINISTRADOR")
print("="*60)
print()

# Mostrar todos los usuarios
print("Usuarios disponibles:")
print()
for i, user in enumerate(User.objects.all(), 1):
    es_admin = hasattr(user, 'administrador')
    es_cliente = hasattr(user, 'cliente')
    es_vendedor = hasattr(user, 'vendedor')

    rol = "Sin rol"
    if es_admin:
        rol = "✓ ADMINISTRADOR"
    elif es_cliente:
        rol = "Cliente"
    elif es_vendedor:
        rol = "Vendedor"

    print(f"{i}. Username: {user.username}")
    print(f"   Nombre: {user.get_full_name() or '(sin nombre)'}")
    print(f"   Email: {user.email or '(sin email)'}")
    print(f"   Rol: {rol}")
    print()

print("="*60)
print()

# Pedir username
username = input("Ingresa el username del usuario que quieres convertir en administrador: ").strip()

if not username:
    print("✗ No ingresaste ningún username")
    sys.exit(1)

try:
    user = User.objects.get(username=username)
except User.DoesNotExist:
    print(f"✗ El usuario '{username}' no existe")
    sys.exit(1)

print()
print(f"Usuario seleccionado: {user.username}")
print()

# Verificar si ya es administrador
if hasattr(user, 'administrador'):
    print("✓ Este usuario YA ES administrador")
    print(f"  Datos del administrador:")
    admin = user.administrador
    print(f"  - Nombre: {admin.nombre}")
    print(f"  - Documento: {admin.tipo_documento} {admin.numero_documento}")
    print(f"  - Teléfono: {admin.telefono}")
    print(f"  - Dirección: {admin.direccion}")
    print()
    print("Ya puedes acceder a: http://localhost:8000/backups/")
    sys.exit(0)

# Pedir datos del administrador
print("Ingresa los datos del administrador:")
print()

nombre = input("Nombre completo: ").strip()
if not nombre:
    nombre = user.get_full_name() or user.username

print()
print("Tipo de documento:")
print("1. CC - Cédula de ciudadanía")
print("2. CE - Cédula de extranjería")
print("3. NIT - NIT")
print("4. PA - Pasaporte")
opcion = input("Selecciona (1-4): ").strip()

tipo_doc_map = {'1': 'CC', '2': 'CE', '3': 'NIT', '4': 'PA'}
tipo_documento = tipo_doc_map.get(opcion, 'CC')

numero_documento = input("Número de documento: ").strip()
if not numero_documento:
    numero_documento = '1234567890'

telefono = input("Teléfono: ").strip()
if not telefono:
    telefono = '3001234567'

direccion = input("Dirección: ").strip()
if not direccion:
    direccion = 'Dirección no especificada'

print()
print("="*60)
print("CREANDO ADMINISTRADOR...")
print("="*60)

try:
    admin = Administrador.objects.create(
        user=user,
        nombre=nombre,
        tipo_documento=tipo_documento,
        numero_documento=numero_documento,
        direccion=direccion,
        telefono=telefono
    )

    print()
    print("✓ ¡ÉXITO! Usuario convertido en administrador")
    print()
    print("Datos del administrador:")
    print(f"  - Nombre: {admin.nombre}")
    print(f"  - Documento: {admin.get_tipo_documento_display()} {admin.numero_documento}")
    print(f"  - Teléfono: {admin.telefono}")
    print(f"  - Dirección: {admin.direccion}")
    print()
    print("="*60)
    print("PRÓXIMOS PASOS:")
    print("="*60)
    print()
    print("1. Recarga la página del navegador (F5)")
    print("2. Verás el enlace 'Respaldo' en el sidebar")
    print("3. Accede a: http://localhost:8000/backups/")
    print()
    print("¡Listo! Ahora puedes gestionar backups.")
    print()

except Exception as e:
    print()
    print(f"✗ Error al crear administrador: {e}")
    sys.exit(1)

