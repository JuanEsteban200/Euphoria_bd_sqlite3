# CustomLogin - Sistema de Autenticación Centralizado

## 📋 Descripción

`customlogin` es una aplicación Django que centraliza toda la lógica de autenticación, roles de usuario y gestión de perfiles de cliente para el proyecto Euphoria.

## 📁 Estructura de Archivos

```
customlogin/
├── __init__.py
├── admin.py           # Configuración del admin de Django
├── apps.py            # Configuración de la aplicación (carga signals)
├── decorators.py      # Decoradores personalizados de permisos
├── forms.py           # Formularios de login y registro
├── middleware.py      # Middleware de autenticación
├── models.py          # Modelo UserRole
├── permissions.py     # Permisos personalizados
├── signals.py         # Signals para creación automática de roles
├── urls.py            # URLs de autenticación
├── views.py           # Vistas de login, registro y perfil
├── migrations/        # Migraciones de base de datos
└── templatetags/      # Template tags personalizados
```

## 🔐 Modelo UserRole

```python
class UserRole(models.Model):
    ROLE_CHOICES = [
        ('ADMIN', 'Administrador'),
        ('VENDEDOR', 'Vendedor'),
        ('CLIENTE', 'Cliente'),
        ('PROVEEDOR', 'Proveedor'),
    ]
    
    user = models.OneToOneField(User, related_name='role')
    role = models.CharField(choices=ROLE_CHOICES, default='CLIENTE')
    is_active = models.BooleanField(default=True)
```

### Métodos disponibles:
- `is_admin()` - Verifica si es administrador
- `is_vendedor()` - Verifica si es vendedor
- `is_cliente()` - Verifica si es cliente
- `is_proveedor()` - Verifica si es proveedor
- `display_role` - Propiedad que retorna el nombre legible del rol

## 🛣️ URLs Disponibles

| URL | Nombre | Descripción |
|-----|--------|-------------|
| `/auth/login/` | `customlogin:login` | Inicio de sesión |
| `/auth/logout/` | `customlogin:logout` | Cerrar sesión |
| `/auth/registro/` | `customlogin:registro` | Registro de nuevos usuarios |
| `/auth/perfil/` | `customlogin:perfil_cliente` | Perfil del cliente |
| `/auth/completar-datos/` | `customlogin:completar_datos` | Completar datos del cliente |
| `/auth/mis-compras/` | `customlogin:mis_compras` | Historial de compras |

## 📨 Signals (signals.py)

### `on_user_signed_up`
Se ejecuta cuando un usuario se registra con django-allauth (Google, etc.):
- Asigna automáticamente el rol `CLIENTE`
- Crea el perfil de `Cliente` en `apl_euphoria`

### `on_user_created`
Se ejecuta cuando se crea un usuario desde el admin de Django:
- Asigna rol `ADMIN` a superusuarios y staff

## 🔧 Funciones Auxiliares (signals.py)

### `ensure_user_role(user, role='CLIENTE')`
```python
from customlogin.signals import ensure_user_role
role = ensure_user_role(user, 'CLIENTE')
```

### `ensure_cliente_profile(user)`
```python
from customlogin.signals import ensure_cliente_profile
cliente = ensure_cliente_profile(user)
```

## 📝 Uso en Plantillas

```html
{% if user.role.is_admin %}
    <!-- Contenido para administradores -->
{% elif user.role.is_vendedor %}
    <!-- Contenido para vendedores -->
{% endif %}

<span>{{ user.role.display_role }}</span>
```

## 🔄 Flujo de Registro

### Registro Local:
Usuario → Crea User → Asigna rol CLIENTE → Crea perfil Cliente → Autentica

### Registro con Google:
Usuario → Allauth crea User → Signal user_signed_up → Asigna rol CLIENTE → Crea perfil

---
**Versión:** 1.0.0 | **Última actualización:** Diciembre 2025
