# Protección de Productos Relacionados

## 📋 Descripción
Sistema de protección para productos que tienen relaciones con otras tablas del sistema (ventas, pedidos, facturas, compras, promociones).

## 🛡️ Funcionalidades Implementadas

### 1. **Protección a Nivel de Base de Datos**
Se cambió `on_delete=models.CASCADE` a `on_delete=models.PROTECT` en las siguientes relaciones:
- `DetalleVenta.producto`
- `DetallePedido.producto`
- `Factura.producto`
- `Compra.producto`
- `Promocion.producto`

Esto evita la eliminación accidental de productos que están siendo utilizados.

### 2. **Campo de Estado en Producto**
El modelo `Producto` tiene un campo `estado` con opciones:
- **'A'**: Activo
- **'I'**: Inactivo

Cuando un producto no se puede eliminar por tener relaciones, se desactiva automáticamente.

### 3. **Método `tiene_relaciones()`**
El modelo `Producto` incluye el método:
```python
def tiene_relaciones(self):
    """Verifica si el producto tiene relaciones con otras tablas"""
    return (
        self.detalles.exists() or  # DetalleVenta
        self.detalles_pedido.exists() or  # DetallePedido
        self.factura_set.exists() or  # Factura
        self.compra_set.exists() or  # Compra
        self.promocion_set.exists()  # Promocion
    )
```

### 4. **Vista de Lista con Anotaciones**
`ProductoListView` anota cada producto con información sobre sus relaciones:
```python
queryset = self.model.objects.annotate(
    tiene_detalles_venta=Exists(DetalleVenta.objects.filter(producto=OuterRef('pk'))),
    tiene_detalles_pedido=Exists(DetallePedido.objects.filter(producto=OuterRef('pk'))),
    tiene_facturas=Exists(Factura.objects.filter(producto=OuterRef('pk'))),
    tiene_compras=Exists(Compra.objects.filter(producto=OuterRef('pk'))),
    tiene_promociones=Exists(Promocion.objects.filter(producto=OuterRef('pk')))
)
```

### 5. **Botón de Eliminar Deshabilitado**
En la lista de productos, el botón de eliminar se deshabilita automáticamente si el producto tiene relaciones:
```html
{% if producto.tiene_detalles_venta or producto.tiene_detalles_pedido or ... %}
  <button class="btn btn-secondary btn-xs" disabled 
          title="No se puede eliminar: producto con relaciones activas">
    <i class="far fa-trash-alt"></i>
  </button>
{% else %}
  <a href="..." class="btn btn-danger btn-xs btn-eliminar">
    <i class="far fa-trash-alt"></i>
  </a>
{% endif %}
```

### 6. **Vista de Eliminación Mejorada**
`ProductoDeleteView` maneja tres escenarios:

#### Escenario A: Producto con relaciones
- Muestra advertencia con lista de relaciones
- Cambia el botón a "Desactivar producto" (amarillo)
- Al confirmar, desactiva el producto (`estado='I'`)
- Muestra mensaje: "⚠️ No se puede eliminar... El producto ha sido desactivado"

#### Escenario B: Producto sin relaciones
- Muestra confirmación normal
- Elimina el producto permanentemente
- Muestra mensaje: "✓ Producto eliminado correctamente"

#### Escenario C: Error ProtectedError
- Si por alguna razón falla la eliminación (protección de BD)
- Captura la excepción `ProtectedError`
- Desactiva el producto como medida de seguridad
- Muestra mensaje explicativo

### 7. **Mensajes con SweetAlert2**
Todos los mensajes se muestran con SweetAlert2 con iconos apropiados:
- ✓ Éxito: icono verde
- ⚠️ Error/Advertencia: icono rojo

## 🎯 Flujo de Uso

### Para el Usuario:
1. En la lista de productos, si un producto tiene relaciones:
   - El botón de eliminar aparece **gris y deshabilitado**
   - Al pasar el cursor muestra tooltip: "No se puede eliminar: producto con relaciones activas"

2. Si intenta eliminar un producto con relaciones:
   - Ve una advertencia clara con lista de relaciones
   - El botón dice "Desactivar producto" (amarillo)
   - Al confirmar, el producto se desactiva pero no se borra
   - Aparece alerta de SweetAlert explicando la situación

3. Si elimina un producto sin relaciones:
   - Ve confirmación normal
   - El producto se elimina permanentemente
   - Aparece alerta de éxito

## 📊 Ventajas del Sistema

1. **Integridad de Datos**: No se pierden referencias de ventas, pedidos o facturas
2. **Auditoría**: Los productos desactivados permanecen en el sistema para reportes históricos
3. **UX Mejorada**: El usuario sabe de antemano qué productos no puede eliminar
4. **Seguridad Multi-nivel**: Protección en BD, vista y UI
5. **Feedback claro**: Mensajes descriptivos con SweetAlert2

## 🔧 Mantenimiento

### Para reactivar un producto:
Desde el admin de Django o mediante una vista personalizada, cambiar `estado` de 'I' a 'A'.

### Para agregar nuevas relaciones:
1. Agregar `on_delete=models.PROTECT` en el ForeignKey
2. Actualizar el método `tiene_relaciones()` en el modelo
3. Agregar la anotación en `ProductoListView.get_queryset()`
4. Actualizar la condición en la plantilla

## ⚠️ Notas Importantes

- Los productos desactivados NO se eliminan de la base de datos
- El sistema mantiene todo el historial de transacciones
- Es posible filtrar productos por estado en futuras vistas
- Se recomienda crear una vista de "Productos Inactivos" para gestión

