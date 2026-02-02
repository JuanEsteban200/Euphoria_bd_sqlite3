# 🖼️ Guía de Usuario - Sistema de Imágenes Seguras

## ¿Qué se implementó?

Se creó un sistema de seguridad para las imágenes de productos que:

1. **Oculta los nombres reales** de los archivos usando nombres genéricos
2. **Protege el acceso** mediante URLs temporales con tokens
3. **Limpia automáticamente** imágenes antiguas al actualizar productos

## 🎯 ¿Por qué es mejor?

### Antes:
```
Archivo subido: "foto_producto_secreto_2024.jpg"
URL visible: https://tusitio.com/media/productos/foto_producto_secreto_2024.jpg
❌ Cualquiera puede ver el nombre original
❌ URL permanente accesible para siempre
```

### Ahora:
```
Archivo subido: "foto_producto_secreto_2024.jpg"
Archivo guardado: "IMG_a1b2c3d4e5f6.jpg"
URL generada: https://tusitio.com/imagen-segura/cHJvZHVjdG9zL0lNR19hMWIyYzNkNGU1ZjYuanBnfDE3NjkxMzA2NzYu...
✅ Nombre original oculto
✅ URL temporal que expira en 24 horas
✅ Acceso controlado y seguro
```

## 📱 Cómo Usar (Para Administradores)

### 1. Crear un Nuevo Producto con Imagen

1. Ve a **Productos** → **Agregar Producto**
2. Llena los datos del producto
3. **Importante**: Carga las imágenes en los campos:
   - **Imagen**: Imagen principal del producto
   - **Imagen 2**: Segunda imagen (opcional)
   - **Imagen 3**: Tercera imagen (opcional)
4. Haz clic en **Guardar**

**¿Qué pasa tras bambalinas?**
- El archivo se guarda con un nombre genérico automáticamente
- Ejemplo: `mi_producto_bonito.jpg` → `IMG_abc123def456.jpg`

### 2. Editar un Producto con Imagen

1. Ve a **Productos** → encuentra el producto → **Editar**
2. Para **cambiar una imagen**: Selecciona un nuevo archivo
3. Para **mantener la imagen actual**: No toques el campo
4. Para **eliminar una imagen**: Marca la casilla "Clear" si está disponible
5. Haz clic en **Guardar**

**¿Qué pasa tras bambalinas?**
- Si cambias la imagen, la anterior se elimina automáticamente
- El nuevo archivo se guarda con nombre genérico

### 3. Ver Productos

Las imágenes se mostrarán automáticamente en:
- 📋 **Lista de productos** (administración)
- 🏪 **Página de ventas** (pública)
- 🔍 **Detalles del producto**
- 📦 **Pedidos y facturas**

**No necesitas hacer nada especial**, todo funciona automáticamente.

## 🔧 Comandos Útiles (Terminal)

### Ver Estadísticas del Sistema

```bash
cd app_euphoria
python test_imagenes_seguras.py
```

Esto te mostrará:
- Total de productos con imágenes
- Cobertura de imágenes
- Ejemplos de nombres generados

### Migrar Imágenes Antiguas (Opcional)

Si ya tenías productos con imágenes antes de esta actualización:

**Paso 1: Simular la migración (ver qué cambiaría)**
```bash
python manage.py migrar_imagenes --dry-run
```

**Paso 2: Aplicar la migración real**
```bash
python manage.py migrar_imagenes
```

Esto renombrará todas las imágenes existentes al nuevo formato seguro.

## ⚠️ Límites y Restricciones

### Tamaño de Archivos
- **Máximo**: 5 MB por imagen
- Si intentas subir algo más grande, recibirás un error

### Formatos Soportados
- ✅ JPG / JPEG
- ✅ PNG
- ✅ WEBP
- ✅ GIF
- ✅ BMP
- ❌ Otros formatos no están permitidos

### Dimensiones Recomendadas
- **Mínimo**: 100 x 100 píxeles
- **Máximo**: 4000 x 4000 píxeles
- **Recomendado**: 800 x 800 píxeles

## 🐛 Solución de Problemas Comunes

### Problema 1: "La imagen no se carga"

**Posibles causas:**
- El archivo es muy grande (>5MB)
- Formato no soportado
- Token expirado (después de 24 horas)

**Solución:**
- Verifica el tamaño y formato del archivo
- Reduce el tamaño si es necesario
- Recarga la página para generar un nuevo token

### Problema 2: "Hubo errores en el formulario"

**Causa común:**
- Otros campos del formulario tienen errores

**Solución:**
- Revisa todos los mensajes de error en el formulario
- Corrige los errores
- **Importante**: Tendrás que volver a cargar la imagen

### Problema 3: "La imagen desapareció al editar"

**Causa:**
- Si hay errores en el formulario, las imágenes cargadas se pierden

**Solución:**
- Corrige todos los errores primero
- Guarda el producto
- Luego edita nuevamente para agregar la imagen

## 💡 Consejos y Buenas Prácticas

### Al Subir Imágenes:

1. **Optimiza antes de subir**
   - Usa herramientas como TinyPNG o Squoosh
   - Mantén el tamaño bajo 1MB si es posible

2. **Usa nombres descriptivos** (aunque se oculten)
   - `crema-hidratante-nocturna.jpg` (Bien)
   - `IMG_20240101.jpg` (Regular)

3. **Formato recomendado: JPEG**
   - Mejor compresión para fotos
   - PNG solo para imágenes con transparencia

4. **Resolución adecuada**
   - Web: 800 x 800 px
   - Alta calidad: 1200 x 1200 px

### Al Gestionar Productos:

1. **Siempre agrega imagen principal**
   - Mejora la experiencia del usuario
   - Aumenta las ventas

2. **Usa las 3 imágenes disponibles**
   - Muestra diferentes ángulos
   - Destaca características especiales

3. **Mantén imágenes actualizadas**
   - Elimina productos descontinuados
   - Actualiza fotos de baja calidad

## 📊 Monitoreo y Mantenimiento

### Revisar Espacio en Disco

Las imágenes se guardan en: `media/productos/`

Para ver cuánto espacio ocupan:
```bash
# En Windows PowerShell
Get-ChildItem "media\productos" -Recurse | Measure-Object -Property Length -Sum
```

### Limpieza de Imágenes Huérfanas

Si alguna vez necesitas limpiar imágenes sin productos asociados (avanzado):

```bash
python manage.py shell
```

```python
import os
from django.conf import settings
from apl_euphoria.models import Producto

# Obtener todas las imágenes en uso
imagenes_en_uso = set()
for p in Producto.objects.all():
    if p.imagen: imagenes_en_uso.add(p.imagen.name)
    if p.imagen_2: imagenes_en_uso.add(p.imagen_2.name)
    if p.imagen_3: imagenes_en_uso.add(p.imagen_3.name)

# Listar archivos en disco
media_dir = os.path.join(settings.MEDIA_ROOT, 'productos')
archivos_disco = os.listdir(media_dir)

# Encontrar huérfanos
huerfanos = [f for f in archivos_disco if f'productos/{f}' not in imagenes_en_uso]
print(f"Archivos huérfanos: {len(huerfanos)}")
```

## 🔐 Seguridad - Lo Que Necesitas Saber

### ✅ Qué Está Protegido:

1. **Nombres de archivos**: No se revelan los nombres originales
2. **Acceso directo**: No se puede acceder sin token válido
3. **Enlaces temporales**: Los tokens expiran en 24 horas
4. **Validación**: Solo se aceptan tipos de archivo seguros

### ⚠️ Qué NO Está Protegido:

1. **Contenido de la imagen**: Las imágenes siguen siendo visibles cuando se cargan
2. **Descarga**: Los usuarios pueden descargar imágenes visibles
3. **Captura de pantalla**: Los usuarios pueden capturar lo que ven

### 🎯 Objetivo de la Seguridad:

Este sistema **no es** para ocultar completamente las imágenes. Su objetivo es:
- Profesionalizar el manejo de archivos
- Prevenir acceso no autorizado a URLs
- Evitar que se indexen URLs permanentes
- Facilitar la gestión y limpieza

## 📞 Soporte

### Si tienes problemas:

1. **Revisa esta guía** primero
2. **Verifica los requisitos** (tamaño, formato)
3. **Prueba con otra imagen** para descartar problemas con el archivo
4. **Consulta los logs** del sistema si tienes acceso

### Reportar Problemas:

Incluye esta información:
- ¿Qué estabas intentando hacer?
- ¿Qué error apareció exactamente?
- ¿Tamaño y formato del archivo?
- Captura de pantalla del error

---

## 🎉 ¡Listo para Usar!

El sistema está completamente configurado y listo. Simplemente:
1. Crea o edita productos
2. Sube imágenes como siempre
3. El sistema se encarga del resto automáticamente

**No necesitas hacer nada especial. Todo funciona de forma transparente.**

---

**Última actualización**: 2026-01-21  
**Versión**: 1.0  
**Estado**: ✅ Producción
