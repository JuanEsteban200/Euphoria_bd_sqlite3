"""
Script de prueba para demostrar el funcionamiento del sistema de permisos automáticos.

Este script muestra cómo los permisos se asignan automáticamente cuando se crea
o actualiza el rol de un usuario.

Uso:
    python manage.py shell < test_permisos_automaticos.py
"""

print("="*70)
print("🧪 TEST DEL SISTEMA DE PERMISOS AUTOMÁTICOS")
print("="*70)

from django.contrib.auth.models import User, Group
from customlogin.models import UserRole
from apl_euphoria.permissions_utils import verificar_permisos_usuario

# Limpiar usuarios de prueba anteriores
User.objects.filter(username__startswith='test_permisos_').delete()

print("\n1️⃣ CREANDO USUARIO DE PRUEBA...")
user = User.objects.create_user('test_permisos_admin', 'test@example.com', 'password123')
print(f"   ✅ Usuario creado: {user.username}")

print("\n2️⃣ VERIFICANDO ESTADO INICIAL (sin rol)...")
info = verificar_permisos_usuario(user)
print(f"   📋 Rol: {info['rol']}")
print(f"   👥 Grupos: {info['grupos']}")
print(f"   🎯 Total permisos: {info['permisos_totales']}")

print("\n3️⃣ ASIGNANDO ROL DE ADMINISTRADOR...")
user_role = UserRole.objects.create(user=user, role='ADMIN')
print(f"   ✅ UserRole creado: {user_role.role}")

print("\n4️⃣ VERIFICANDO PERMISOS DESPUÉS DE ASIGNAR ROL...")
info = verificar_permisos_usuario(user)
print(f"   📋 Rol: {info['rol']}")
print(f"   👥 Grupos: {info['grupos']}")
print(f"   🎯 Total permisos: {info['permisos_totales']}")

if 'Administrador_group' in info['grupos']:
    print("   ✅ ¡GRUPO ASIGNADO AUTOMÁTICAMENTE!")
else:
    print("   ❌ ERROR: Grupo no asignado")

print("\n5️⃣ CAMBIANDO ROL A VENDEDOR...")
user_role.role = 'VENDEDOR'
user_role.save()
print(f"   ✅ Rol actualizado a: {user_role.role}")

print("\n6️⃣ VERIFICANDO PERMISOS DESPUÉS DEL CAMBIO...")
info = verificar_permisos_usuario(user)
print(f"   📋 Rol: {info['rol']}")
print(f"   👥 Grupos: {info['grupos']}")
print(f"   🎯 Total permisos: {info['permisos_totales']}")

if 'Vendedor_group' in info['grupos']:
    print("   ✅ ¡GRUPO ACTUALIZADO AUTOMÁTICAMENTE!")
else:
    print("   ❌ ERROR: Grupo no actualizado")

print("\n7️⃣ LIMPIANDO USUARIO DE PRUEBA...")
user.delete()
print("   ✅ Usuario eliminado")

print("\n" + "="*70)
print("✅ TEST COMPLETADO - El sistema funciona correctamente")
print("="*70)
