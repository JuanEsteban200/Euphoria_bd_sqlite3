# 📘 EJEMPLOS DE USO - Sistema de Permisos Automáticos

## 🎯 Ejemplos Prácticos

### Ejemplo 1: Crear un Nuevo Administrador

```python
from django.contrib.auth.models import User
from customlogin.models import UserRole

# Crear usuario
usuario = User.objects.create_user(
    username='nuevo_admin',
    email='admin@euphoria.com',
    password='password123'
)

# Asignar rol de administrador
# ¡El grupo se asigna AUTOMÁTICAMENTE!
UserRole.objects.create(user=usuario, role='ADMIN')

# Verificar
from apl_euphoria.permissions_utils import verificar_permisos_usuario
info = verificar_permisos_usuario(usuario)
print(f"Grupos: {info['grupos']}")  # ['Administrador_group']
print(f"Permisos: {info['permisos_totales']}")  # 96
```

### Ejemplo 2: Crear un Vendedor

```python
# Crear y asignar en un paso
usuario = User.objects.create_user('vendedor1', 'vendedor@euphoria.com', 'pass123')
UserRole.objects.create(user=usuario, role='VENDEDOR')

# El sistema automáticamente:
# ✅ Asigna al grupo "Vendedor_group"
# ✅ Otorga 38 permisos relacionados con ventas
```

### Ejemplo 3: Crear un Cliente

```python
# Durante el registro (esto ya existe en tu sistema)
usuario = User.objects.create_user('cliente1', 'cliente@mail.com', 'pass123')
UserRole.objects.create(user=usuario, role='CLIENTE')

# Automáticamente:
# ✅ Asigna al grupo "Cliente_group"
# ✅ Puede ver productos y realizar compras
```

### Ejemplo 4: Cambiar el Rol de un Usuario

```python
# Obtener el usuario y su rol
usuario = User.objects.get(username='vendedor1')
user_role = UserRole.objects.get(user=usuario)

# Cambiar de VENDEDOR a ADMIN
user_role.role = 'ADMIN'
user_role.save()

# El sistema automáticamente:
# ✅ Elimina del grupo "Vendedor_group"
# ✅ Agrega al grupo "Administrador_group"
# ✅ Actualiza los permisos (de 38 a 96)
```

### Ejemplo 5: Verificar Permisos en una Vista

```python
# views.py
from django.contrib.auth.decorators import permission_required
from django.shortcuts import render

@permission_required('apl_euphoria.add_producto', raise_exception=True)
def agregar_producto(request):
    # Solo usuarios con permiso add_producto pueden acceder
    # - ADMIN: ✅ Tiene permiso
    # - VENDEDOR: ✅ Tiene permiso (si está en grupospermisos.json)
    # - CLIENTE: ❌ No tiene permiso
    return render(request, 'productos/agregar.html')
```

### Ejemplo 6: Verificar Permisos en Template

```django
{% load static %}

<!-- Solo mostrar botón si tiene permiso -->
{% if perms.apl_euphoria.add_producto %}
    <a href="{% url 'apl_euphoria:producto_crear' %}" class="btn btn-primary">
        Agregar Producto
    </a>
{% endif %}

<!-- Verificar si es admin -->
{% if request.user.groups.all|first.name == 'Administrador_group' %}
    <div class="admin-panel">
        Panel de Administración
    </div>
{% endif %}
```

### Ejemplo 7: Verificar en Código Python

```python
# Verificar si tiene un permiso específico
if usuario.has_perm('apl_euphoria.delete_producto'):
    # Usuario puede eliminar productos
    producto.delete()

# Verificar si pertenece a un grupo
if usuario.groups.filter(name='Administrador_group').exists():
    # Es administrador
    pass

# Verificar múltiples permisos
if usuario.has_perms(['apl_euphoria.add_producto', 'apl_euphoria.change_producto']):
    # Puede agregar Y modificar productos
    pass
```

### Ejemplo 8: Uso en Django Rest Framework

```python
# serializers.py
from rest_framework import serializers
from rest_framework.permissions import DjangoModelPermissions

class ProductoViewSet(viewsets.ModelViewSet):
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
    permission_classes = [DjangoModelPermissions]
    
    # El sistema automáticamente verifica:
    # - POST: necesita 'add_producto'
    # - PUT/PATCH: necesita 'change_producto'
    # - DELETE: necesita 'delete_producto'
    # - GET: necesita 'view_producto'
```

### Ejemplo 9: Permisos Personalizados en Views

```python
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.views.generic import CreateView

class ProductoCreateView(PermissionRequiredMixin, CreateView):
    model = Producto
    template_name = 'productos/crear.html'
    fields = '__all__'
    permission_required = 'apl_euphoria.add_producto'
    
    def handle_no_permission(self):
        # Personalizar mensaje de error
        messages.error(self.request, 'No tienes permiso para agregar productos')
        return redirect('home')
```

### Ejemplo 10: Sincronizar Usuario Específico

```python
from apl_euphoria.permissions_utils import sincronizar_permisos_usuario

# Si un usuario tiene problemas de permisos
usuario = User.objects.get(username='problemático')
exito = sincronizar_permisos_usuario(usuario)

if exito:
    print("✅ Permisos sincronizados")
else:
    print("❌ Error al sincronizar")
```

## 🔧 Comandos de Consola

### Listar todos los grupos

```bash
python manage.py shell
```

```python
from django.contrib.auth.models import Group

for grupo in Group.objects.all():
    print(f"{grupo.name}: {grupo.permissions.count()} permisos")
    print(f"  Usuarios: {grupo.user_set.count()}")
```

### Ver permisos de un grupo específico

```python
grupo = Group.objects.get(name='Administrador_group')
for perm in grupo.permissions.all()[:10]:
    print(f"  - {perm.codename}: {perm.name}")
```

### Ver usuarios de un grupo

```python
grupo = Group.objects.get(name='Vendedor_group')
for usuario in grupo.user_set.all():
    print(f"  - {usuario.username}")
```

### Agregar permiso a un grupo manualmente

```python
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType

# Obtener el permiso
content_type = ContentType.objects.get(app_label='apl_euphoria', model='producto')
permiso = Permission.objects.get(codename='add_producto', content_type=content_type)

# Agregarlo al grupo
grupo = Group.objects.get(name='Vendedor_group')
grupo.permissions.add(permiso)
```

## 🎯 Casos de Uso Reales

### Caso 1: Sistema de Backups (solo Admin)

```python
# views/backups.py
from django.contrib.auth.decorators import user_passes_test

def es_administrador(user):
    return user.groups.filter(name='Administrador_group').exists()

@user_passes_test(es_administrador)
def crear_backup(request):
    # Solo administradores pueden crear backups
    # ...
```

### Caso 2: Dashboard según Rol

```python
# views/dashboard.py
def dashboard(request):
    user = request.user
    
    if user.groups.filter(name='Administrador_group').exists():
        return render(request, 'dashboard/admin.html')
    elif user.groups.filter(name='Vendedor_group').exists():
        return render(request, 'dashboard/vendedor.html')
    elif user.groups.filter(name='Cliente_group').exists():
        return render(request, 'dashboard/cliente.html')
    else:
        return redirect('home')
```

### Caso 3: Filtrar Objetos según Permisos

```python
# views/productos.py
def listar_productos(request):
    productos = Producto.objects.all()
    
    # Si no es admin/vendedor, solo mostrar activos
    if not request.user.has_perm('apl_euphoria.view_all_productos'):
        productos = productos.filter(estado='AC')
    
    return render(request, 'productos/lista.html', {'productos': productos})
```

### Caso 4: API con Permisos Diferenciados

```python
# api/views.py
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

class ProductoViewSet(viewsets.ModelViewSet):
    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            # Solo admin/vendedor
            return [DjangoModelPermissions()]
        else:
            # Todos pueden ver
            return [IsAuthenticated()]
    
    @action(detail=True, methods=['post'], 
            permission_classes=[DjangoModelPermissions])
    def activar(self, request, pk=None):
        # Solo usuarios con change_producto pueden activar
        producto = self.get_object()
        producto.estado = 'AC'
        producto.save()
        return Response({'status': 'activado'})
```

## 📊 Diagnóstico y Troubleshooting

### Ver estado completo de un usuario

```bash
python manage.py shell
```

```python
from django.contrib.auth.models import User
from apl_euphoria.permissions_utils import verificar_permisos_usuario

usuario = User.objects.get(username='tu_usuario')
info = verificar_permisos_usuario(usuario)

print(f"Usuario: {info['username']}")
print(f"Rol: {info['rol']}")
print(f"Grupos: {', '.join(info['grupos'])}")
print(f"Permisos totales: {info['permisos_totales']}")
print(f"Es staff: {info['es_staff']}")
print(f"Es superuser: {info['es_superuser']}")

# Ver permisos específicos
print("\nPermisos de producto:")
for perm in ['add_producto', 'change_producto', 'delete_producto', 'view_producto']:
    tiene = usuario.has_perm(f'apl_euphoria.{perm}')
    print(f"  {perm}: {'✅' if tiene else '❌'}")
```

## 🎓 Conceptos Importantes

### Diferencia entre User, UserRole y Group

```
User (Django)
  ↓ OneToOne
UserRole (customlogin) → Define el ROL (ADMIN, VENDEDOR, etc.)
  ↓ Signal automático
Group (Django) → Contiene los PERMISOS específicos
```

### Jerarquía de Permisos

```
1. is_superuser → Tiene TODOS los permisos (bypass)
2. Permisos directos del user → user.user_permissions
3. Permisos del grupo → user.groups.permissions
```

### Verificación de Permisos

```python
# Django verifica en este orden:
# 1. ¿Es superuser? → Sí: permite todo
# 2. ¿Tiene permiso directo? → Sí: permite
# 3. ¿Lo tiene por grupo? → Sí: permite
# 4. No tiene permiso → Deniega
```

---

## 💡 Tips y Buenas Prácticas

1. **Siempre usa grupos**, no asignes permisos directamente a usuarios
2. **Centraliza** la configuración en `grupospermisos.json`
3. **Verifica** después de cambios con `verificar_permisos_sistema`
4. **Documenta** los cambios en los permisos
5. **Prueba** con usuarios de cada rol

---

¿Necesitas más ejemplos? Consulta la documentación completa en `SISTEMA_PERMISOS_AUTOMATICOS.md`
