"""
Script para corregir roles de usuarios existentes en el sistema
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from customlogin.models import UserRole
from apl_euphoria.models import Administrador, Vendedor, Cliente


class Command(BaseCommand):
    help = 'Corrige los roles de usuarios existentes basándose en sus perfiles'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Iniciando corrección de roles...'))

        usuarios_corregidos = 0
        usuarios_creados = 0

        # 1. Corregir Administradores
        administradores = Administrador.objects.select_related('user').all()
        for admin in administradores:
            user = admin.user
            user_role, created = UserRole.objects.get_or_create(user=user)

            if created:
                usuarios_creados += 1
                self.stdout.write(f"✓ Rol creado para administrador: {user.username}")

            if user_role.role != 'ADMIN':
                user_role.role = 'ADMIN'
                user_role.save()
                usuarios_corregidos += 1
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Rol actualizado a ADMIN: {user.username}")
                )

        # 2. Corregir Vendedores
        vendedores = Vendedor.objects.select_related('user').all()
        for vendedor in vendedores:
            user = vendedor.user
            user_role, created = UserRole.objects.get_or_create(user=user)

            if created:
                usuarios_creados += 1
                self.stdout.write(f"✓ Rol creado para vendedor: {user.username}")

            if user_role.role != 'VENDEDOR':
                user_role.role = 'VENDEDOR'
                user_role.save()
                usuarios_corregidos += 1
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Rol actualizado a VENDEDOR: {user.username}")
                )

        # 3. Corregir Clientes
        clientes = Cliente.objects.select_related('user').all()
        for cliente in clientes:
            user = cliente.user
            user_role, created = UserRole.objects.get_or_create(user=user)

            if created:
                usuarios_creados += 1
                self.stdout.write(f"✓ Rol creado para cliente: {user.username}")

            if user_role.role != 'CLIENTE':
                user_role.role = 'CLIENTE'
                user_role.save()
                usuarios_corregidos += 1
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Rol actualizado a CLIENTE: {user.username}")
                )

        # 4. Usuarios sin perfil
        total_usuarios = User.objects.count()
        usuarios_con_perfil = (
            administradores.count() +
            vendedores.count() +
            clientes.count()
        )

        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS(f'Total usuarios: {total_usuarios}'))
        self.stdout.write(self.style.SUCCESS(f'Usuarios con perfil: {usuarios_con_perfil}'))
        self.stdout.write(self.style.SUCCESS(f'Roles creados: {usuarios_creados}'))
        self.stdout.write(self.style.SUCCESS(f'Roles corregidos: {usuarios_corregidos}'))
        self.stdout.write('='*60)

        # Verificación final
        self.stdout.write('\n' + self.style.WARNING('Verificación de roles:'))
        for user_role in UserRole.objects.select_related('user').all():
            # Verificar si el rol es correcto
            user = user_role.user
            rol_esperado = None

            if hasattr(user, 'administrador'):
                rol_esperado = 'ADMIN'
            elif hasattr(user, 'vendedor'):
                rol_esperado = 'VENDEDOR'
            elif hasattr(user, 'cliente'):
                rol_esperado = 'CLIENTE'

            if rol_esperado and user_role.role != rol_esperado:
                self.stdout.write(
                    self.style.ERROR(
                        f"⚠ INCONSISTENCIA: {user.username} tiene rol {user_role.role} "
                        f"pero debería ser {rol_esperado}"
                    )
                )
            else:
                self.stdout.write(
                    f"✓ {user.username}: {user_role.get_role_display()}"
                )

        self.stdout.write('\n' + self.style.SUCCESS('Proceso completado'))

