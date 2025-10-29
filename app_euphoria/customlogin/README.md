# CustomLogin - Módulo de Autenticación y Roles

Este módulo maneja toda la lógica de autenticación y gestión de roles de la aplicación Euphoria de manera independiente.

## Estructura

```
customlogin/
├── __init__.py
├── admin.py              # Configuración del panel de admin
├── apps.py
├── forms.py              # Formularios de login y registro
├── models.py             # Modelo UserRole para gestión de roles
├── urls.py               # URLs de autenticación
├── views.py              # Vistas de login, logout y registro
├── decorators.py         # Decoradores para verificar roles
├── middleware.py         # Middleware para control de acceso
├── templatetags/
│   ├── __init__.py
│   └── role_tags.py      # Template tags para roles
└── migrations/
```

## Sistema de Roles

### Roles Disponibles:

1. **ADMIN** - Administrador del sistema
2. **VENDEDOR** - Vendedor de la tienda
3. **CLIENTE** - Cliente de la tienda
4. **PROVEEDOR** - Proveedor de productos

### Modelo UserRole

El modelo `UserRole` extiende el modelo `User` de Django con información de roles:

```python
user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='role')
role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='CLIENTE')
is_active = models.BooleanField(default=True)
```

**Métodos disponibles:**
- `is_admin()` - Verifica si es administrador
- `is_vendedor()` - Verifica si es vendedor
- `is_cliente()` - Verifica si es cliente
- `is_proveedor()` - Verifica si es proveedor

## Funcionalidades

### Vistas disponibles:

1. **login_view**: Maneja el inicio de sesión de usuarios
   - URL: `/auth/login/`
   - Redirige según el rol del usuario
   - Muestra mensaje de bienvenida personalizado

2. **logout_view**: Cierra la sesión del usuario
   - URL: `/auth/logout/`
   - Redirige al index

3. **registro_view**: Registro de nuevos usuarios
   - URL: `/auth/registro/`
   - Crea automáticamente un rol de CLIENTE
   - Crea automáticamente un perfil de Cliente mediante signals

4. **completar_datos_cliente**: Permite completar datos adicionales del perfil
   - URL: `/auth/completar-datos/`
   - Requiere autenticación

## Decoradores para Control de Acceso

### Decoradores disponibles:

```python
from customlogin.decorators import admin_required, vendedor_required, cliente_required, role_required, admin_or_vendedor_required

# Requiere rol de administrador
@admin_required
def vista_admin(request):
    ...

# Requiere rol de vendedor
@vendedor_required
def vista_vendedor(request):
    ...

# Requiere rol de cliente
@cliente_required
def vista_cliente(request):
    ...

# Requiere administrador o vendedor
@admin_or_vendedor_required
def vista_gestion(request):
    ...

# Requiere uno de los roles especificados
@role_required(['ADMIN', 'VENDEDOR', 'PROVEEDOR'])
def vista_personalizada(request):
    ...
```

## Template Tags para Roles

### Cargar los template tags:

```html
{% load role_tags %}
```

### Uso en templates:

```html
<!-- Verificar rol específico -->
{% if request.user|has_role:"ADMIN" %}
    <p>Contenido solo para administradores</p>
{% endif %}

<!-- Verificar si es admin -->
{% if request.user|is_admin %}
    <a href="{% url 'apl_euphoria:dashboard' %}">Panel Admin</a>
{% endif %}

<!-- Verificar si es vendedor -->
{% if request.user|is_vendedor %}
    <p>Opciones de vendedor</p>
{% endif %}

<!-- Verificar si es cliente -->
{% if request.user|is_cliente %}
    <p>Bienvenido cliente</p>
{% endif %}

<!-- Mostrar nombre del rol -->
<p>Rol actual: {{ request.user|get_role_display }}</p>

<!-- Verificar múltiples roles -->
{% user_has_any_role request.user "ADMIN" "VENDEDOR" as can_manage %}
{% if can_manage %}
    <button>Gestionar productos</button>
{% endif %}
```

## Middleware

### InactiveUserMiddleware

Previene que usuarios con rol inactivo accedan al sistema:

```python
MIDDLEWARE = [
    ...
    'customlogin.middleware.InactiveUserMiddleware',
]
```

## Formularios

- **CustomLoginForm**: Formulario personalizado de inicio de sesión
- **CustomRegistroForm**: Formulario personalizado de registro con validaciones

## Uso

### En templates:

```html
<!-- Para login -->
<a href="{% url 'customlogin:login' %}">Iniciar Sesión</a>

<!-- Para logout -->
<a href="{% url 'customlogin:logout' %}">Cerrar Sesión</a>

<!-- Para registro -->
<a href="{% url 'customlogin:registro' %}">Registrarse</a>
```

### En views:

```python
from django.shortcuts import redirect

# Redirigir al login
return redirect('customlogin:login')

# Verificar rol en vista
def mi_vista(request):
    if request.user.role.is_admin():
        # Lógica para admin
        pass
    elif request.user.role.is_vendedor():
        # Lógica para vendedor
        pass
```

## Configuración de Settings

### 1. Agregar customlogin a INSTALLED_APPS:

```python
INSTALLED_APPS = [
    ...
    'apl_euphoria',
    'customlogin',
]
```

### 2. Agregar middleware (opcional):

```python
MIDDLEWARE = [
    ...
    'customlogin.middleware.InactiveUserMiddleware',
]
```

## URLs Principales

El módulo se incluye en las URLs principales con el prefijo `auth/`:

```python
urlpatterns = [
    ...
    path('auth/', include('customlogin.urls')),
    ...
]
```

## Migraciones

Después de configurar customlogin, ejecutar:

```bash
python manage.py makemigrations customlogin
python manage.py migrate
```

## Panel de Administración

El módulo extiende el panel de admin de Django para gestionar roles:

- Ver usuarios con sus roles asignados
- Modificar roles de usuarios
- Activar/desactivar usuarios
- Ver fechas de creación y actualización de roles

## Flujo de Autenticación

1. **Registro**: Usuario se registra → Se crea User → Signal crea UserRole (CLIENTE) → Signal crea Cliente
2. **Login**: Usuario inicia sesión → Se verifica rol → Redirige según rol
3. **Acceso a vistas**: Decorador verifica rol → Permite o deniega acceso
4. **Templates**: Template tags muestran/ocultan contenido según rol

## Notas Importantes

- La autenticación se maneja completamente de forma independiente de `apl_euphoria`
- El modelo User de Django se usa para la autenticación
- El perfil Cliente se crea automáticamente mediante signals en `apl_euphoria`
- No se almacenan contraseñas en el modelo Cliente (solo en User)
- Compatible con django-allauth para autenticación social
- El campo `password` fue eliminado del modelo Cliente

## Ejemplo Completo de Uso

```python
# views.py
from customlogin.decorators import admin_required, role_required

@admin_required
def panel_administrador(request):
    return render(request, 'admin_panel.html')

@role_required(['ADMIN', 'VENDEDOR'])
def gestionar_productos(request):
    return render(request, 'productos/gestionar.html')
```

```html
<!-- template.html -->
{% load role_tags %}

{% if request.user.is_authenticated %}
    <p>Bienvenido {{ request.user.username }}</p>
    <p>Rol: {{ request.user|get_role_display }}</p>
    
    {% if request.user|is_admin %}
        <a href="{% url 'apl_euphoria:dashboard' %}">Dashboard Admin</a>
    {% endif %}
    
    {% if request.user|is_vendedor %}
        <a href="{% url 'apl_euphoria:venta_lista' %}">Gestionar Ventas</a>
    {% endif %}
{% endif %}
```

## Futuras Mejoras Implementadas

✅ Sistema de roles implementado (Admin, Vendedor, Cliente, Proveedor)
✅ Decoradores para control de acceso
✅ Template tags para mostrar/ocultar contenido según rol
✅ Middleware para usuarios inactivos
✅ Panel de administración personalizado

## Próximas Mejoras

- [ ] Recuperación de contraseña
- [ ] Autenticación de dos factores
- [ ] Permisos granulares por módulo
- [ ] Historial de accesos por usuario
- [ ] API REST para autenticación


