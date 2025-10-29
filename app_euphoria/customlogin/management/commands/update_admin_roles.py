from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from customlogin.models import UserRole


class Command(BaseCommand):
    help = 'Actualiza roles de superusuarios y staff a ADMIN'

    def handle(self, *args, **options):
        # Obtener todos los superusuarios y staff
        superusers = User.objects.filter(is_superuser=True) | User.objects.filter(is_staff=True)

        updated = 0
        already_admin = 0

        for user in superusers.distinct():
            role, created = UserRole.objects.get_or_create(user=user)

            if created:
                role.role = 'ADMIN'
                role.save()
                self.stdout.write(self.style.SUCCESS(f'✓ Usuario {user.username} creado como ADMIN'))
                updated += 1
            elif role.role != 'ADMIN':
                role.role = 'ADMIN'
                role.save()
                self.stdout.write(self.style.SUCCESS(f'✓ Usuario {user.username} actualizado a ADMIN'))
                updated += 1
            else:
                self.stdout.write(self.style.WARNING(f'ℹ Usuario {user.username} ya es ADMIN'))
                already_admin += 1

        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS(f'✓ Actualizados: {updated}'))
        self.stdout.write(self.style.WARNING(f'ℹ Ya eran ADMIN: {already_admin}'))
        self.stdout.write(self.style.SUCCESS('\n🎉 ¡Actualización completada!'))

