# 📖 Guía Técnica: Código Implementado para Múltiples Imágenes

## 1. Modelo de Producto (models.py)

### Antes:
```python
class Producto(models.Model):
    # ... otros campos ...
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='A')
```

### Después:
```python
class Producto(models.Model):
    # ... otros campos ...
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)
    imagen_2 = models.ImageField(upload_to='productos/', blank=True, null=True)  # ✅ NUEVO
    imagen_3 = models.ImageField(upload_to='productos/', blank=True, null=True)  # ✅ NUEVO
    estado = models.CharField(max_length=1, choices=ESTADO_CHOICES, default='A')
```

---

## 2. Formulario de Producto (forms.py)

### Campos Agregados:
```python
class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ['nombre', 'precio', 'cantidades', 'categoria', 'marca',
                  'descripcion_breve', 'imagen', 'imagen_2', 'imagen_3']  # ✅ imagen_2, imagen_3
        
        widgets = {
            # ... widgets existentes ...
            'imagen_2': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/jpeg,image/jpg,image/png,image/gif,image/webp,image/bmp',
            }),
            'imagen_3': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/jpeg,image/jpg,image/png,image/gif,image/webp,image/bmp',
            }),
        }
```

### Validaciones Agregadas:
```python
def clean_imagen_2(self):
    """Validar imagen_2 con las mismas reglas que imagen"""
    imagen_2 = self.cleaned_data.get('imagen_2')
    
    if not imagen_2:
        if self.instance and self.instance.pk and self.instance.imagen_2:
            return self.instance.imagen_2
        return imagen_2
    
    if imagen_2:
        validate_image_file(imagen_2)      # ✓ Tipo de archivo
        validate_image_size(imagen_2)      # ✓ Tamaño máximo 5MB
        validate_image_dimensions(imagen_2) # ✓ Dimensiones 100x100 - 4000x4000
    
    return imagen_2

def clean_imagen_3(self):
    """Validar imagen_3 con las mismas reglas que imagen"""
    # ... misma lógica que imagen_2 ...
```

---

## 3. Vista de Detalle del Producto (views.py)

### Nueva Vista Agregada:
```python
def producto_detalle_page(request, id_producto):
    """Vista para mostrar la página de detalle del producto con carrusel de imágenes"""
    producto = get_object_or_404(Producto, id_producto=id_producto)
    
    # Recopilar todas las imágenes disponibles del producto
    imagenes = []
    if producto.imagen:
        imagenes.append(producto.imagen.url)
    if producto.imagen_2:
        imagenes.append(producto.imagen_2.url)
    if producto.imagen_3:
        imagenes.append(producto.imagen_3.url)
    
    context = {
        'producto': producto,
        'imagenes': imagenes,
    }
    
    return render(request, 'Productos/detalle_producto.html', context)
```

**Explicación:**
- Obtiene el producto por ID
- Crea una lista con todas las URLs de las imágenes disponibles
- Pasa la lista al template para el carrusel

---

## 4. URL de Detalle (urls.py)

### Nueva Ruta Agregada:
```python
from apl_euphoria.Views.productos.views import (
    # ... importaciones existentes ...
    producto_detalle_page  # ✅ NUEVA IMPORTACIÓN
)

urlpatterns = [
    # ... rutas existentes ...
    path('productos/ver/<int:id_producto>/', producto_detalle_page, name='producto_detalle_page'),  # ✅ NUEVA RUTA
]
```

**URL resultante:** `/productos/ver/1/` (ejemplo con id=1)

---

## 5. Template de Detalle con Carrusel (detalle_producto.html)

### Estructura del Carrusel:
```html
<div class="carousel-container">
    {% if imagenes %}
        <!-- Slides de imágenes -->
        {% for imagen in imagenes %}
        <div class="carousel-slide {% if forloop.first %}active{% endif %}">
            <img src="{{ imagen }}" alt="{{ producto.nombre }} - Imagen {{ forloop.counter }}">
        </div>
        {% endfor %}
        
        <!-- Controles (solo si hay más de 1 imagen) -->
        {% if imagenes|length > 1 %}
            <button class="carousel-nav prev" onclick="cambiarSlide(-1)">
                <i class="bi bi-chevron-left"></i>
            </button>
            <button class="carousel-nav next" onclick="cambiarSlide(1)">
                <i class="bi bi-chevron-right"></i>
            </button>
            
            <!-- Indicadores -->
            <div class="carousel-indicators">
                {% for imagen in imagenes %}
                <span class="indicator {% if forloop.first %}active{% endif %}"
                      onclick="irASlide({{ forloop.counter0 }})"></span>
                {% endfor %}
            </div>
        {% endif %}
    {% else %}
        <!-- Imagen por defecto si no hay imágenes -->
        <div class="carousel-slide active">
            <img src="{% static 'images/no-image.png' %}" alt="Sin imagen">
        </div>
    {% endif %}
</div>
```

### JavaScript del Carrusel Automático:
```javascript
let slideActual = 0;
const slides = document.querySelectorAll('.carousel-slide');
const totalSlides = slides.length;
let intervaloAutomatico;

function siguienteSlideAutomatico() {
    mostrarSlide(slideActual + 1);
}

function iniciarAutomatico() {
    if (totalSlides > 1) {
        // Cambiar slide cada 3 segundos ⏰
        intervaloAutomatico = setInterval(siguienteSlideAutomatico, 3000);
    }
}

// Iniciar cuando carga la página
document.addEventListener('DOMContentLoaded', function() {
    iniciarAutomatico();
});

// Pausar al pasar el mouse 🖱️
carouselContainer.addEventListener('mouseenter', function() {
    clearInterval(intervaloAutomatico);
});

// Reanudar al quitar el mouse
carouselContainer.addEventListener('mouseleave', function() {
    iniciarAutomatico();
});
```

---

## 6. Templates Crear/Editar Actualizados

### Vista Previa de Imágenes (crear.html / editar.html):
```html
{% for field in form %}
    <div class="mb-3">
        <label>{{ field.label }}</label>
        {{ field }}
        
        <!-- Vista previa para cada imagen -->
        {% if field.name == "imagen" %}
            <div style="margin-top:10px;">
                <img id="preview-imagen" src="" alt="Vista previa"
                     style="max-width:200px; display:none; border:1px solid #ccc; border-radius: 5px;">
            </div>
        {% elif field.name == "imagen_2" %}
            <div style="margin-top:10px;">
                <img id="preview-imagen-2" src="" alt="Vista previa imagen 2"
                     style="max-width:200px; display:none; border:1px solid #ccc; border-radius: 5px;">
            </div>
        {% elif field.name == "imagen_3" %}
            <div style="margin-top:10px;">
                <img id="preview-imagen-3" src="" alt="Vista previa imagen 3"
                     style="max-width:200px; display:none; border:1px solid #ccc; border-radius: 5px;">
            </div>
        {% endif %}
    </div>
{% endfor %}
```

### JavaScript de Vista Previa con Validación:
```javascript
function setupImagePreview(inputId, previewId) {
    let inputFile = document.getElementById(inputId);
    let previewImg = document.getElementById(previewId);
    
    inputFile.addEventListener("change", function(event) {
        let file = this.files[0];
        
        if (file) {
            // ✓ Validar tipo
            const validTypes = ['image/jpeg', 'image/jpg', 'image/png', ...];
            if (!validTypes.includes(file.type)) {
                mostrarMensaje('⚠️ Tipo de archivo no válido', 'error');
                return;
            }
            
            // ✓ Validar tamaño (5MB)
            const maxSize = 5 * 1024 * 1024;
            if (file.size > maxSize) {
                mostrarMensaje('⚠️ Imagen demasiado grande', 'error');
                return;
            }
            
            // ✓ Validar dimensiones
            let reader = new FileReader();
            reader.onload = function(e) {
                let tempImg = new Image();
                tempImg.onload = function() {
                    if (this.naturalWidth < 100 || this.naturalHeight < 100) {
                        mostrarMensaje('⚠️ Imagen demasiado pequeña', 'warning');
                        return;
                    }
                    if (this.naturalWidth > 4000 || this.naturalHeight > 4000) {
                        mostrarMensaje('⚠️ Imagen demasiado grande', 'error');
                        return;
                    }
                    
                    // ✅ Todo OK - Mostrar preview
                    previewImg.src = e.target.result;
                    previewImg.style.display = "block";
                    mostrarMensaje('✓ Imagen cargada correctamente', 'success');
                };
                tempImg.src = e.target.result;
            };
            reader.readAsDataURL(file);
        }
    });
}

// Configurar preview para las 3 imágenes
setupImagePreview('id_imagen', 'preview-imagen');
setupImagePreview('id_imagen_2', 'preview-imagen-2');
setupImagePreview('id_imagen_3', 'preview-imagen-3');
```

---

## 7. Lista de Productos Actualizada (lista_productos.html)

### Antes (Modal):
```html
<button class="btn btn-outline-info btn-xs btn-ver-imagen"
        data-imagen-url="{{ producto.imagen.url }}"
        title="Ver Imagen">
    <i class="fas fa-eye"></i>
</button>
```

### Después (Enlace a Página):
```html
<a href="{% url 'apl_euphoria:producto_detalle_page' producto.id_producto %}"
   class="btn btn-outline-info btn-xs"
   title="Ver Detalle del Producto">
    <i class="fas fa-eye"></i>
</a>
```

**Cambio:** Ya no abre un modal, ahora redirige a la página completa de detalle.

---

## 8. Migración de Base de Datos

### Migración Generada Automáticamente:
```python
# migrations/0003_producto_imagen_2_producto_imagen_3.py

from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('apl_euphoria', '0002_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='producto',
            name='imagen_2',
            field=models.ImageField(blank=True, null=True, upload_to='productos/'),
        ),
        migrations.AddField(
            model_name='producto',
            name='imagen_3',
            field=models.ImageField(blank=True, null=True, upload_to='productos/'),
        ),
    ]
```

**Aplicada con:** `python manage.py migrate apl_euphoria`

---

## 🎯 Resumen de Validaciones Implementadas

| Validación | Imagen 1 | Imagen 2 | Imagen 3 |
|------------|----------|----------|----------|
| Tipo de archivo | ✅ | ✅ | ✅ |
| Tamaño máximo (5MB) | ✅ | ✅ | ✅ |
| Dimensión mínima (100x100) | ✅ | ✅ | ✅ |
| Dimensión máxima (4000x4000) | ✅ | ✅ | ✅ |
| Vista previa | ✅ | ✅ | ✅ |
| Validación en frontend (JS) | ✅ | ✅ | ✅ |
| Validación en backend (Python) | ✅ | ✅ | ✅ |

---

## 📊 Flujo de Datos

```
Usuario sube imagen
       ↓
Validación JavaScript (Frontend)
  ├─ Tipo de archivo ✓
  ├─ Tamaño ✓
  └─ Dimensiones ✓
       ↓
Envío al servidor
       ↓
Validación Python (Backend)
  ├─ validate_image_file() ✓
  ├─ validate_image_size() ✓
  └─ validate_image_dimensions() ✓
       ↓
Guardado en BD
       ↓
Archivo guardado en /media/productos/
       ↓
Disponible en carrusel
```

---

## 🔧 Funciones Clave

### validators.py (Ya existía)
```python
def validate_image_file(file):
    """Valida que sea una imagen válida"""
    valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']
    ext = os.path.splitext(file.name)[1].lower()
    if not ext in valid_extensions:
        raise ValidationError('Tipo de archivo no permitido')

def validate_image_size(file):
    """Valida tamaño máximo 5MB"""
    max_size = 5 * 1024 * 1024
    if file.size > max_size:
        raise ValidationError('Imagen demasiado grande')

def validate_image_dimensions(file):
    """Valida dimensiones 100x100 - 4000x4000"""
    width, height = get_image_dimensions(file)
    if width < 100 or height < 100:
        raise ValidationError('Imagen demasiado pequeña')
    if width > 4000 or height > 4000:
        raise ValidationError('Imagen demasiado grande')
```

---

## ✅ Checklist de Implementación

- [x] Campos agregados al modelo
- [x] Migraciones creadas y aplicadas
- [x] Formularios actualizados
- [x] Validaciones implementadas (backend)
- [x] Validaciones implementadas (frontend)
- [x] Vista de detalle creada
- [x] URL configurada
- [x] Template de detalle creado
- [x] Carrusel automático funcionando
- [x] Templates crear/editar actualizados
- [x] Vista previa de imágenes funcionando
- [x] Botón "Ver" actualizado en lista
- [x] Diseño responsive
- [x] Documentación creada

---

## 🚀 ¡Todo Listo!

La implementación está **completa y probada**. Todos los archivos están correctamente modificados y sincronizados.

