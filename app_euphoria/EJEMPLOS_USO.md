# Ejemplos de Uso del Sistema de Autenticación y Roles

## 1. Ejemplo de Vista con Decorador de Rol

```python
# En apl_euphoria/Views/productos/views.py

from django.shortcuts import render
from customlogin.decorators import admin_or_vendedor_required, admin_required

@admin_or_vendedor_required
def producto_lista(request):
    """
    Solo administradores y vendedores pueden ver la lista de productos
    """
    productos = Producto.objects.all()
    return render(request, 'Productos/lista.html', {'productos': productos})

@admin_required
def producto_eliminar(request, pk):
    """
    Solo administradores pueden eliminar productos
    """
    producto = get_object_or_404(Producto, pk=pk)
    producto.delete()
    messages.success(request, 'Producto eliminado correctamente')
    return redirect('apl_euphoria:producto_lista')
```

## 2. Ejemplo de Template con Template Tags

```html
<!-- En apl_euphoria/templates/base.html -->

{% load role_tags %}

<!DOCTYPE html>
<html>
<head>
    <title>Euphoria</title>
</head>
<body>
    <nav>
        {% if request.user.is_authenticated %}
            <p>Bienvenido {{ request.user.username }} ({{ request.user|get_role_display }})</p>
            
            <!-- Mostrar opciones según rol -->
            {% if request.user|is_admin %}
                <a href="{% url 'apl_euphoria:dashboard' %}">Dashboard Admin</a>
                <a href="{% url 'apl_euphoria:administrador_lista' %}">Administradores</a>
                <a href="{% url 'apl_euphoria:vendedor_lista' %}">Vendedores</a>
            {% endif %}
            
            {% if request.user|is_vendedor %}
                <a href="{% url 'apl_euphoria:dashboard' %}">Dashboard</a>
                <a href="{% url 'apl_euphoria:venta_lista' %}">Ventas</a>
                <a href="{% url 'apl_euphoria:producto_lista' %}">Productos</a>
            {% endif %}
            
            {% if request.user|is_cliente %}
                <a href="{% url 'index' %}">Tienda</a>
                <a href="{% url 'customlogin:completar_datos' %}">Mi Perfil</a>
            {% endif %}
            
            <!-- Opciones comunes para admin y vendedor -->
            {% user_has_any_role request.user "ADMIN" "VENDEDOR" as puede_gestionar %}
            {% if puede_gestionar %}
                <a href="{% url 'apl_euphoria:cliente_lista' %}">Clientes</a>
                <a href="{% url 'apl_euphoria:pedido_lista' %}">Pedidos</a>
            {% endif %}
            
            <a href="{% url 'customlogin:logout' %}">Cerrar Sesión</a>
        {% else %}
            <a href="{% url 'customlogin:login' %}">Iniciar Sesión</a>
            <a href="{% url 'customlogin:registro' %}">Registrarse</a>
        {% endif %}
    </nav>
    
    {% block content %}
    {% endblock %}
</body>
</html>
```

## 3. Ejemplo de Vista con Lógica Condicional por Rol

```python
# En apl_euphoria/views.py

from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def dashboard(request):
    """
    Dashboard que muestra diferente información según el rol del usuario
    """
    context = {}
    
    try:
        user_role = request.user.role
        
        if user_role.is_admin():
            # Estadísticas completas para administrador
            context['total_ventas'] = Venta.objects.count()
            context['total_clientes'] = Cliente.objects.count()
            context['total_productos'] = Producto.objects.count()
            context['total_vendedores'] = Vendedor.objects.count()
            template = 'dashboard_admin.html'
            
        elif user_role.is_vendedor():
            # Solo ventas del vendedor
            vendedor = Vendedor.objects.get(correo=request.user.email)
            context['mis_ventas'] = Venta.objects.filter(id_vendedor=vendedor)
            context['total_mis_ventas'] = context['mis_ventas'].count()
            template = 'dashboard_vendedor.html'
            
        elif user_role.is_cliente():
            # Pedidos y compras del cliente
            cliente = Cliente.objects.get(user=request.user)
            context['mis_pedidos'] = Pedido.objects.filter(id_cliente=cliente)
            context['mis_compras'] = Venta.objects.filter(id_cliente=cliente)
            template = 'dashboard_cliente.html'
            
        else:
            template = 'dashboard.html'
            
    except Exception as e:
        # Si hay algún error, usar template por defecto
        template = 'dashboard.html'
    
    return render(request, template, context)
```

## 4. Ejemplo de Formulario que Cambia según Rol

```python
# En apl_euphoria/forms.py

from django import forms
from apl_euphoria.models import Producto

class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = '__all__'
    
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Si el usuario es vendedor, deshabilitar ciertos campos
        if user and hasattr(user, 'role'):
            if user.role.is_vendedor():
                # Los vendedores no pueden cambiar el precio base
                self.fields['precio'].disabled = True
                self.fields['categoria'].disabled = True
            elif user.role.is_admin():
                # Los admins pueden modificar todo
                pass

# En la vista:
from customlogin.decorators import admin_or_vendedor_required

@admin_or_vendedor_required
def producto_crear(request):
    if request.method == 'POST':
        form = ProductoForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            return redirect('apl_euphoria:producto_lista')
    else:
        form = ProductoForm(user=request.user)
    
    return render(request, 'Productos/crear.html', {'form': form})
```

## 5. Ejemplo de Asignación Manual de Roles

```python
# En el shell de Django o en una vista administrativa

from django.contrib.auth.models import User
from customlogin.models import UserRole

# Obtener un usuario
user = User.objects.get(username='juan')

# Opción 1: Crear o actualizar rol
role, created = UserRole.objects.get_or_create(user=user)
role.role = 'VENDEDOR'
role.save()

# Opción 2: Usar el modelo directamente
user_role = UserRole.objects.create(user=user, role='ADMIN')

# Verificar el rol
print(user.role.get_role_display())  # Output: "Administrador"
print(user.role.is_admin())  # Output: True
```

## 6. Ejemplo de Middleware Personalizado

```python
# Agregar en app_euphoria/settings.py

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    
    # Middleware personalizado de roles
    'customlogin.middleware.InactiveUserMiddleware',  # <-- Agregar aquí
]
```

## 7. Ejemplo de Comando de Gestión

```bash
# Asignar rol de CLIENTE a todos los usuarios sin rol
python manage.py assign_roles --role=CLIENTE

# Asignar rol de ADMIN a usuarios específicos
python manage.py assign_roles --role=ADMIN

# Asignar rol de VENDEDOR
python manage.py assign_roles --role=VENDEDOR
```

## 8. Ejemplo de Señales Personalizadas

```python
# En customlogin/signals.py (crear este archivo si no existe)

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from customlogin.models import UserRole
from apl_euphoria.models import Cliente, Vendedor

@receiver(post_save, sender=User)
def assign_role_based_on_profile(sender, instance, created, **kwargs):
    """
    Asigna automáticamente el rol basado en el perfil creado
    """
    if created:
        # Por defecto, crear rol de CLIENTE
        UserRole.objects.get_or_create(user=instance, defaults={'role': 'CLIENTE'})
    else:
        # Si el usuario ya existe, verificar si tiene perfil de vendedor
        if Vendedor.objects.filter(correo=instance.email).exists():
            role, _ = UserRole.objects.get_or_create(user=instance)
            role.role = 'VENDEDOR'
            role.save()
```

## 9. Ejemplo de Vista API con Roles (DRF)

```python
# Si usas Django Rest Framework

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from customlogin.models import UserRole

class IsAdminOrVendedor(BasePermission):
    """
    Permiso personalizado para API
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        try:
            return request.user.role.role in ['ADMIN', 'VENDEDOR']
        except:
            return False

@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminOrVendedor])
def api_productos_list(request):
    """
    API endpoint solo para admins y vendedores
    """
    productos = Producto.objects.all()
    serializer = ProductoSerializer(productos, many=True)
    return Response(serializer.data)
```

## 10. Ejemplo de Test con Roles

```python
# En customlogin/tests.py

from django.test import TestCase
from django.contrib.auth.models import User
from customlogin.models import UserRole

class RoleTestCase(TestCase):
    def setUp(self):
        # Crear usuarios con diferentes roles
        self.admin_user = User.objects.create_user('admin', 'admin@test.com', 'pass')
        UserRole.objects.create(user=self.admin_user, role='ADMIN')
        
        self.cliente_user = User.objects.create_user('cliente', 'cliente@test.com', 'pass')
        UserRole.objects.create(user=self.cliente_user, role='CLIENTE')
    
    def test_admin_can_access_dashboard(self):
        """Test que admin puede acceder al dashboard"""
        self.client.login(username='admin', password='pass')
        response = self.client.get('/gestion/dashboard/')
        self.assertEqual(response.status_code, 200)
    
    def test_cliente_cannot_access_admin_dashboard(self):
        """Test que cliente no puede acceder al dashboard admin"""
        self.client.login(username='cliente', password='pass')
        response = self.client.get('/gestion/dashboard/')
        self.assertEqual(response.status_code, 302)  # Redirige
```

---

## Consejos de Uso

1. **Siempre usar decoradores**: No confíes solo en ocultar elementos en templates
2. **Verificar roles en la vista**: Aunque uses decoradores, verifica roles para lógica condicional
3. **Mensajes claros**: Usa `messages` para informar al usuario por qué no puede acceder
4. **Logging**: Registra intentos de acceso no autorizado
5. **Tests**: Crea tests para verificar que los roles funcionan correctamente

## Recursos Adicionales

- [Documentación de customlogin](customlogin/README.md)
- [Django Authentication Documentation](https://docs.djangoproject.com/en/stable/topics/auth/)
- [Django Decorators](https://docs.djangoproject.com/en/stable/topics/http/decorators/)

