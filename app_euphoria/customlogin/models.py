from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserRole(models.Model):
    """
    Modelo para manejar roles de usuarios de forma centralizada
    """
    ROLE_CHOICES = [
        ('ADMIN', 'Administrador'),
        ('VENDEDOR', 'Vendedor'),
        ('CLIENTE', 'Cliente'),
        ('PROVEEDOR', 'Proveedor'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='role')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='CLIENTE')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Rol de Usuario'
        verbose_name_plural = 'Roles de Usuarios'

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

    def is_admin(self):
        return self.role == 'ADMIN'

    def is_vendedor(self):
        return self.role == 'VENDEDOR'

    def is_cliente(self):
        return self.role == 'CLIENTE'

    def is_proveedor(self):
        return self.role == 'PROVEEDOR'


@receiver(post_save, sender=User)
def create_user_role(sender, instance, created, **kwargs):
    """
    Signal para crear automáticamente un rol de usuario cuando se crea un User
    - Superusuarios y staff → ADMIN
    - Si ya tiene un UserRole, no lo sobrescribe (permite asignación manual)
    - Por defecto → CLIENTE (solo si no existe UserRole)
    """
    if created:
        # NO crear automáticamente si ya existe un UserRole (permite asignación manual desde formularios)
        if UserRole.objects.filter(user=instance).exists():
            return

        # Si es superusuario o staff, asignar rol de ADMIN
        if instance.is_superuser or instance.is_staff:
            role = 'ADMIN'
        else:
            # Por defecto CLIENTE (pero los formularios pueden cambiar esto antes)
            role = 'CLIENTE'

        UserRole.objects.get_or_create(user=instance, defaults={'role': role})


@receiver(post_save, sender=User)
def save_user_role(sender, instance, **kwargs):
    """
    Signal para actualizar el rol del usuario
    Si un usuario se convierte en superuser o staff, cambiar su rol a ADMIN
    """
    if hasattr(instance, 'role'):
        # Si es superusuario o staff y no tiene rol ADMIN, actualizar
        if (instance.is_superuser or instance.is_staff) and instance.role.role != 'ADMIN':
            instance.role.role = 'ADMIN'
            instance.role.save()
        # Si ya tiene rol, solo guardarlo
        else:
            instance.role.save()
    elif not kwargs.get('created', False):
        # Si no tiene rol y no es creación, intentar crear uno
        if instance.is_superuser or instance.is_staff:
            UserRole.objects.get_or_create(user=instance, defaults={'role': 'ADMIN'})
        else:
            UserRole.objects.get_or_create(user=instance, defaults={'role': 'CLIENTE'})


