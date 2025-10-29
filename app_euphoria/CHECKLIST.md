# ✅ Checklist de Implementación - Sistema de Autenticación

## Pre-implementación (Ya Completado)

- [x] Crear módulo `customlogin`
- [x] Mover lógica de autenticación de `apl_euphoria` a `customlogin`
- [x] Crear modelo `UserRole` para gestión de roles
- [x] Crear vistas de login, logout y registro
- [x] Crear formularios personalizados
- [x] Crear decoradores para control de acceso
- [x] Crear template tags para roles
- [x] Crear middleware para usuarios inactivos
- [x] Configurar panel de administración
- [x] Eliminar funciones de autenticación de `apl_euphoria`
- [x] Eliminar campo `password` del modelo `Cliente`
- [x] Actualizar URLs principales
- [x] Actualizar `settings.py`
- [x] Crear migraciones
- [x] Crear documentación

## Post-implementación (Tareas Pendientes)

### 1. Aplicar Migraciones ⏳

```bash
cd "C:\Users\Juan Carlos 12082006\Downloads\Euphoria_bd_sqlite3\app_euphoria"
python manage.py migrate
```

**Estado:** 🔴 Pendiente

---

### 2. Asignar Roles a Usuarios Existentes ⏳

```bash
# Ver usuarios sin rol
python manage.py shell
>>> from django.contrib.auth.models import User
>>> from customlogin.models import UserRole
>>> User.objects.filter(role__isnull=True).count()

# Asignar roles
python manage.py assign_roles --role=CLIENTE
```

**Estado:** 🔴 Pendiente

---

### 3. Actualizar Templates ⏳

Buscar y reemplazar en **todos los templates** las siguientes URLs:

#### Archivo: `templates/*/login.html`, `header.html`, `sidebar.html`, etc.

**Buscar:**
- `{% url 'login' %}`
- `{% url 'logout' %}`
- `{% url 'registro' %}`

**Reemplazar por:**
- `{% url 'customlogin:login' %}`
- `{% url 'customlogin:logout' %}`
- `{% url 'customlogin:registro' %}`

**Lista de archivos probables a actualizar:**
- [ ] `apl_euphoria/templates/header.html`
- [ ] `apl_euphoria/templates/sidebar.html`
- [ ] `apl_euphoria/templates/account/login.html`
- [ ] `apl_euphoria/templates/Pagina_Ventas/*`
- [ ] Cualquier otro template con enlaces de login/logout

**Estado:** 🔴 Pendiente

---

### 4. Probar Autenticación ⏳

- [ ] **Probar Login:**
  - Ir a `http://localhost:8000/auth/login/`
  - Iniciar sesión con usuario existente
  - Verificar redirección correcta según rol

- [ ] **Probar Logout:**
  - Hacer clic en "Cerrar Sesión"
  - Verificar que redirige al index

- [ ] **Probar Registro:**
  - Ir a `http://localhost:8000/auth/registro/`
  - Crear nuevo usuario
  - Verificar que se crea con rol CLIENTE

- [ ] **Probar Roles:**
  - Verificar acceso al dashboard según rol
  - Probar decoradores de permisos

**Estado:** 🔴 Pendiente

---

### 5. Verificar Panel de Administración ⏳

- [ ] Ir a `/admin/`
- [ ] Ver sección "Customlogin" → "Roles de Usuarios"
- [ ] Verificar que se pueden ver y editar roles
- [ ] Probar cambio de rol de un usuario

**Estado:** 🔴 Pendiente

---

### 6. Agregar Decoradores a Vistas Existentes (Opcional) 📝

Identificar vistas que requieren permisos específicos y agregar decoradores:

#### Ejemplo: Vistas de Administrador

```python
# En apl_euphoria/Views/administrador/views.py
from customlogin.decorators import admin_required

@admin_required
class AdministradorListView(ListView):
    # ...
```

**Vistas sugeridas para proteger:**
- [ ] `AdministradorListView` - Solo ADMIN
- [ ] `VendedorListView` - Solo ADMIN
- [ ] `ProductoCreateView` - ADMIN y VENDEDOR
- [ ] `VentaListView` - ADMIN y VENDEDOR
- [ ] Dashboard - ADMIN, VENDEDOR, PROVEEDOR

**Estado:** 🟡 Opcional

---

### 7. Actualizar Templates con Template Tags (Opcional) 📝

Agregar template tags para mostrar/ocultar contenido según rol:

```html
{% load role_tags %}

<!-- Mostrar solo para admin -->
{% if request.user|is_admin %}
    <a href="{% url 'apl_euphoria:administrador_lista' %}">Gestionar Administradores</a>
{% endif %}

<!-- Mostrar para admin y vendedor -->
{% user_has_any_role request.user "ADMIN" "VENDEDOR" as puede_gestionar %}
{% if puede_gestionar %}
    <a href="{% url 'apl_euphoria:producto_lista' %}">Productos</a>
{% endif %}
```

**Templates sugeridos:**
- [ ] `sidebar.html` - Menú según rol
- [ ] `header.html` - Opciones según rol
- [ ] `dashboard.html` - Contenido según rol

**Estado:** 🟡 Opcional

---

### 8. Crear Usuarios de Prueba (Opcional) 📝

```bash
python manage.py shell
```

```python
from django.contrib.auth.models import User
from customlogin.models import UserRole

# Usuario Admin
admin = User.objects.create_user('admin', 'admin@euphoria.com', 'admin123')
UserRole.objects.create(user=admin, role='ADMIN')

# Usuario Vendedor
vendedor = User.objects.create_user('vendedor', 'vendedor@euphoria.com', 'vendedor123')
UserRole.objects.create(user=vendedor, role='VENDEDOR')

# Usuario Cliente
cliente = User.objects.create_user('cliente', 'cliente@euphoria.com', 'cliente123')
UserRole.objects.create(user=cliente, role='CLIENTE')
```

**Estado:** 🟡 Opcional

---

### 9. Configurar Middleware (Opcional) 📝

Agregar middleware en `settings.py`:

```python
MIDDLEWARE = [
    # ... otros middleware
    'customlogin.middleware.InactiveUserMiddleware',  # <-- Agregar
]
```

**Estado:** 🟡 Opcional

---

### 10. Testing (Recomendado) 🧪

- [ ] Escribir tests para decoradores
- [ ] Escribir tests para template tags
- [ ] Escribir tests para vistas de autenticación
- [ ] Escribir tests para asignación de roles

**Estado:** 🟡 Recomendado

---

## Verificación Final

Antes de dar por terminada la implementación, verificar:

- [ ] ✅ Migraciones aplicadas sin errores
- [ ] ✅ Todos los usuarios tienen rol asignado
- [ ] ✅ Login funciona correctamente
- [ ] ✅ Logout funciona correctamente
- [ ] ✅ Registro funciona correctamente
- [ ] ✅ Redirección según rol funciona
- [ ] ✅ No hay errores 500 en el servidor
- [ ] ✅ No hay errores en la consola del navegador
- [ ] ✅ Templates actualizados con nuevas URLs
- [ ] ✅ Panel de admin funciona correctamente

---

## Estado General

### Tareas Críticas (Obligatorias)
- 🔴 **Pendiente:** Aplicar migraciones
- 🔴 **Pendiente:** Asignar roles a usuarios existentes
- 🔴 **Pendiente:** Actualizar templates con nuevas URLs
- 🔴 **Pendiente:** Probar autenticación

### Tareas Opcionales
- 🟡 **Recomendado:** Agregar decoradores a vistas
- 🟡 **Recomendado:** Usar template tags en templates
- 🟡 **Recomendado:** Configurar middleware
- 🟡 **Opcional:** Crear usuarios de prueba
- 🟡 **Opcional:** Escribir tests

---

## Comandos Rápidos

### Aplicar todo de una vez:
```bash
cd "C:\Users\Juan Carlos 12082006\Downloads\Euphoria_bd_sqlite3\app_euphoria"

# 1. Aplicar migraciones
python manage.py migrate

# 2. Asignar roles
python manage.py assign_roles --role=CLIENTE

# 3. Iniciar servidor
python manage.py runserver
```

### Verificar estado:
```bash
# Ver usuarios sin rol
python manage.py shell -c "from django.contrib.auth.models import User; from customlogin.models import UserRole; print(f'Usuarios sin rol: {User.objects.filter(role__isnull=True).count()}')"

# Ver distribución de roles
python manage.py shell -c "from customlogin.models import UserRole; for r in ['ADMIN', 'VENDEDOR', 'CLIENTE', 'PROVEEDOR']: print(f'{r}: {UserRole.objects.filter(role=r).count()}')"
```

---

## Contacto y Soporte

Si tienes dudas o problemas:

1. 📖 Consulta `LEEME_PRIMERO.md`
2. 📚 Revisa `customlogin/README.md`
3. 💡 Mira ejemplos en `EJEMPLOS_USO.md`
4. 📋 Revisa cambios en `REFACTORIZACION.md`

---

**Última actualización:** 27 de Octubre de 2025

**Estado del proyecto:** ✅ Refactorización completa | 🔴 Implementación pendiente

