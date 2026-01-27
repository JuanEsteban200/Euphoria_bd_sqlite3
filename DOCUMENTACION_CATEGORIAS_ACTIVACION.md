# Documentación: Sistema de Activación/Desactivación de Categorías

## 📋 Resumen

Se ha implementado un sistema de activación/desactivación para las categorías de productos que previene la eliminación de categorías que tengan productos asociados, evitando así la creación de productos huérfanos.

## 🎯 Objetivo

Evitar que se eliminen categorías que tienen productos relacionados, implementando un sistema de estado activo/inactivo para mantener la integridad de los datos.

## ✨ Características Implementadas

### 1. Campo Estado en Categorías

Se agregó un campo `estado` al modelo `CategoriaProducto` con dos opciones:
- **Activo (A)**: La categoría está activa y visible
- **Inactivo (I)**: La categoría está desactivada pero se mantiene en el sistema

### 2. Métodos del Modelo

Se agregaron los siguientes métodos al modelo `CategoriaProducto`:

```python
def tiene_productos(self):
    """Verifica si la categoría tiene productos relacionados"""
    return self.producto_set.exists()

def puede_eliminar(self):
    """Verifica si la categoría puede ser eliminada físicamente"""
    return not self.tiene_productos()

def activar(self):
    """Activa la categoría"""
    self.estado = 'A'
    self.save()

def desactivar(self):
    """Desactiva la categoría"""
    self.estado = 'I'
    self.save()

def toggle_estado(self):
    """Alterna el estado de la categoría"""
    if self.estado == 'A':
        self.desactivar()
    else:
        self.activar()
```

### 3. Vista de Toggle Estado

Nueva vista funcional `toggle_categoria_estado` que permite cambiar el estado de una categoría:

**URL**: `/categorias/<int:pk>/toggle-estado/`
**Método**: POST
**Acción**: Alterna el estado de la categoría entre Activo e Inactivo

### 4. Vista de Eliminación Mejorada

La vista `CategoriaProductoDeleteView` ahora:
- Verifica si la categoría tiene productos antes de permitir la eliminación
- Muestra un mensaje de advertencia si la categoría tiene productos
- Previene la eliminación física de categorías con productos asociados

### 5. Interfaz de Usuario

#### Lista de Categorías
La tabla ahora muestra:
- **Columna Estado**: Badge visual indicando si está Activo (verde) o Inactivo (gris)
- **Columna Productos**: Cantidad de productos asociados a la categoría
- **Botones dinámicos**:
  - Si tiene productos: Botón de activar/desactivar (ojo/ojo tachado)
  - Si NO tiene productos: Botón de eliminar (papelera)

#### Página de Eliminación
- Muestra advertencia clara cuando la categoría tiene productos
- Indica la cantidad de productos asociados
- No permite la eliminación, solo redirige a la lista

## 🔧 Archivos Modificados

### Modelos
- `apl_euphoria/models.py`: Agregado campo `estado` y métodos relacionados

### Vistas
- `apl_euphoria/Views/categoria_producto/views.py`: 
  - Modificada `CategoriaProductoDeleteView`
  - Agregada función `toggle_categoria_estado`

### Formularios
- `apl_euphoria/forms.py`: Actualizado `CategoriaProductoForm` para incluir campo estado

### URLs
- `apl_euphoria/urls.py`: Agregada ruta para toggle_categoria_estado

### Plantillas
- `templates/Categoria_productos/lista_categoria.html`: 
  - Nueva columna Estado
  - Nueva columna Productos
  - Botones dinámicos según tenga o no productos
  - JavaScript para manejar toggle de estado
  
- `templates/Categoria_productos/eliminar.html`:
  - Advertencia visual para categorías con productos
  - Mensaje informativo sobre productos asociados

### Migraciones
- `migrations/0006_categoriaproducto_estado.py`: Migración para agregar campo estado
- `migrations/0007_auto_20260126_2303.py`: Migración vacía generada

## 📝 Uso

### Activar/Desactivar una Categoría

1. Ir a la lista de categorías
2. Identificar la categoría que tiene productos (se muestra cantidad en columna "Productos")
3. Hacer clic en el botón de ojo (activar) o ojo tachado (desactivar)
4. Confirmar la acción en el diálogo de SweetAlert2
5. La categoría cambiará de estado

### Eliminar una Categoría

Solo es posible eliminar categorías que **NO** tienen productos asociados:

1. Ir a la lista de categorías
2. Identificar una categoría sin productos (muestra "Sin productos")
3. Hacer clic en el botón de eliminar (papelera)
4. Confirmar la eliminación

Si se intenta eliminar una categoría con productos:
- Se mostrará una advertencia indicando que no es posible
- Se sugerirá usar activar/desactivar en su lugar

## 🎨 Características de la UI

### Badges de Estado
- **Verde**: Categoría Activa
- **Gris**: Categoría Inactiva

### Badges de Productos
- **Azul info**: Muestra cantidad de productos
- **Gris claro**: Sin productos

### Botones
- **Amarillo** (ojo tachado): Desactivar categoría activa
- **Verde** (ojo): Activar categoría inactiva
- **Rojo** (papelera): Eliminar categoría sin productos

## 🔒 Validaciones

1. **Nivel de Modelo**: Métodos que verifican si tiene productos
2. **Nivel de Vista**: Validación en el método `post()` de DeleteView
3. **Nivel de Plantilla**: Botones dinámicos según el estado
4. **Nivel de UI**: Confirmaciones con SweetAlert2

## 🚀 Beneficios

✅ **Integridad de Datos**: No se pueden crear productos huérfanos
✅ **Flexibilidad**: Las categorías se pueden reactivar cuando sea necesario
✅ **Auditoría**: Se mantiene el historial de categorías
✅ **Usabilidad**: Interfaz intuitiva con indicadores visuales claros
✅ **Seguridad**: Múltiples capas de validación

## 📌 Notas Importantes

- Las categorías inactivas permanecen en la base de datos
- Los productos asociados a categorías inactivas mantienen su relación
- Se puede filtrar las categorías por estado si es necesario en el futuro
- El estado predeterminado de nuevas categorías es 'Activo'

## 🔄 Migraciones Aplicadas

```bash
python manage.py makemigrations apl_euphoria
python manage.py migrate
```

Las migraciones se han aplicado correctamente y el campo `estado` está disponible en todas las categorías existentes con el valor predeterminado 'A' (Activo).

---

**Fecha de Implementación**: 26 de Enero de 2026
**Versión**: 1.0
**Estado**: ✅ Completado y Funcional
