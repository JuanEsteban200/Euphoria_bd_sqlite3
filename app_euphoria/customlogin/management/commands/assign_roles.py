from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from customlogin.models import UserRole


class Command(BaseCommand):
    help = 'Asigna roles a usuarios existentes que no tienen rol asignado'

    def add_arguments(self, parser):
        parser.add_argument(
            '--role',
            type=str,
            default='CLIENTE',
            help='Rol por defecto para asignar (ADMIN, VENDEDOR, CLIENTE, PROVEEDOR)'
        )

    def handle(self, *args, **options):
        role = options['role']

        # Validar que el rol sea válido
        valid_roles = ['ADMIN', 'VENDEDOR', 'CLIENTE', 'PROVEEDOR']
        if role not in valid_roles:
            self.stdout.write(self.style.ERROR(f'Rol inválido. Debe ser uno de: {", ".join(valid_roles)}'))
            return

        # Obtener usuarios sin rol
        users_without_role = User.objects.filter(role__isnull=True)
        count = 0

        for user in users_without_role:
            UserRole.objects.create(user=user, role=role)
            count += 1
            self.stdout.write(self.style.SUCCESS(f'✓ Rol {role} asignado a {user.username}'))

        if count == 0:
            self.stdout.write(self.style.WARNING('No hay usuarios sin rol asignado'))
        else:
            self.stdout.write(self.style.SUCCESS(f'\n✓ Total: {count} usuarios actualizados'))
# Management commands

