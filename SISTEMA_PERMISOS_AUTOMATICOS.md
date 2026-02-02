# 🔐 Sistema de Permisos Automáticos por Rol

Este sistema asigna automáticamente grupos de permisos de Django a los usuarios según su rol en el sistema.

## 📋 Descripción

El sistema implementa una gestión automática de permisos donde:
- Cada **rol** (ADMIN, VENDEDOR, CLIENTE, PROVEEDOR) tiene un **grupo de Django** asociado
- Los **grupos** contienen los **permisos** específicos para cada rol
- Los permisos se **asignan automáticamente** cuando se crea o actualiza un usuario
- Los permisos están definidos en el archivo `fixtures/grupospermisos.json`

## 🗂️ Estructura de Archivos

```
app_euphoria/
├── apl_euphoria/
│   ├── fixtures/
│   │   └── grupospermisos.json          # ← Configuración de permisos
│   ├── management/
│   │   └── commands/
│   │       ├── cargar_permisos_grupos.py      # Comando para cargar permisos
│   │       ├── sincronizar_permisos_usuarios.py  # Sincronizar usuarios existentes
│   │       └── verificar_permisos_sistema.py  # Verificar estado del sistema
│   ├── permissions_utils.py             # Utilidades de permisos
│   └── signals.py                       # Asignación automática
└── customlogin/
    └── signals.py                       # Signal para UserRole
```

## 🎯 Mapeo de Roles a Grupos

| Rol        | Grupo de Django        | Permisos                                    |
|------------|------------------------|---------------------------------------------|
| ADMIN      | Administrador_group    | Acceso completo a todas las funcionalidades |
| VENDEDOR   | Vendedor_group         | Gestión de ventas, productos, clientes      |
| CLIENTE    | Cliente_group          | Ver productos, realizar compras             |
| PROVEEDOR  | Proveedor_group        | Gestión de proveedores y compras            |

## 🚀 Instalación y Configuración

### 1. Cargar los Grupos y Permisos

Este comando lee el archivo `grupospermisos.json` y crea/actualiza los grupos con sus permisos:

```bash
python manage.py cargar_permisos_grupos
```

**Salida esperada:**
```
📂 Leyendo archivo: .../fixtures/grupospermisos.json
✨ Grupo creado: Administrador_group
   → 150 permisos asignados a Administrador_group
✨ Grupo creado: Vendedor_group
   → 85 permisos asignados a Vendedor_group
...
✅ RESUMEN DE LA OPERACIÓN:
   • Grupos creados: 4
   • Grupos actualizados: 0
   • Total de permisos asignados: 450
🎉 Grupos y permisos cargados exitosamente
```

### 2. Sincronizar Usuarios Existentes

Si ya tienes usuarios en el sistema, sincroniza sus permisos:

```bash
python manage.py sincronizar_permisos_usuarios
```

**Con información detallada:**
```bash
python manage.py sincronizar_permisos_usuarios --verbose
```

**Salida esperada:**
```
🔐 SINCRONIZACIÓN DE PERMISOS POR ROL
📊 Total de usuarios a procesar: 15

   ✅ admin → ADMIN
   ✅ vendedor1 → VENDEDOR
   ✅ cliente1 → CLIENTE
...
📈 RESUMEN DE LA SINCRONIZACIÓN:
   • Total procesados: 15
   • Exitosos: 15
   • Fallidos: 0
🎉 Sincronización completada exitosamente
```

### 3. Verificar el Estado del Sistema

Para verificar que todo está configurado correctamente:

```bash
python manage.py verificar_permisos_sistema
```

**Verificar un usuario específico:**
```bash
python manage.py verificar_permisos_sistema --usuario admin
```

**Verificar usuarios de un rol:**
```bash
python manage.py verificar_permisos_sistema --rol ADMIN
```

## ⚙️ Funcionamiento Automático

### Asignación Automática de Grupos

Cuando se crea o actualiza un `UserRole`, el sistema **automáticamente**:

1. **Detecta** el cambio mediante un signal de Django
2. **Limpia** los grupos anteriores del usuario
3. **Asigna** el grupo correspondiente al nuevo rol
4. **Registra** la operación en los logs

```python
# Ejemplo: Al crear un administrador
user = User.objects.create_user('nuevo_admin', 'admin@example.com', 'password')
UserRole.objects.create(user=user, role='ADMIN')
# → Automáticamente se asigna al grupo "Administrador_group" ✅
```

### Signals Implementados

#### 1. Signal en `customlogin/signals.py`

```python
@receiver(post_save, sender=UserRole)
def asignar_grupo_permisos_por_rol(sender, instance, created, **kwargs):
    """Asigna automáticamente el grupo de permisos al crear/actualizar UserRole"""
    from apl_euphoria.permissions_utils import asignar_grupo_por_rol
    grupo = asignar_grupo_por_rol(instance.user, instance.role)
```

Este signal se ejecuta **automáticamente** cuando:
- Se crea un nuevo UserRole
- Se actualiza el rol de un usuario existente

## 🔧 Personalización

### Modificar Permisos de un Grupo

1. **Edita** el archivo `fixtures/grupospermisos.json`
2. **Recarga** los permisos:
   ```bash
   python manage.py cargar_permisos_grupos
   ```
3. Los cambios se aplican **inmediatamente** a todos los usuarios del grupo

### Agregar un Nuevo Grupo

1. **Agrega** el grupo en `grupospermisos.json`:
   ```json
   {
     "model": "auth.group",
     "pk": 5,
     "fields": {
       "name": "NuevoGrupo_group",
       "permissions": [...]
     }
   }
   ```

2. **Actualiza** el mapeo en `permissions_utils.py`:
   ```python
   ROLE_TO_GROUP = {
       'ADMIN': 'Administrador_group',
       'VENDEDOR': 'Vendedor_group',
       'CLIENTE': 'Cliente_group',
       'PROVEEDOR': 'Proveedor_group',
       'NUEVO_ROL': 'NuevoGrupo_group',  # ← Agregar aquí
   }
   ```

3. **Carga** los nuevos permisos:
   ```bash
   python manage.py cargar_permisos_grupos
   ```

## 📊 Verificación y Diagnóstico

### Ver Permisos de un Usuario

```python
from apl_euphoria.permissions_utils import verificar_permisos_usuario
from django.contrib.auth.models import User

user = User.objects.get(username='admin')
info = verificar_permisos_usuario(user)
print(info)
```

**Salida:**
```python
{
    'username': 'admin',
    'rol': 'ADMIN',
    'grupos': ['Administrador_group'],
    'permisos_directos': 0,
    'permisos_por_grupo': 150,
    'permisos_totales': 150,
    'es_staff': True,
    'es_superuser': True
}
```

### Sincronizar un Usuario Específico

```python
from apl_euphoria.permissions_utils import sincronizar_permisos_usuario
from django.contrib.auth.models import User

user = User.objects.get(username='vendedor1')
exito = sincronizar_permisos_usuario(user)
print(f"Sincronización: {'✅ Exitosa' if exito else '❌ Fallida'}")
```

## 🐛 Solución de Problemas

### Problema: Usuario sin permisos

**Síntoma:** Un usuario tiene rol pero no puede acceder a las funciones

**Solución:**
```bash
# 1. Verificar el estado del usuario
python manage.py verificar_permisos_sistema --usuario nombre_usuario

# 2. Sincronizar sus permisos
python manage.py sincronizar_permisos_usuarios

# 3. Verificar de nuevo
python manage.py verificar_permisos_sistema --usuario nombre_usuario
```

### Problema: Grupos no existen

**Síntoma:** Error "Grupo no encontrado" en los logs

**Solución:**
```bash
# Cargar los grupos desde el archivo JSON
python manage.py cargar_permisos_grupos
```

### Problema: Permisos desactualizados

**Síntoma:** Los cambios en grupospermisos.json no se reflejan

**Solución:**
```bash
# 1. Recargar los grupos
python manage.py cargar_permisos_grupos

# 2. Los permisos se aplican automáticamente a los usuarios
# No es necesario sincronizar nuevamente
```

## 📝 Logs y Monitoreo

El sistema registra todas las operaciones en los logs de Django:

```python
import logging
logger = logging.getLogger(__name__)

# Mensajes típicos:
# "Usuario 'admin' asignado al grupo 'Administrador_group'"
# "Grupo 'Vendedor_group' no existe en la base de datos"
```

Para ver los logs en tiempo real durante el desarrollo:

```python
# settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'apl_euphoria': {
            'handlers': ['console'],
            'level': 'INFO',
        },
    },
}
```

## 🎯 Mejores Prácticas

1. **Siempre** carga los grupos antes de crear usuarios:
   ```bash
   python manage.py cargar_permisos_grupos
   ```

2. **Verifica** el estado después de cambios importantes:
   ```bash
   python manage.py verificar_permisos_sistema
   ```

3. **Mantén sincronizado** el archivo `grupospermisos.json` con los cambios del sistema

4. **Prueba** los permisos después de modificarlos:
   - Inicia sesión con un usuario de cada rol
   - Verifica que puede/no puede acceder a las funciones correctas

5. **Documenta** los cambios en los permisos cuando modifiques `grupospermisos.json`

## 🔄 Flujo de Trabajo Típico

### Al Iniciar un Proyecto

```bash
# 1. Ejecutar migraciones
python manage.py migrate

# 2. Cargar grupos y permisos
python manage.py cargar_permisos_grupos

# 3. Crear superusuario
python manage.py createsuperuser

# 4. Verificar sistema
python manage.py verificar_permisos_sistema
```

### Al Agregar Usuarios

```bash
# Los permisos se asignan automáticamente
# Pero puedes verificar:
python manage.py verificar_permisos_sistema --usuario nuevo_usuario
```

### Al Modificar Permisos

```bash
# 1. Editar fixtures/grupospermisos.json

# 2. Recargar permisos
python manage.py cargar_permisos_grupos

# 3. Verificar cambios
python manage.py verificar_permisos_sistema
```

## 📚 Referencias

- **Django Permissions**: https://docs.djangoproject.com/en/5.0/topics/auth/default/#permissions-and-authorization
- **Django Groups**: https://docs.djangoproject.com/en/5.0/topics/auth/default/#groups
- **Signals**: https://docs.djangoproject.com/en/5.0/topics/signals/

## ✅ Checklist de Implementación

- [x] Archivo `grupospermisos.json` movido a `fixtures/`
- [x] Comando `cargar_permisos_grupos` creado
- [x] Comando `sincronizar_permisos_usuarios` creado
- [x] Comando `verificar_permisos_sistema` creado
- [x] Módulo `permissions_utils.py` implementado
- [x] Signal para asignación automática implementado
- [ ] **Ejecutar:** `python manage.py cargar_permisos_grupos`
- [ ] **Ejecutar:** `python manage.py sincronizar_permisos_usuarios`
- [ ] **Verificar:** `python manage.py verificar_permisos_sistema`

## 🎉 Ventajas del Sistema

✅ **Automático**: Los permisos se asignan sin intervención manual  
✅ **Centralizado**: Toda la configuración en un archivo JSON  
✅ **Consistente**: Todos los usuarios del mismo rol tienen los mismos permisos  
✅ **Auditable**: Logs de todas las operaciones  
✅ **Flexible**: Fácil de modificar y extender  
✅ **Seguro**: Usa el sistema nativo de permisos de Django  

---

**¿Necesitas ayuda?** Consulta los logs o ejecuta:
```bash
python manage.py verificar_permisos_sistema
```
