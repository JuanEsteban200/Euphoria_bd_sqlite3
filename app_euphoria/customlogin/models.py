"""
Modelos de autenticación y roles para customlogin.
Este archivo centraliza toda la lógica de roles de usuario.
"""
from django.db import models
from django.contrib.auth.models import User


class UserRole(models.Model):
    """
    Modelo que almacena el rol de cada usuario en el sistema.
    Cada usuario puede tener un único rol.
    """
    ROLE_CHOICES = [
        ('ADMIN', 'Administrador'),
        ('VENDEDOR', 'Vendedor'),
        ('CLIENTE', 'Cliente'),
        ('PROVEEDOR', 'Proveedor'),
    ]

    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='userrole',
        verbose_name='Usuario'
    )
    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES, 
        default='CLIENTE',
        verbose_name='Rol'
    )
    is_active = models.BooleanField(default=True, verbose_name='Activo')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')

    class Meta:
        verbose_name = 'Rol de Usuario'
        verbose_name_plural = 'Roles de Usuario'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"

    def is_admin(self):
        """Verifica si el usuario es administrador"""
        return self.role == 'ADMIN'

    def is_vendedor(self):
        """Verifica si el usuario es vendedor"""
        return self.role == 'VENDEDOR'

    def is_cliente(self):
        """Verifica si el usuario es cliente"""
        return self.role == 'CLIENTE'

    def is_proveedor(self):
        """Verifica si el usuario es proveedor"""
        return self.role == 'PROVEEDOR'

    @property
    def display_role(self):
        """Retorna el nombre legible del rol"""
        return self.get_role_display()


# ============================================
# NOTA: Los signals se manejan en signals.py
# ============================================
