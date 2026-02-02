# 🔧 Documentación Técnica - Sistema de Backups

## 📋 Arquitectura del Sistema

### **Modelo de Datos** (models.py)

```python
class Backup(models.Model):
    ESTADO_CHOICES = [
        ('P', 'Pendiente'),
        ('C', 'Completado'),
        ('F', 'Fallido'),
    ]

    TIPO_CHOICES = [
        ('M', 'Manual'),
        ('A', 'Automático'),
    ]

    ORIGEN_CHOICES = [
        ('C', 'Creado'),
        ('S', 'Subido'),
    ]

    id_backup = models.AutoField(primary_key=True)
    nombre_archivo = models.CharField(max_length=255)
    ruta_archivo = models.CharField(max_length=500)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    tamanio = models.BigIntegerField(help_text="Tamaño en bytes")
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='P')
    tipo = models.CharField(max_length=1, choices=TIPO_CHOICES, default='M')
    origen = models.CharField(max_length=1, choices=ORIGEN_CHOICES, default='C')
    usuario = models.ForeignKey(Administrador, on_delete=models.SET_NULL, null=True, blank=True)
    descripcion = models.TextField(blank=True, null=True)
    mensaje_error = models.TextField(blank=True, null=True)
```

---

## 🛠️ Funciones Principales (views.py)

### 1. **BackupListView** (ListView)
**Propósito**: Listar y filtrar backups

**Filtros disponibles:**
- `estado`: P, C, F
- `tipo`: M, A
- `desde`: Fecha inicial (formato: YYYY-MM-DD)
- `hasta`: Fecha final (formato: YYYY-MM-DD)

**Template**: `Respaldosbk/Listar.html`

**Permisos**: Solo administradores (EsAdministradorMixin)

---

### 2. **crear_backup(request)** (AJAX POST)
**Propósito**: Crear un nuevo backup de la base de datos

**Flujo:**
1. Verificar permisos de administrador
2. Buscar binario `mysqldump`
3. Crear directorio `/backups/` si no existe
4. Generar nombre de archivo con timestamp
5. Crear registro en BD con estado 'P' (Pendiente)
6. Ejecutar `mysqldump` con subprocess
7. Actualizar estado:
   - 'C' (Completado) si exitoso
   - 'F' (Fallido) si hay error
8. Limpiar backups antiguos (>30 días)

**Comando mysqldump:**
```bash
mysqldump --host={host} --port={port} --user={user} --password={pass}
  --single-transaction --routines --triggers --events {database} > archivo.sql
```

**Respuesta JSON:**
```json
{
  "success": true,
  "message": "Respaldo creado exitosamente. Tamaño: 15.23 MB",
  "backup_id": 123,
  "filename": "backup_20251208_143052.sql",
  "size_mb": 15.23
}
```

**Errores comunes:**
- `mysqldump` no encontrado → Agregar MySQL al PATH
- Sin permisos en carpeta → Verificar permisos de escritura
- Error de conexión → Verificar credenciales de MySQL

---

### 3. **subir_backup(request)** (POST con archivo)
**Propósito**: Subir un archivo de backup existente

**Validaciones:**
- Extensión: Solo .sql
- Tamaño máximo: 500MB (configurable)
- Usuario: Solo administradores

**Flujo:**
1. Recibir archivo desde formulario
2. Validar extensión y tamaño
3. Generar nombre: `backup_subido_{timestamp}.sql`
4. Guardar archivo en `/backups/`
5. Crear registro en BD con:
   - estado = 'C' (Completado automáticamente)
   - origen = 'S' (Subido)
   - tipo = 'M' (Manual)

**Formulario (forms.py):**
```python
class SubirBackupForm(forms.Form):
    archivo_backup = forms.FileField(
        label='Archivo de backup',
        validators=[FileExtensionValidator(allowed_extensions=['sql'])]
    )
    descripcion = forms.CharField(
        label='Descripción',
        required=False,
        widget=forms.Textarea(attrs={'rows': 3})
    )
```

---

### 4. **restaurar_backup(request, backup_id)** (AJAX POST)
**Propósito**: Restaurar la base de datos desde un backup

**⚠️ IMPORTANTE**: Esta es la función que fue corregida para actualizar estados

**Flujo:**
1. Verificar permisos de administrador
2. Obtener registro de backup
3. Verificar que el archivo existe
4. Buscar binario `mysql`
5. Leer archivo SQL
6. Ejecutar `mysql` con subprocess
7. **NUEVO**: Actualizar estado del backup:
   - 'C' (Completado) si returncode == 0
   - 'F' (Fallido) si returncode != 0
   - Guardar stderr en `mensaje_error` si hay error

**Comando mysql:**
```bash
mysql --host={host} --port={port} --user={user} --password={pass}
  {database} < archivo.sql
```

**Código de actualización de estado:**
```python
if result.returncode == 0:
    # Actualizar el estado del backup a Completado
    backup.estado = 'C'
    backup.mensaje_error = None
    backup.save()
    
    return JsonResponse({
        'success': True,
        'message': f'Backup {backup.nombre_archivo} restaurado exitosamente.'
    })
else:
    # Actualizar el estado del backup a Fallido
    backup.estado = 'F'
    backup.mensaje_error = result.stderr
    backup.save()
    
    return JsonResponse({
        'success': False,
        'message': f'Error al restaurar respaldo: {result.stderr}'
    }, status=500)
```

**Manejo de excepciones:**
```python
except Exception as e:
    # Actualizar el estado del backup a Fallido
    try:
        backup.estado = 'F'
        backup.mensaje_error = str(e)
        backup.save()
    except:
        pass
    
    return JsonResponse({
        'success': False,
        'message': f'Error inesperado al restaurar: {str(e)}'
    }, status=500)
```

---

### 5. **cambiar_estado_backup(request, backup_id)** (AJAX POST)
**Propósito**: Cambiar manualmente el estado de un backup

**Parámetros:**
- `estado`: Nuevo estado ('P', 'C', 'F')

**Validaciones:**
- Solo administradores
- Estado debe ser válido

**Uso típico:**
- Marcar backup pendiente como completado
- Cancelar backup que no se completó

**Respuesta:**
```json
{
  "success": true,
  "message": "Estado del respaldo actualizado correctamente."
}
```

---

### 6. **eliminar_backup(request, backup_id)** (AJAX POST)
**Propósito**: Eliminar un backup (archivo y registro)

**Flujo:**
1. Verificar permisos
2. Obtener registro de backup
3. Eliminar archivo físico si existe
4. Eliminar registro de BD
5. Retornar resultado

**Consideraciones:**
- No verifica si hay dependencias
- Eliminación permanente
- No se puede deshacer

---

### 7. **descargar_backup(request, backup_id)** (GET)
**Propósito**: Descargar el archivo de backup

**Respuesta:** FileResponse con el archivo .sql

**Content-Type:** `application/sql`

**Content-Disposition:** `attachment; filename="{nombre_archivo}"`

---

### 8. **limpiar_backups_antiguos(request)** (GET)
**Propósito**: Eliminar backups con más de 30 días

**Función helper:**
```python
def limpiar_backups_antiguos():
    from datetime import timedelta
    fecha_limite = timezone.now() - timedelta(days=30)
    backups_antiguos = Backup.objects.filter(fecha_creacion__lt=fecha_limite)
    
    contador = 0
    for backup in backups_antiguos:
        if os.path.exists(backup.ruta_archivo):
            os.remove(backup.ruta_archivo)
        backup.delete()
        contador += 1
    
    return contador
```

---

## 🎨 Frontend (Listar.html)

### **DataTables Responsive Configuration**

```javascript
$('#tabla-backups').DataTable({
    responsive: {
        details: {
            type: 'column',
            target: 0  // Primera columna es el control de expansión
        }
    },
    columnDefs: [
        { 
            className: 'control', 
            orderable: false, 
            targets: 0,
            responsivePriority: 1  // Siempre visible
        },
        { 
            responsivePriority: 2, 
            targets: 2  // Nombre del archivo (importante)
        },
        { 
            responsivePriority: 3, 
            targets: 5  // Estado (importante)
        },
        { 
            responsivePriority: 1, 
            targets: -1  // Acciones (siempre visible)
        }
    ],
    order: [[2, 'desc']],  // Ordenar por fecha descendente
    language: {
        url: '{% static "json/es-ES.json" %}',
        // ... traducciones personalizadas
    }
});
```

**Prioridades de columnas:**
- **1**: Siempre visible (Control, Acciones)
- **2**: Ocultar último (Nombre)
- **3**: Ocultar antes que 2 (Estado)
- **Sin prioridad**: Ocultar primero (resto de columnas)

---

### **Validación de Archivos (JavaScript)**

```javascript
$('#archivo_backup').on('change', function() {
    const archivo = this.files[0];
    if (archivo) {
        // Validar extensión
        if (!archivo.name.endsWith('.sql')) {
            Swal.fire({
                title: 'Archivo inválido',
                text: 'Solo se permiten archivos con extensión .sql',
                icon: 'error',
                confirmButtonText: 'Aceptar'
            });
            this.value = '';
            return;
        }

        // Validar tamaño (500MB)
        const maxSize = 500 * 1024 * 1024;
        if (archivo.size > maxSize) {
            Swal.fire({
                title: 'Archivo muy grande',
                text: 'El archivo no puede superar los 500MB',
                icon: 'error',
                confirmButtonText: 'Aceptar'
            });
            this.value = '';
            return;
        }
    }
});
```

---

### **Subida de Archivos con AJAX**

```javascript
$('#formSubirBackup').on('submit', function(e) {
    e.preventDefault();
    
    const formData = new FormData(this);
    
    Swal.fire({
        title: 'Subiendo respaldo...',
        html: 'Por favor espere, esto puede tomar algunos minutos.',
        allowOutsideClick: false,
        didOpen: () => {
            Swal.showLoading();
        }
    });

    $.ajax({
        url: $(this).attr('action'),
        type: 'POST',
        data: formData,
        processData: false,  // Importante para FormData
        contentType: false,  // Importante para FormData
        success: function(response) {
            $('#modalSubirBackup').modal('hide');
            Swal.fire({
                title: '¡Éxito!',
                text: 'La copia de seguridad se ha subido correctamente',
                icon: 'success',
                confirmButtonText: 'Aceptar'
            }).then(() => {
                location.reload();
            });
        },
        error: function(xhr) {
            Swal.fire({
                title: 'Error',
                text: 'Error al subir la copia de seguridad',
                icon: 'error',
                confirmButtonText: 'Aceptar'
            });
        }
    });
});
```

---

## 📱 CSS Responsivo

### **Breakpoints**

```css
/* Móviles */
@media screen and (max-width: 768px) {
    .card-header {
        padding: 1rem;
    }
    
    .card-header h3 {
        font-size: 1.2rem;
        text-align: center;
    }
    
    .btn-crear-backup,
    .btn-limpiar-antiguos {
        font-size: 12px;
        padding: 0.5em 1em;
    }
    
    .btn-xs {
        padding: 0.25rem 0.4rem;
        font-size: 0.75rem;
    }
    
    .badge {
        font-size: 0.7rem;
        padding: 0.3em 0.5em;
    }
}

/* Tablets pequeños */
@media screen and (max-width: 576px) {
    .modal-dialog {
        margin: 0.5rem;
    }
    
    .modal-body {
        padding: 1rem;
    }
}
```

---

### **Estilos de Control de DataTables**

```css
/* Botón de expansión */
table.dataTable.dtr-inline.collapsed > tbody > tr[role="row"] > td:first-child:before {
    background-color: #28a745;  /* Verde cuando está cerrado */
    border-radius: 3px;
    box-shadow: 0 0 3px rgba(0,0,0,0.3);
}

/* Botón cuando está expandido */
table.dataTable.dtr-inline.collapsed > tbody > tr.parent > td:first-child:before {
    background-color: #dc3545;  /* Rojo cuando está abierto */
}
```

---

## 🔒 Seguridad

### **Permisos**

```python
class EsAdministradorMixin(UserPassesTestMixin):
    """Mixin para verificar que el usuario sea administrador"""
    
    def test_func(self):
        return hasattr(self.request.user, 'administrador')

    def handle_no_permission(self):
        messages.error(self.request, "Solo los administradores pueden acceder a esta funcionalidad.")
        return redirect('apl_euphoria:dashboard')
```

**Aplicado en:**
- ✅ BackupListView
- ✅ crear_backup
- ✅ subir_backup
- ✅ restaurar_backup
- ✅ cambiar_estado_backup
- ✅ eliminar_backup
- ✅ descargar_backup
- ✅ limpiar_backups_antiguos

---

### **Validación de Rutas**

```python
# Verificar que el archivo existe antes de operaciones
if not os.path.exists(backup.ruta_archivo):
    return JsonResponse({
        'success': False,
        'message': 'El archivo de respaldo no existe.'
    }, status=404)
```

---

### **CSRF Protection**

Todas las operaciones POST/DELETE usan CSRF tokens:

```javascript
headers: {
    'X-CSRFToken': '{{ csrf_token }}'
}
```

---

## 🗂️ Estructura de Archivos

```
app_euphoria/
├── backups/                          # Archivos de backup
│   ├── backup_20251208_143052.sql
│   ├── backup_subido_20251208_145623.sql
│   └── ...
├── apl_euphoria/
│   ├── models.py                     # Modelo Backup
│   ├── forms.py                      # SubirBackupForm
│   ├── urls.py                       # URLs de backups
│   ├── Views/
│   │   └── respaldos/
│   │       └── views.py              # Todas las funciones
│   └── templates/
│       └── Respaldosbk/
│           └── Listar.html           # Template principal
```

---

## 🔄 URLs (urls.py)

```python
urlpatterns = [
    path('backups/', BackupListView.as_view(), name='backup_lista'),
    path('backups/crear/', crear_backup, name='backup_crear'),
    path('backups/subir/', subir_backup, name='backup_subir'),
    path('backups/<int:backup_id>/restaurar/', restaurar_backup, name='backup_restaurar'),
    path('backups/<int:backup_id>/cambiar-estado/', cambiar_estado_backup, name='backup_cambiar_estado'),
    path('backups/<int:backup_id>/eliminar/', eliminar_backup, name='backup_eliminar'),
    path('backups/<int:backup_id>/descargar/', descargar_backup, name='backup_descargar'),
    path('backups/limpiar-antiguos/', limpiar_backups_antiguos, name='backup_limpiar'),
]
```

---

## 🧪 Testing

### **Probar Crear Backup**

```python
def test_crear_backup(self):
    self.client.login(username='admin', password='password')
    response = self.client.post(reverse('apl_euphoria:backup_crear'))
    self.assertEqual(response.status_code, 200)
    data = response.json()
    self.assertTrue(data['success'])
    self.assertIn('backup_id', data)
```

### **Probar Restaurar Backup**

```python
def test_restaurar_backup(self):
    backup = Backup.objects.create(
        nombre_archivo='test.sql',
        ruta_archivo='/path/to/test.sql',
        estado='C',
        tipo='M',
        origen='C'
    )
    response = self.client.post(
        reverse('apl_euphoria:backup_restaurar', args=[backup.id_backup])
    )
    backup.refresh_from_db()
    self.assertEqual(backup.estado, 'C')  # Debe seguir siendo C si fue exitoso
```

---

## 📊 Logs y Debugging

### **Agregar Logging**

```python
import logging

logger = logging.getLogger(__name__)

@login_required
@require_POST
def restaurar_backup(request, backup_id):
    logger.info(f"Iniciando restauración del backup {backup_id}")
    
    try:
        # ... código ...
        logger.info(f"Backup {backup_id} restaurado exitosamente")
    except Exception as e:
        logger.error(f"Error al restaurar backup {backup_id}: {str(e)}")
        raise
```

### **Configuración en settings.py**

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'backups.log',
        },
    },
    'loggers': {
        'apl_euphoria.Views.respaldos.views': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
```

---

## 🚀 Optimizaciones Futuras

### **1. Backups Incrementales**
- Implementar backups diferenciales
- Reducir tiempo y espacio

### **2. Compresión**
- Comprimir archivos .sql a .sql.gz
- Reducir espacio en disco

### **3. Almacenamiento en la Nube**
- Integrar con AWS S3, Google Cloud Storage
- Backups off-site automáticos

### **4. Notificaciones**
- Email cuando se completa un backup
- Alertas cuando falla un backup

### **5. Progreso en Tiempo Real**
- WebSockets para mostrar progreso
- Barra de progreso durante operaciones largas

### **6. Programación de Backups**
- Usar Celery para backups programados
- Configurar frecuencia desde la UI

---

## 📝 Notas de Desarrollo

### **Cambios Recientes (v2.0)**

1. ✅ **Actualización automática de estados**
   - `restaurar_backup()` ahora actualiza estado a 'C' o 'F'
   - Se guarda mensaje de error en caso de fallo

2. ✅ **Responsividad completa**
   - CSS mejorado para móviles
   - DataTables con columna de control
   - Prioridades de columnas configuradas

3. ✅ **Tildes en español**
   - Todos los mensajes actualizados
   - Botones "Aceptar" en lugar de "OK"

4. ✅ **Gestión manual de estados**
   - Función `cambiar_estado_backup()`
   - Botones para completar/cancelar backups pendientes

---

**Documentación actualizada:** Diciembre 2025
**Versión del sistema:** 2.0
**Framework:** Django 4.x+
**Base de datos:** MySQL 5.7+

