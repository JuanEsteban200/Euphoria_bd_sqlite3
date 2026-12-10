"""
Script de limpieza para eliminar registros duplicados de Cliente
para usuarios que son ADMIN o VENDEDOR.

Uso:
    python manage.py shell < scripts/administration/limpiar_clientes_duplicados.py

O desde el shell de Django:
    python manage.py shell
    >>> exec(open('scripts/administration/limpiar_clientes_duplicados.py').read())
"""

from django.contrib.auth.models import User
from apl_euphoria.models import Cliente, Vendedor, Administrador
from customlogin.models import UserRole

def limpiar_clientes_duplicados():
    """
    Elimina registros de Cliente que pertenecen a usuarios con rol ADMIN o VENDEDOR.
    """
    print("=" * 70)
    print("🧹 INICIANDO LIMPIEZA DE CLIENTES DUPLICADOS")
    print("=" * 70)

    total_eliminados = 0

    # 1. Eliminar clientes de usuarios con rol ADMIN
    print("\n📋 Paso 1: Limpiando clientes de usuarios ADMIN...")
    admins = UserRole.objects.filter(role='ADMIN')
    for user_role in admins:
        user = user_role.user
        clientes = Cliente.objects.filter(user=user)
        count = clientes.count()

        if count > 0:
            print(f"   ⚠️  Usuario: {user.username} (ID: {user.id}) - Rol: ADMIN")
            print(f"       Clientes encontrados: {count}")

            for cliente in clientes:
                print(f"       - Eliminando Cliente ID: {cliente.id_cliente} (Doc: {cliente.numero_documento})")

            clientes.delete()
            total_eliminados += count
            print(f"       ✅ {count} registro(s) eliminado(s)")

    # 2. Eliminar clientes de usuarios con rol VENDEDOR
    print("\n📋 Paso 2: Limpiando clientes de usuarios VENDEDOR...")
    vendedores = UserRole.objects.filter(role='VENDEDOR')
    for user_role in vendedores:
        user = user_role.user
        clientes = Cliente.objects.filter(user=user)
        count = clientes.count()

        if count > 0:
            print(f"   ⚠️  Usuario: {user.username} (ID: {user.id}) - Rol: VENDEDOR")
            print(f"       Clientes encontrados: {count}")

            for cliente in clientes:
                print(f"       - Eliminando Cliente ID: {cliente.id_cliente} (Doc: {cliente.numero_documento})")

            clientes.delete()
            total_eliminados += count
            print(f"       ✅ {count} registro(s) eliminado(s)")

    # 3. Eliminar clientes de usuarios que tienen perfil de Vendedor
    print("\n📋 Paso 3: Limpiando clientes de usuarios con perfil Vendedor...")
    for vendedor in Vendedor.objects.all():
        user = vendedor.user
        clientes = Cliente.objects.filter(user=user)
        count = clientes.count()

        if count > 0:
            print(f"   ⚠️  Usuario: {user.username} (ID: {user.id}) - Tiene perfil Vendedor")
            print(f"       Clientes encontrados: {count}")

            for cliente in clientes:
                print(f"       - Eliminando Cliente ID: {cliente.id_cliente} (Doc: {cliente.numero_documento})")

            clientes.delete()
            total_eliminados += count
            print(f"       ✅ {count} registro(s) eliminado(s)")

    # 4. Eliminar clientes de usuarios que tienen perfil de Administrador
    print("\n📋 Paso 4: Limpiando clientes de usuarios con perfil Administrador...")
    for admin in Administrador.objects.all():
        user = admin.user
        clientes = Cliente.objects.filter(user=user)
        count = clientes.count()

        if count > 0:
            print(f"   ⚠️  Usuario: {user.username} (ID: {user.id}) - Tiene perfil Administrador")
            print(f"       Clientes encontrados: {count}")

            for cliente in clientes:
                print(f"       - Eliminando Cliente ID: {cliente.id_cliente} (Doc: {cliente.numero_documento})")

            clientes.delete()
            total_eliminados += count
            print(f"       ✅ {count} registro(s) eliminado(s)")

    # 5. Resumen final
    print("\n" + "=" * 70)
    print("📊 RESUMEN DE LIMPIEZA")
    print("=" * 70)
    print(f"Total de registros de Cliente eliminados: {total_eliminados}")

    # Verificación
    print("\n📋 Estado actual de la base de datos:")
    print(f"   - Total UserRole ADMIN: {UserRole.objects.filter(role='ADMIN').count()}")
    print(f"   - Total UserRole VENDEDOR: {UserRole.objects.filter(role='VENDEDOR').count()}")
    print(f"   - Total UserRole CLIENTE: {UserRole.objects.filter(role='CLIENTE').count()}")
    print(f"   - Total Administrador: {Administrador.objects.count()}")
    print(f"   - Total Vendedor: {Vendedor.objects.count()}")
    print(f"   - Total Cliente: {Cliente.objects.count()}")

    # Verificar que no haya conflictos
    print("\n🔍 Verificando conflictos restantes...")
    conflictos = 0

    for user_role in UserRole.objects.filter(role__in=['ADMIN', 'VENDEDOR']):
        user = user_role.user
        if Cliente.objects.filter(user=user).exists():
            print(f"   ⚠️  CONFLICTO: Usuario {user.username} tiene rol {user_role.role} pero aún tiene Cliente")
            conflictos += 1

    if conflictos == 0:
        print("   ✅ No se encontraron conflictos")
    else:
        print(f"   ❌ Se encontraron {conflictos} conflictos")

    print("\n" + "=" * 70)
    if total_eliminados > 0:
        print("✅ LIMPIEZA COMPLETADA EXITOSAMENTE")
    else:
        print("ℹ️  No se encontraron registros para limpiar")
    print("=" * 70)


# Ejecutar el script
if __name__ == '__main__':
    try:
        limpiar_clientes_duplicados()
    except Exception as e:
        print(f"\n❌ ERROR durante la limpieza: {e}")
        import traceback
        traceback.print_exc()

