"""
Comando para verificar el estado de los permisos de los usuarios.

Este comando muestra información detallada sobre los roles, grupos y permisos
asignados a los usuarios del sistema.

Uso:
    python manage.py verificar_permisos_sistema
    python manage.py verificar_permisos_sistema --usuario admin
    python manage.py verificar_permisos_sistema --rol ADMIN
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from customlogin.models import UserRole
from apl_euphoria.permissions_utils import verificar_permisos_usuario


class Command(BaseCommand):
    help = 'Verifica el estado de los permisos del sistema'

    def add_arguments(self, parser):
        parser.add_argument(
            '--usuario',
            type=str,
            help='Verifica los permisos de un usuario específico'
        )
        parser.add_argument(
            '--rol',
            type=str,
            choices=['ADMIN', 'VENDEDOR', 'CLIENTE', 'PROVEEDOR'],
            help='Verifica los usuarios de un rol específico'
        )

    def handle(self, *args, **options):
        usuario_especifico = options.get('usuario')
        rol_especifico = options.get('rol')

        self.stdout.write('='*70)
        self.stdout.write(self.style.SUCCESS('🔍 VERIFICACIÓN DE PERMISOS DEL SISTEMA'))
        self.stdout.write('='*70 + '\n')

        if usuario_especifico:
            self._verificar_usuario_especifico(usuario_especifico)
        elif rol_especifico:
            self._verificar_usuarios_por_rol(rol_especifico)
        else:
            self._verificar_sistema_completo()

    def _verificar_usuario_especifico(self, username):
        """Verifica los permisos de un usuario específico"""
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'❌ Usuario "{username}" no encontrado'))
            return

        info = verificar_permisos_usuario(user)

        self.stdout.write(self.style.SUCCESS(f'👤 Usuario: {info["username"]}'))
        self.stdout.write(f'   📋 Rol: {info["rol"]}')
        self.stdout.write(f'   👥 Grupos: {", ".join(info["grupos"]) if info["grupos"] else "ninguno"}')
        self.stdout.write(f'   🔑 Permisos directos: {info["permisos_directos"]}')
        self.stdout.write(f'   📦 Permisos por grupo: {info["permisos_por_grupo"]}')
        self.stdout.write(f'   🎯 Total permisos: {info["permisos_totales"]}')
        self.stdout.write(f'   🛡️  Staff: {"Sí" if info["es_staff"] else "No"}')
        self.stdout.write(f'   ⭐ Superusuario: {"Sí" if info["es_superuser"] else "No"}')

        # Mostrar los grupos con sus permisos
        if user.groups.exists():
            self.stdout.write('\n   📚 Detalles de grupos:')
            for grupo in user.groups.all():
                perms = grupo.permissions.count()
                self.stdout.write(f'      • {grupo.name}: {perms} permisos')

    def _verificar_usuarios_por_rol(self, rol):
        """Verifica todos los usuarios de un rol específico"""
        user_roles = UserRole.objects.filter(role=rol).select_related('user')

        if not user_roles.exists():
            self.stdout.write(self.style.WARNING(f'⚠️  No hay usuarios con rol {rol}'))
            return

        self.stdout.write(self.style.SUCCESS(f'📊 Usuarios con rol {rol}:'))
        self.stdout.write(f'   Total: {user_roles.count()}\n')

        for user_role in user_roles:
            info = verificar_permisos_usuario(user_role.user)
            grupos_str = ", ".join(info["grupos"]) if info["grupos"] else "❌ sin grupo"

            if info["grupos"]:
                self.stdout.write(self.style.SUCCESS(f'   ✅ {info["username"]}'))
            else:
                self.stdout.write(self.style.ERROR(f'   ❌ {info["username"]}'))

            self.stdout.write(f'      Grupos: {grupos_str}')
            self.stdout.write(f'      Permisos: {info["permisos_totales"]}\n')

    def _verificar_sistema_completo(self):
        """Verifica el estado completo del sistema de permisos"""

        # 1. Verificar grupos existentes
        self.stdout.write(self.style.SUCCESS('📚 GRUPOS DEL SISTEMA:'))
        grupos = Group.objects.all()

        if not grupos.exists():
            self.stdout.write(self.style.ERROR('   ❌ No hay grupos creados'))
            self.stdout.write(self.style.WARNING('   💡 Ejecuta: python manage.py cargar_permisos_grupos\n'))
        else:
            for grupo in grupos:
                perms = grupo.permissions.count()
                usuarios = grupo.user_set.count()
                self.stdout.write(f'   • {grupo.name}:')
                self.stdout.write(f'      - Permisos: {perms}')
                self.stdout.write(f'      - Usuarios: {usuarios}')

        # 2. Verificar distribución de roles
        self.stdout.write('\n' + self.style.SUCCESS('👥 DISTRIBUCIÓN DE ROLES:'))
        roles_stats = {}
        for rol_code, rol_name in UserRole.ROLE_CHOICES:
            count = UserRole.objects.filter(role=rol_code).count()
            roles_stats[rol_code] = count
            self.stdout.write(f'   • {rol_name}: {count} usuarios')

        # 3. Verificar usuarios sin grupo
        self.stdout.write('\n' + self.style.SUCCESS('🔍 USUARIOS SIN GRUPO ASIGNADO:'))
        usuarios_sin_grupo = User.objects.filter(groups__isnull=True).exclude(is_superuser=True)

        if usuarios_sin_grupo.exists():
            self.stdout.write(self.style.WARNING(f'   ⚠️  {usuarios_sin_grupo.count()} usuarios sin grupo:'))
            for user in usuarios_sin_grupo[:10]:  # Mostrar máximo 10
                try:
                    user_role = UserRole.objects.get(user=user)
                    self.stdout.write(f'      • {user.username} (Rol: {user_role.role})')
                except UserRole.DoesNotExist:
                    self.stdout.write(f'      • {user.username} (❌ Sin UserRole)')

            if usuarios_sin_grupo.count() > 10:
                self.stdout.write(f'      ... y {usuarios_sin_grupo.count() - 10} más')

            self.stdout.write(self.style.WARNING('\n   💡 Ejecuta: python manage.py sincronizar_permisos_usuarios'))
        else:
            self.stdout.write(self.style.SUCCESS('   ✅ Todos los usuarios tienen grupo asignado'))

        # 4. Verificar inconsistencias
        self.stdout.write('\n' + self.style.SUCCESS('⚠️  VERIFICACIÓN DE INCONSISTENCIAS:'))
        inconsistencias = 0

        for user_role in UserRole.objects.select_related('user').all():
            user = user_role.user
            grupos_esperados = {
                'ADMIN': 'Administrador_group',
                'VENDEDOR': 'Vendedor_group',
                'CLIENTE': 'Cliente_group',
                'PROVEEDOR': 'Proveedor_group',
            }

            grupo_esperado = grupos_esperados.get(user_role.role)
            if grupo_esperado:
                if not user.groups.filter(name=grupo_esperado).exists():
                    if inconsistencias == 0:
                        self.stdout.write(self.style.ERROR('   ❌ Usuarios con rol pero sin grupo correcto:'))
                    self.stdout.write(f'      • {user.username}: rol={user_role.role}, grupo esperado={grupo_esperado}')
                    inconsistencias += 1

        if inconsistencias == 0:
            self.stdout.write(self.style.SUCCESS('   ✅ No se encontraron inconsistencias'))
        else:
            self.stdout.write(self.style.WARNING(f'\n   💡 Ejecuta: python manage.py sincronizar_permisos_usuarios'))

        self.stdout.write('\n' + '='*70)
        self.stdout.write(self.style.SUCCESS('✅ Verificación completada'))
        self.stdout.write('='*70)
