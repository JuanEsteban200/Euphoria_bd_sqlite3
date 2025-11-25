from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from django.db.utils import OperationalError, ProgrammingError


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
    # Evitar ejecutar la lógica si está deshabilitado por configuración
    if not getattr(settings, 'CREATE_USERROLE_ON_USER_SAVE', True):
        return

    if created:
        try:
            # Si es superusuario o staff, asignar rol de ADMIN
            if instance.is_superuser or instance.is_staff:
                role = 'ADMIN'
            else:
                role = 'CLIENTE'

            # Ejemplo: intentar crear o recuperar el UserRole sin romper si la tabla no existe
            UserRole.objects.get_or_create(user=instance, defaults={'role': role})
        except (OperationalError, ProgrammingError):
            # La tabla no existe todavía (migraciones no aplicadas) -> omitir silenciosamente
            # Esto evita excepciones durante makemigrations/migrate o createsuperuser inicial
            pass


@receiver(post_save, sender=User)
def save_user_role(sender, instance, **kwargs):
    """
    Signal para actualizar el rol del usuario
    Si un usuario se convierte en superuser o staff, cambiar su rol a ADMIN
    Protegido contra errores de BD si la tabla customlogin_userrole no existe aún.
    """
    # Respetar flag de settings para evitar ejecutar durante migraciones si está deshabilitado
    if not getattr(settings, 'CREATE_USERROLE_ON_USER_SAVE', True):
        return

    try:
        created = kwargs.get('created', False)

        # Intentamos obtener el objeto relacionado; si la tabla no existe, capturamos la excepción
        try:
            role_obj = getattr(instance, 'role')  # puede lanzar OperationalError si la tabla no existe
        except Exception:
            role_obj = None

        if role_obj:
            # Si es superusuario o staff y no tiene rol ADMIN, actualizar
            if (instance.is_superuser or instance.is_staff) and role_obj.role != 'ADMIN':
                role_obj.role = 'ADMIN'
                role_obj.save()
            else:
                # Si ya tiene rol, solo guardarlo (actualiza timestamps, etc.)
                role_obj.save()
        else:
            # Si no tiene rol y no es creación, intentar crear uno (evitamos crear en la creación inicial porque create_user_role ya lo hace)
            if not created:
                if instance.is_superuser or instance.is_staff:
                    UserRole.objects.get_or_create(user=instance, defaults={'role': 'ADMIN'})
                else:
                    UserRole.objects.get_or_create(user=instance, defaults={'role': 'CLIENTE'})

    except (OperationalError, ProgrammingError):
        # La tabla UserRole no existe todavía → omitimos silenciosamente para no romper makemigrations/migrate o createsuperuser
        pass


