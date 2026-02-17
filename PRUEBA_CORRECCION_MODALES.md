# 🧪 GUÍA DE PRUEBAS - Corrección de Modales de Productos

## ✅ RESUMEN DE CORRECCIONES APLICADAS

Todos los problemas han sido **RESUELTOS**:

1. ✅ **Modal de productos relacionados** - `detalle_producto.html`
2. ✅ **Modal en productos destacados** - `prodestacados.html`
3. ✅ **Modal en página de productos** - `productos.html`
4. ✅ **Carga de imágenes** - Sistema seguro con fallback
5. ✅ **API Backend mejorada** - `Views/productos/views.py`

---

## 🚀 CÓMO PROBAR LAS CORRECCIONES

### Paso 1: Iniciar el Servidor

```powershell
cd "C:\Users\Juan Carlos 12082006\Downloads\Euphoria_bd_sqlite3\app_euphoria"
python manage.py runserver
```

El servidor debería iniciar en: **http://localhost:8000**

---

### Paso 2: Pruebas por Tipo de Usuario

#### 🔓 PRUEBA 1: Sin Iniciar Sesión

1. **Ir a la página principal:**
   ```
   http://localhost:8000/
   ```

2. **Probar Productos Destacados:**
   - Hacer scroll hacia abajo hasta "Productos Destacados"
   - Hacer clic en el botón **"Ver"** de cualquier producto
   - ✅ **Debe abrir el modal con:**
     - Imagen del producto (o imagen por defecto si no hay)
     - Nombre, precio, marca, categoría
     - Stock disponible
     - Botón "Agregar al Carrito"

3. **Probar Productos Más Vendidos:**
   - Cambiar a la pestaña "Más Vendidos"
   - Hacer clic en **"Ver"** en cualquier producto
   - ✅ **Debe funcionar igual que los destacados**

---

#### 👤 PRUEBA 2: Como Cliente

1. **Iniciar sesión como cliente:**
   - Ir a: `http://localhost:8000/accounts/login/`
   - Usar credenciales de un cliente existente

2. **Probar en Página Principal:**
   ```
   http://localhost:8000/
   ```
   - Hacer clic en "Ver" en productos destacados
   - ✅ **Modal debe mostrar:**
     - Imágenes cargadas correctamente
     - Información completa del producto
     - Botón "Agregar al Carrito" funcional

3. **Probar en Página de Productos:**
   ```
   http://localhost:8000/gestion/productos/ventas/
   ```
   - Buscar productos con filtros
   - Hacer clic en "Ver" en cualquier producto
   - ✅ **Modal debe funcionar correctamente**

4. **Probar en Detalle de Producto:**
   ```
   http://localhost:8000/productos/ver/1/
   ```
   - Scroll hacia abajo hasta "Productos Relacionados"
   - Hacer clic en "Ver" en un producto relacionado
   - ✅ **Modal debe mostrar:**
     - Imagen con sistema de tokens seguros
     - Stock visual con colores (verde/amarillo/rojo)
     - Botones habilitados/deshabilitados según stock

---

#### 👔 PRUEBA 3: Como Administrador o Vendedor

1. **Iniciar sesión como admin/vendedor:**
   - Ir a: `http://localhost:8000/accounts/login/`
   - Usar credenciales de administrador

2. **Probar Página Principal:**
   ```
   http://localhost:8000/
   ```
   - ✅ **Debe ver productos destacados y más vendidos**
   - ✅ **Modal debe funcionar al hacer clic en "Ver"**

3. **Probar Página de Gestión:**
   ```
   http://localhost:8000/gestion/productos/ventas/
   ```
   - Ver catálogo completo
   - Hacer clic en "Ver" en cualquier producto
   - ✅ **Modal debe funcionar correctamente**

---

### Paso 3: Pruebas Específicas de Imágenes

#### 🖼️ PRUEBA 4: Carga de Imágenes

1. **Producto CON imagen:**
   - Abrir modal de un producto que tiene imagen
   - ✅ **La imagen debe cargar usando URL segura con token**
   - Verificar en DevTools (F12) > Network:
     - Debe haber una petición a: `/imagen-segura/<token>/`

2. **Producto SIN imagen:**
   - Abrir modal de un producto sin imagen
   - ✅ **Debe mostrar imagen por defecto:**
     - `/static/img-pagina/default-product.png`

3. **Error de Carga:**
   - Si una imagen falla al cargar
   - ✅ **Debe hacer fallback automático a imagen por defecto**

---

### Paso 4: Pruebas de Stock y Botones

#### 📦 PRUEBA 5: Productos con Stock

1. **Producto con stock > 5:**
   - Abrir modal
   - ✅ **Indicador verde:** "✓ Disponible (X unidades)"
   - ✅ **Botones habilitados:** +, -, Agregar al Carrito

2. **Producto con stock 1-5:**
   - Abrir modal
   - ✅ **Indicador amarillo:** "⚠ Pocas unidades (X disponibles)"
   - ✅ **Botones habilitados**

3. **Producto sin stock:**
   - Abrir modal
   - ✅ **Indicador rojo:** "✕ Sin stock"
   - ✅ **Botones deshabilitados**
   - ✅ **Botón muestra:** "✗ Sin Stock"

---

### Paso 5: Verificación de Consola del Navegador

#### 🔍 PRUEBA 6: Consola JavaScript (F12)

1. **Abrir DevTools (F12) > Console**

2. **Al abrir un modal, debe aparecer:**
   ```
   Datos del producto: {nombre: "...", precio: ..., ...}
   ```

3. **NO debe haber errores como:**
   - ❌ "Error al cargar producto"
   - ❌ "Failed to fetch"
   - ❌ "404 Not Found"

4. **En la pestaña Network:**
   - ✅ Petición a `/productos/detalle/<id>/` → **200 OK**
   - ✅ Petición a `/imagen-segura/<token>/` → **200 OK**

---

## 🔍 VERIFICACIÓN DE CORRECCIONES ESPECÍFICAS

### ✅ Verificación 1: URLs Corregidas

**Antes (INCORRECTO):**
```javascript
fetch(`/gestion/productos/detalle/${productoId}/`)
```

**Después (CORRECTO):**
```javascript
fetch(`/productos/detalle/${productoId}/`)
```

**Cómo verificar:**
- Abrir DevTools > Network
- Hacer clic en "Ver" en un producto
- La URL debe ser: `/productos/detalle/1/` (sin `/gestion/`)

---

### ✅ Verificación 2: Manejo de Imágenes

**Código implementado:**
```javascript
const imgElement = document.getElementById('modalImagen');
imgElement.src = data.imagen_url || '/static/img-pagina/default-product.png';
imgElement.onerror = function() {
    this.src = '/static/img-pagina/default-product.png';
};
```

**Cómo verificar:**
- Las imágenes SIEMPRE deben mostrarse
- Si falla la carga, debe aparecer imagen por defecto
- No debe haber imágenes rotas (icono de imagen rota)

---

### ✅ Verificación 3: API Backend

**Endpoint:**
```
GET /productos/detalle/<id_producto>/
```

**Respuesta esperada:**
```json
{
    "success": true,
    "nombre": "Nombre del Producto",
    "precio": 50000.0,
    "descripcion": "Descripción del producto",
    "imagen_url": "http://localhost:8000/imagen-segura/token123/",
    "cantidades": 10,
    "categoria": "Categoría",
    "marca": "Marca",
    "beneficios": [...]
}
```

**Cómo verificar:**
- Abrir: `http://localhost:8000/productos/detalle/1/`
- Debe mostrar JSON con la estructura anterior
- El campo `success` debe ser `true`

---

## 🐛 SOLUCIÓN DE PROBLEMAS

### Problema: Modal no se abre

**Solución:**
1. Verificar que el servidor esté corriendo
2. Abrir consola del navegador (F12)
3. Buscar errores en la consola
4. Verificar que la URL de la API sea correcta

---

### Problema: Imagen no se carga

**Solución:**
1. Verificar que el producto tenga imagen asignada
2. Si no tiene, debe mostrar imagen por defecto
3. Verificar en DevTools > Network si la petición de imagen retorna 200 OK
4. Si falla, el fallback debe activarse automáticamente

---

### Problema: Error 404 en API

**Solución:**
1. Verificar que el producto existe (ID válido)
2. Verificar que la URL sea `/productos/detalle/<id>/` (sin `/gestion/`)
3. Reiniciar el servidor Django

---

### Problema: Botones no funcionan

**Solución:**
1. Verificar el stock del producto
2. Si stock = 0, los botones DEBEN estar deshabilitados (comportamiento correcto)
3. Si stock > 0, verificar consola para errores JavaScript

---

## 📋 CHECKLIST FINAL DE VERIFICACIÓN

Marcar cada ítem después de probarlo:

### Funcionalidad General
- [ ] Modal se abre en página principal (sin sesión)
- [ ] Modal se abre con sesión de cliente
- [ ] Modal se abre con sesión de administrador/vendedor
- [ ] Modal de productos relacionados funciona en detalle_producto.html

### Imágenes
- [ ] Imágenes se cargan con sistema seguro (tokens)
- [ ] Imagen por defecto aparece cuando no hay imagen
- [ ] Fallback funciona cuando falla la carga

### Stock y Botones
- [ ] Indicador de stock muestra colores correctos (verde/amarillo/rojo)
- [ ] Botones se habilitan/deshabilitan según stock
- [ ] Cantidad no puede exceder el stock disponible

### API y Red
- [ ] URL de API es `/productos/detalle/<id>/`
- [ ] Respuesta JSON es correcta
- [ ] No hay errores 404 o 500

### Navegación
- [ ] Botón "Ver Detalle Completo" redirige correctamente
- [ ] Modal se cierra correctamente
- [ ] Agregar al carrito funciona (si hay sesión y stock)

---

## 🎉 RESULTADO ESPERADO

Si todas las pruebas pasan:

✅ **SISTEMA COMPLETAMENTE FUNCIONAL**

- Los modales funcionan en todas las páginas
- Las imágenes se cargan correctamente para todos los usuarios
- El sistema es robusto ante errores
- La experiencia de usuario es fluida y consistente

---

## 📞 SOPORTE

Si encuentras algún problema:

1. Revisar la consola del navegador (F12)
2. Verificar los logs del servidor Django
3. Consultar el archivo: `CORRECCION_MODAL_PRODUCTOS_COMPLETA.md`
4. Verificar que todas las correcciones se aplicaron correctamente

---

**Fecha de Creación:** 02 de febrero de 2026  
**Estado:** ✅ TODAS LAS CORRECCIONES APLICADAS Y DOCUMENTADAS
