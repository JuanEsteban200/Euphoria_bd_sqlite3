#!/usr/bin/env python
"""
Script para verificar el estado de superusuario y crear uno si es necesario
"""
import os
import sys
import django

# Configurar Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from django.contrib.auth.models import User

def verificar_superusuarios():
    """Verifica y muestra información sobre los superusuarios"""
    print("\n" + "="*70)
    print("VERIFICACIÓN DE SUPERUSUARIOS - EUPHORIA")
    print("="*70 + "\n")

    superusuarios = User.objects.filter(is_superuser=True)

    if superusuarios.exists():
        print(f"✅ Se encontraron {superusuarios.count()} superusuario(s):\n")
        for user in superusuarios:
            print(f"   👤 Usuario: {user.username}")
            print(f"      - Email: {user.email or 'No especificado'}")
            print(f"      - Staff: {'Sí' if user.is_staff else 'No'}")
            print(f"      - Activo: {'Sí' if user.is_active else 'No'}")
            print(f"      - Tiene Administrador: {'Sí' if hasattr(user, 'administrador') else 'No'}")
            print()
    else:
        print("❌ No se encontraron superusuarios.\n")
        crear = input("¿Deseas crear un superusuario ahora? (s/n): ").lower().strip()

        if crear == 's':
            print("\n" + "-"*70)
            username = input("Nombre de usuario: ").strip()
            email = input("Email (opcional): ").strip()

            if User.objects.filter(username=username).exists():
                print(f"\n⚠️  El usuario '{username}' ya existe.")
                convertir = input("¿Convertirlo en superusuario? (s/n): ").lower().strip()

                if convertir == 's':
                    user = User.objects.get(username=username)
                    user.is_superuser = True
                    user.is_staff = True
                    user.is_active = True
                    user.save()
                    print(f"\n✅ '{username}' ahora es superusuario.")
            else:
                password = input("Contraseña: ").strip()

                user = User.objects.create_superuser(
                    username=username,
                    email=email or '',
                    password=password
                )
                print(f"\n✅ Superusuario '{username}' creado exitosamente.")

    print("\n" + "="*70)
    print("VERIFICACIÓN DE ACCESO A RESPALDOS")
    print("="*70 + "\n")

    print("📋 Usuarios con acceso a Respaldos:\n")

    # Superusuarios
    superusuarios = User.objects.filter(is_superuser=True, is_active=True)
    if superusuarios.exists():
        print("   ✅ Superusuarios:")
        for user in superusuarios:
            print(f"      - {user.username}")

    print("\n" + "="*70)
    print("\n💡 INSTRUCCIONES:\n")
    print("1. Inicia sesión con un superusuario")
    print("2. Verifica que aparezca 'Respaldo' en el menú lateral")
    print("3. Haz clic en 'Respaldo' para acceder a la funcionalidad")
    print("\n" + "="*70 + "\n")

if __name__ == '__main__':
    try:
        verificar_superusuarios()
    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        import traceback
        traceback.print_exc()

