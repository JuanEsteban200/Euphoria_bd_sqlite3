"""
Comando para agregar el prefijo 'fas' a todos los iconos de notificaciones existentes.
Uso: python manage.py fix_notification_icons
"""
from django.core.management.base import BaseCommand
from apl_euphoria.models import Notification


class Command(BaseCommand):
    help = 'Agrega el prefijo "fas" a todos los iconos de notificaciones que no lo tengan'

    def handle(self, *args, **options):
        # Obtener todas las notificaciones
        notifications = Notification.objects.all()
        updated_count = 0

        # Mapeo de iconos antiguos a nuevos
        icon_mapping = {
            'fa-shopping-cart': 'fa-sharp fa-solid fa-cart-shopping',
            'fa-cart-shopping': 'fa-sharp fa-solid fa-cart-shopping',
            'fa-exclamation-triangle': 'fa-sharp fa-solid fa-triangle-exclamation',
            'fa-triangle-exclamation': 'fa-sharp fa-solid fa-triangle-exclamation',
            'fa-tag': 'fa-sharp fa-solid fa-tag',
            'fa-credit-card': 'fa-sharp fa-solid fa-credit-card',
            'fa-check': 'fa-sharp fa-solid fa-check',
            'fa-info-circle': 'fa-sharp fa-solid fa-circle-info',
            'fa-circle-info': 'fa-sharp fa-solid fa-circle-info',
            'fa-shopping-bag': 'fa-sharp fa-solid fa-bag-shopping',
            'fa-bag-shopping': 'fa-sharp fa-solid fa-bag-shopping',
            'fa-truck': 'fa-sharp fa-solid fa-truck-fast',
            'fa-truck-fast': 'fa-sharp fa-solid fa-truck-fast',
            'fa-envelope': 'fa-sharp fa-solid fa-envelope',
            'fa-user-plus': 'fa-sharp fa-solid fa-user-plus',
            'fa-heart': 'fa-sharp fa-solid fa-heart',
        }

        for notification in notifications:
            if notification.icon:
                original_icon = notification.icon

                # Si ya tiene fa-sharp fa-solid, no hacer nada
                if notification.icon.startswith('fa-sharp fa-solid '):
                    continue

                # Limpiar el icono (remover fas, far, fab, etc.)
                icon_clean = notification.icon
                for prefix in ['fas ', 'far ', 'fab ', 'fal ', 'fad ', 'fa-solid ', 'fa-regular ']:
                    icon_clean = icon_clean.replace(prefix, '')

                icon_clean = icon_clean.strip()

                # Si no empieza con fa-, agregarlo
                if not icon_clean.startswith('fa-'):
                    icon_clean = f'fa-{icon_clean}'

                # Buscar en el mapeo
                if icon_clean in icon_mapping:
                    notification.icon = icon_mapping[icon_clean]
                    notification.save(update_fields=['icon'])
                    updated_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Actualizado {notification.id}: {original_icon} → {notification.icon}')
                    )
                else:
                    # Si no está en el mapeo, usar fa-sharp fa-solid genérico
                    notification.icon = f'fa-sharp fa-solid {icon_clean}'
                    notification.save(update_fields=['icon'])
                    updated_count += 1
                    self.stdout.write(
                        self.style.WARNING(f'⚠ Actualizado (genérico) {notification.id}: {original_icon} → {notification.icon}')
                    )

        self.stdout.write(
            self.style.SUCCESS(f'\n✅ Se actualizaron {updated_count} notificaciones')
        )

