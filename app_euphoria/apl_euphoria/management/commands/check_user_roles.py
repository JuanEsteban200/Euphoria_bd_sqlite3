"""
Script para verificar el estado actual de los roles de usuarios
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from customlogin.models import UserRole
from apl_euphoria.models import Administrador, Vendedor, Cliente


class Command(BaseCommand):
    help = 'Muestra un reporte detallado del estado de roles de usuarios'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('='*70))
        self.stdout.write(self.style.SUCCESS('REPORTE DE ROLES DE USUARIOS'))
        self.stdout.write(self.style.SUCCESS('='*70))

        # Estadísticas generales
        total_users = User.objects.count()
        total_roles = UserRole.objects.count()

        admins_count = Administrador.objects.count()
        vendedores_count = Vendedor.objects.count()
        clientes_count = Cliente.objects.count()

        self.stdout.write('\n📊 ESTADÍSTICAS GENERALES:')
        self.stdout.write(f"  Total usuarios en sistema: {total_users}")
        self.stdout.write(f"  Total roles asignados: {total_roles}")
        self.stdout.write(f"  Usuarios sin rol: {total_users - total_roles}")
        self.stdout.write(f"  Administradores: {admins_count}")
        self.stdout.write(f"  Vendedores: {vendedores_count}")
        self.stdout.write(f"  Clientes: {clientes_count}")

        # Conteo por tipo de rol
        roles_count = UserRole.objects.values('role').annotate(
            total=__import__('django.db.models', fromlist=['Count']).Count('role')
        )

        self.stdout.write('\n📈 DISTRIBUCIÓN DE ROLES:')
        for item in roles_count:
            self.stdout.write(f"  {item['role']}: {item['total']}")

        # Verificar inconsistencias
        self.stdout.write('\n' + self.style.WARNING('='*70))
        self.stdout.write(self.style.WARNING('VERIFICACIÓN DE INCONSISTENCIAS'))
        self.stdout.write(self.style.WARNING('='*70))

        inconsistencias = 0

        # 1. Administradores con rol incorrecto
        self.stdout.write('\n👤 ADMINISTRADORES:')
        for admin in Administrador.objects.select_related('user').all():
            try:
                user_role = admin.user.role
                if user_role.role != 'ADMIN':
                    inconsistencias += 1
                    self.stdout.write(
                        self.style.ERROR(
                            f"  ❌ {admin.user.username} (ID:{admin.user.id}) - "
                            f"Rol actual: {user_role.role} | Esperado: ADMIN"
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.SUCCESS(f"  ✓ {admin.user.username} - Rol correcto: ADMIN")
                    )
            except UserRole.DoesNotExist:
                inconsistencias += 1
                self.stdout.write(
                    self.style.ERROR(f"  ❌ {admin.user.username} - SIN ROL ASIGNADO")
                )

        # 2. Vendedores con rol incorrecto
        self.stdout.write('\n🛍️ VENDEDORES:')
        for vendedor in Vendedor.objects.select_related('user').all():
            try:
                user_role = vendedor.user.role
                if user_role.role != 'VENDEDOR':
                    inconsistencias += 1
                    self.stdout.write(
                        self.style.ERROR(
                            f"  ❌ {vendedor.user.username} (ID:{vendedor.user.id}) - "
                            f"Rol actual: {user_role.role} | Esperado: VENDEDOR"
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.SUCCESS(f"  ✓ {vendedor.user.username} - Rol correcto: VENDEDOR")
                    )
            except UserRole.DoesNotExist:
                inconsistencias += 1
                self.stdout.write(
                    self.style.ERROR(f"  ❌ {vendedor.user.username} - SIN ROL ASIGNADO")
                )

        # 3. Clientes con rol incorrecto
        self.stdout.write('\n🙋 CLIENTES:')
        clientes_mostrados = 0
        for cliente in Cliente.objects.select_related('user').all():
            try:
                user_role = cliente.user.role
                if user_role.role != 'CLIENTE':
                    inconsistencias += 1
                    self.stdout.write(
                        self.style.ERROR(
                            f"  ❌ {cliente.user.username} (ID:{cliente.user.id}) - "
                            f"Rol actual: {user_role.role} | Esperado: CLIENTE"
                        )
                    )
                    clientes_mostrados += 1
                elif clientes_mostrados < 5:  # Mostrar solo los primeros 5 correctos
                    self.stdout.write(
                        self.style.SUCCESS(f"  ✓ {cliente.user.username} - Rol correcto: CLIENTE")
                    )
                    clientes_mostrados += 1
            except UserRole.DoesNotExist:
                inconsistencias += 1
                self.stdout.write(
                    self.style.ERROR(f"  ❌ {cliente.user.username} - SIN ROL ASIGNADO")
                )
                clientes_mostrados += 1

        if clientes_count > 5:
            self.stdout.write(f"  ... y {clientes_count - clientes_mostrados} clientes más")

        # 4. Usuarios sin perfil asociado
        self.stdout.write('\n❓ USUARIOS SIN PERFIL:')
        usuarios_sin_perfil = []
        for user in User.objects.all():
            tiene_perfil = (
                hasattr(user, 'administrador') or
                hasattr(user, 'vendedor') or
                hasattr(user, 'cliente')
            )
            if not tiene_perfil:
                usuarios_sin_perfil.append(user)

        if usuarios_sin_perfil:
            for user in usuarios_sin_perfil:
                try:
                    rol = user.role.get_role_display()
                    self.stdout.write(f"  ⚠ {user.username} (ID:{user.id}) - Rol: {rol}")
                except UserRole.DoesNotExist:
                    self.stdout.write(f"  ⚠ {user.username} (ID:{user.id}) - SIN ROL")
        else:
            self.stdout.write(self.style.SUCCESS("  ✓ Todos los usuarios tienen perfil asociado"))

        # Resumen final
        self.stdout.write('\n' + '='*70)
        if inconsistencias > 0:
            self.stdout.write(
                self.style.ERROR(
                    f'⚠️  TOTAL INCONSISTENCIAS ENCONTRADAS: {inconsistencias}'
                )
            )
            self.stdout.write(
                self.style.WARNING(
                    '\n💡 Para corregir estas inconsistencias, ejecuta:'
                )
            )
            self.stdout.write(
                self.style.WARNING('   python manage.py fix_user_roles')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('✅ TODOS LOS ROLES ESTÁN CORRECTAMENTE ASIGNADOS')
            )

        self.stdout.write('='*70 + '\n')

