"""
Script de prueba para verificar que el acceso al rol del usuario funciona correctamente
"""

from django.contrib.auth.models import User
from customlogin.models import UserRole

def test_user_role_access():
    """
    Prueba que simula el acceso al rol del usuario como en el template
    """
    print("=" * 60)
    print("TEST: Acceso al rol del usuario")
    print("=" * 60)

    # Obtener todos los usuarios
    users = User.objects.all()[:5]  # Primeros 5 usuarios

    for user in users:
        print(f"\n👤 Usuario: {user.username}")
        print(f"   Email: {user.email}")

        # Verificar si tiene rol (como en el template: {% if user.role %})
        if hasattr(user, 'role'):
            try:
                role_obj = user.role  # Acceso usando related_name='role'
                role_display = role_obj.get_role_display()  # Método automático de Django
                print(f"   ✅ Rol: {role_display} ({role_obj.role})")
            except UserRole.DoesNotExist:
                print(f"   ⚠️  No tiene UserRole asignado")
        else:
            print(f"   ❌ No tiene relación 'role'")

    print("\n" + "=" * 60)
    print("TEST COMPLETADO")
    print("=" * 60)

if __name__ == '__main__':
    import os
    import django

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
    django.setup()

    test_user_role_access()

