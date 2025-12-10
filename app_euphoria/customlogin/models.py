from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserRole(models.Model):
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

    def is_admin(self):
        return self.role == 'ADMIN'

    def is_vendedor(self):
        return self.role == 'VENDEDOR'

    def is_cliente(self):
        return self.role == 'CLIENTE'

# ------------------------------------------
# SIGNAL CORREGIDO Y SIMPLIFICADO
# ------------------------------------------

@receiver(post_save, sender=User)
def create_user_role(sender, instance, created, **kwargs):
    """
    Crea un UserRole SOLO cuando el usuario se crea sin pasar por un formulario
    del sistema (es decir, cuando lo crea el admin de Django).
    Los formularios del sistema deben crear el UserRole manualmente.
    """

    # Si el rol ya existe, no hacer nada
    if hasattr(instance, 'role'):
        return

    # Si lo creó el admin de Django
    if instance.is_superuser or instance.is_staff:
        UserRole.objects.create(user=instance, role='ADMIN')
        return

    # Para usuarios creados desde tus formularios:
    # NO asignar ningún rol aquí; las vistas lo hacen correctamente.
    return
