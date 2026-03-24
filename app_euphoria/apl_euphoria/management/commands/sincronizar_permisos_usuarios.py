"""
Comando para sincronizar los grupos de permisos de todos los usuarios según sus roles.

Este comando actualiza los grupos de Django para todos los usuarios que tienen un UserRole asignado,
asegurando que cada usuario tenga los permisos correctos según su rol.

Uso:
    python manage.py sincronizar_permisos_usuarios
    python manage.py sincronizar_permisos_usuarios --verbose
"""
from django.core.management.base import BaseCommand, CommandError
from customlogin.models import UserRole
from apl_euphoria.permissions_utils import sincronizar_permisos_usuario, verificar_permisos_usuario


class Command(BaseCommand):
    help = 'Sincroniza los grupos de permisos de todos los usuarios según sus roles'

    def add_arguments(self, parser):
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Muestra información detallada de cada usuario'
        )
        parser.add_argument(
            '--strict',
            action='store_true',
            help='Falla el comando si algun usuario no se pudo sincronizar'
        )

    def handle(self, *args, **options):
        verbose = options.get('verbose', False)
        strict = options.get('strict', False)

        self.stdout.write('='*60)
        self.stdout.write(self.style.SUCCESS('🔐 SINCRONIZACIÓN DE PERMISOS POR ROL'))
        self.stdout.write('='*60 + '\n')

        # Obtener todos los UserRole
        user_roles = UserRole.objects.select_related('user').all()
        total = user_roles.count()

        if total == 0:
            self.stdout.write(self.style.WARNING('⚠️  No hay usuarios con roles asignados'))
            return

        self.stdout.write(f'📊 Total de usuarios a procesar: {total}\n')

        exitosos = 0
        fallidos = 0
        sin_rol = 0

        for user_role in user_roles:
            user = user_role.user

            # Verificar permisos antes
            if verbose:
                self.stdout.write(f'\n👤 Usuario: {user.username}')
                self.stdout.write(f'   Rol actual: {user_role.role}')
                info_antes = verificar_permisos_usuario(user)
                self.stdout.write(f'   Grupos antes: {", ".join(info_antes.get("grupos", [])) or "ninguno"}')

            # Sincronizar permisos
            if user_role.role == 'SIN_ROL':
                sin_rol += 1
                if verbose:
                    self.stdout.write(self.style.WARNING('   ⚠️  Sin rol asignado, omitiendo...'))
                continue

            exito = sincronizar_permisos_usuario(user)

            if exito:
                exitosos += 1
                # Verificar permisos después
                if verbose:
                    info_despues = verificar_permisos_usuario(user)
                    self.stdout.write(self.style.SUCCESS(f'   ✅ Grupos después: {", ".join(info_despues.get("grupos", []))}'))
                    self.stdout.write(self.style.SUCCESS(f'   📦 Permisos totales: {info_despues.get("permisos_totales", 0)}'))
                else:
                    self.stdout.write(self.style.SUCCESS(f'   ✅ {user.username} → {user_role.role}'))
            else:
                fallidos += 1
                self.stdout.write(self.style.ERROR(f'   ❌ Error al sincronizar {user.username}'))

        # Resumen final
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('📈 RESUMEN DE LA SINCRONIZACIÓN:'))
        self.stdout.write(self.style.SUCCESS(f'   • Total procesados: {total}'))
        self.stdout.write(self.style.SUCCESS(f'   • Exitosos: {exitosos}'))

        if fallidos > 0:
            self.stdout.write(self.style.ERROR(f'   • Fallidos: {fallidos}'))
        else:
            self.stdout.write(self.style.SUCCESS(f'   • Fallidos: {fallidos}'))

        if sin_rol > 0:
            self.stdout.write(self.style.WARNING(f'   • Sin rol: {sin_rol}'))

        self.stdout.write('='*60 + '\n')

        if exitosos == total - sin_rol and fallidos == 0:
            self.stdout.write(self.style.SUCCESS('🎉 Sincronización completada exitosamente'))
        elif fallidos > 0:
            self.stdout.write(self.style.WARNING('⚠️  Sincronización completada con errores'))
        else:
            self.stdout.write(self.style.SUCCESS('✅ Sincronización completada'))

        if strict and fallidos > 0:
            raise CommandError(
                f'Sincronización con errores: {fallidos} usuario(s) no se pudieron procesar.'
            )

