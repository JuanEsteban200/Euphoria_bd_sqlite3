# Sistema de Imágenes Seguras con Nombres Genéricos

## 📋 Descripción General

Este sistema implementa un manejo seguro de imágenes de productos con las siguientes características:

### ✨ Características Principales

1. **Nombres Genéricos**: Las imágenes se guardan con nombres genéricos tipo `IMG_abc123def456.jpg` en lugar de exponer el nombre original del archivo.

2. **URLs Firmadas con Tokens**: Las imágenes se sirven mediante URLs con tokens firmados que:
   - Verifican la autenticidad de la solicitud
   - Expiran después de 24 horas (configurable)
   - Previenen acceso directo no autorizado

3. **Limpieza Automática**: Las imágenes antiguas se eliminan automáticamente cuando se reemplazan por nuevas.

## 🔧 Componentes Implementados

### 1. Utilidades de Imágenes (`image_utils.py`)

Contiene las funciones principales para el manejo seguro de imágenes:

- **`generate_secure_filename(instance, filename)`**: Genera nombres únicos y genéricos para las imágenes
- **`generate_image_token(image_path, expiry_hours=24)`**: Crea tokens firmados para acceder a las imágenes
- **`verify_image_token(token)`**: Verifica la validez de un token
- **`get_secure_image_url(image_field, request=None)`**: Obtiene una URL segura para una imagen
- **`clean_old_image(image_field)`**: Elimina imágenes antiguas del sistema de archivos

### 2. Modelo Actualizado (`models.py`)

El modelo `Producto` fue actualizado para:

```python
class Producto(models.Model):
    # Los campos de imagen ahora usan generate_secure_filename
    imagen = models.ImageField(upload_to=generate_secure_filename, blank=True, null=True)
    imagen_2 = models.ImageField(upload_to=generate_secure_filename, blank=True, null=True)
    imagen_3 = models.ImageField(upload_to=generate_secure_filename, blank=True, null=True)
    
    def save(self, *args, **kwargs):
        # Limpia automáticamente las imágenes antiguas cuando se reemplazan
        # ...
```

### 3. Vista de Imágenes Seguras (`views.py`)

Nueva vista `secure_image_view(request, token)` que:
- Verifica el token de la solicitud
- Valida que el archivo existe y está dentro de MEDIA_ROOT
- Sirve el archivo de forma segura

### 4. Template Tags (`templatetags/image_tags.py`)

Tags personalizados para usar en las plantillas:

- **`{% secure_image_url producto.imagen %}`**: Genera una URL segura con token
- **`{{ producto.imagen|has_image }}`**: Verifica si hay imagen disponible
- **`{% get_image_name producto.imagen %}`**: Obtiene solo el nombre del archivo

### 5. URLs Configuradas

Nueva ruta agregada en `urls.py`:

```python
path('imagen-segura/<str:token>/', secure_image_view, name='secure_image'),
```

## 📝 Uso en Templates

### Antes (inseguro):
```html
{% if producto.imagen %}
    <img src="{{ producto.imagen.url }}" alt="{{ producto.nombre }}">
{% endif %}
```

### Después (seguro):
```html
{% load image_tags %}

{% if producto.imagen|has_image %}
    <img src="{% secure_image_url producto.imagen %}" alt="{{ producto.nombre }}">
{% endif %}
```

## 🔐 Seguridad

### Beneficios de Seguridad:

1. **Ocultación de Nombres Originales**: Los nombres genéricos no revelan información sobre el contenido
2. **Protección contra Hotlinking**: Los tokens expiran, previniendo enlaces externos permanentes
3. **Validación de Acceso**: Cada solicitud de imagen se verifica mediante firma criptográfica
4. **Prevención de Path Traversal**: Se valida que la ruta esté dentro de MEDIA_ROOT

### Configuración de Seguridad:

El tiempo de expiración de tokens se puede ajustar en `generate_image_token()`:

```python
token = generate_image_token(image_path, expiry_hours=24)  # Por defecto 24 horas
```

## 📂 Estructura de Archivos

Las imágenes se guardan en:
```
media/
└── productos/
    ├── IMG_a1b2c3d4e5f6.jpg
    ├── IMG_f6e5d4c3b2a1.png
    └── IMG_123456789abc.webp
```

## 🚀 Instalación y Configuración

### 1. Ejecutar Migraciones

Aunque no hay cambios en la estructura de la base de datos, se recomienda crear una migración:

```bash
python manage.py makemigrations
python manage.py migrate
```

### 2. Actualizar Plantillas

Las siguientes plantillas fueron actualizadas para usar el nuevo sistema:
- `Pagina_Ventas/productos.html`
- `Productos/lista_productos.html`
- `Productos/ajustar_inventario.html`
- `Productos/historial_inventario.html`
- `Secciones/prodestacados.html`

### 3. Verificar SECRET_KEY

Asegúrate de que tu proyecto Django tiene configurado `SECRET_KEY` en `settings.py`, ya que se usa para firmar los tokens.

## ⚙️ Configuración Avanzada

### Personalizar Tiempo de Expiración

Edita `image_utils.py`:

```python
def generate_image_token(image_path, expiry_hours=48):  # Cambiar a 48 horas
    # ...
```

### Personalizar Formato de Nombres

Edita la función `generate_secure_filename()` en `image_utils.py`:

```python
def generate_secure_filename(instance, filename):
    unique_id = uuid.uuid4().hex[:16]  # Más largo
    new_filename = f"PROD_{unique_id}{ext}"  # Cambiar prefijo
    # ...
```

## 🔄 Migración de Imágenes Existentes

Si ya tienes productos con imágenes en el sistema antiguo:

1. Las imágenes existentes seguirán funcionando
2. Al editar un producto y cargar una nueva imagen, se usará el nuevo sistema
3. La imagen antigua se eliminará automáticamente

### Script de Migración Opcional

Si quieres migrar todas las imágenes existentes a nombres genéricos, crea un comando de management:

```python
# management/commands/migrar_imagenes.py
from django.core.management.base import BaseCommand
from apl_euphoria.models import Producto
from apl_euphoria.image_utils import generate_secure_filename

class Command(BaseCommand):
    def handle(self, *args, **options):
        for producto in Producto.objects.all():
            if producto.imagen:
                # Código para renombrar y mover archivos
                pass
```

## 📊 Monitoreo

Para verificar que el sistema funciona correctamente:

1. **Revisa los logs**: Los errores de validación de tokens aparecerán en los logs de Django
2. **Inspecciona el HTML**: Las URLs de imágenes deben contener `/imagen-segura/` y un token largo
3. **Prueba la expiración**: Guarda una URL y verifica que expire después de 24 horas

## 🐛 Solución de Problemas

### Problema: Las imágenes no se cargan

**Solución**: Verifica que:
- El template tag `{% load image_tags %}` está presente
- La URL `secure_image` está registrada en `urls.py`
- El archivo existe en `MEDIA_ROOT/productos/`

### Problema: Token inválido o expirado

**Solución**: 
- Verifica que `SECRET_KEY` no haya cambiado
- Los tokens tienen 24 horas de validez por defecto

### Problema: Imágenes antiguas no se eliminan

**Solución**:
- Verifica permisos de escritura en la carpeta `media/productos/`
- Revisa que el método `save()` del modelo se está ejecutando correctamente

## 📚 Referencias

- Django File Uploads: https://docs.djangoproject.com/en/stable/topics/http/file-uploads/
- Django Signing: https://docs.djangoproject.com/en/stable/topics/signing/
- PIL/Pillow Documentation: https://pillow.readthedocs.io/

## 🎯 Mejoras Futuras

1. **Cache de Tokens**: Implementar cache para reducir generación de tokens
2. **CDN Integration**: Integrar con CDN manteniendo la seguridad
3. **Watermarking**: Agregar marcas de agua automáticas
4. **Compresión Automática**: Optimizar tamaño de imágenes al subirlas
5. **Thumbnails**: Generar miniaturas automáticas

## ✅ Checklist de Implementación

- [x] Crear `image_utils.py` con funciones de seguridad
- [x] Actualizar modelo `Producto` con nombres genéricos
- [x] Crear vista `secure_image_view()`
- [x] Agregar ruta en `urls.py`
- [x] Crear template tags en `image_tags.py`
- [x] Actualizar plantillas principales
- [ ] Ejecutar migraciones
- [ ] Probar carga de nuevas imágenes
- [ ] Verificar tokens en navegador
- [ ] Documentar para el equipo

---

**Fecha de Implementación**: 2026-01-21
**Versión**: 1.0
**Autor**: Sistema de Gestión Euphoria
