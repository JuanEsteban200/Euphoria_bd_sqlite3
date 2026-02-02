# ✅ CHECKLIST DE PRUEBAS - Corrección de Modales

## 🎯 OBJETIVO
Verificar que todas las correcciones aplicadas funcionen correctamente

---

## 📋 CHECKLIST DE PRUEBAS

### 🔧 1. PREPARACIÓN
- [ ] Servidor Django iniciado en http://localhost:8000
- [ ] Sin errores en la consola del servidor
- [ ] Navegador web abierto

---

### 🔓 2. PRUEBAS SIN INICIAR SESIÓN

#### Página Principal
- [ ] Navegar a: http://localhost:8000/
- [ ] Ver sección "Productos Destacados"
- [ ] Hacer clic en botón "Ver" de un producto
- [ ] ✅ Modal se abre correctamente
- [ ] ✅ Imagen del producto carga (o imagen por defecto)
- [ ] ✅ Nombre, precio, marca y categoría visibles
- [ ] ✅ Stock se muestra correctamente
- [ ] ✅ Botón "Agregar al Carrito" visible

#### Productos Más Vendidos
- [ ] Cambiar a pestaña "Más Vendidos"
- [ ] Hacer clic en "Ver" en un producto
- [ ] ✅ Modal funciona igual que destacados
- [ ] ✅ Imágenes cargan correctamente

---

### 👤 3. PRUEBAS COMO CLIENTE

#### Login
- [ ] Ir a: http://localhost:8000/accounts/login/
- [ ] Iniciar sesión con credenciales de cliente
- [ ] ✅ Login exitoso

#### Página Principal con Sesión
- [ ] Volver a página principal
- [ ] Abrir modal de producto destacado
- [ ] ✅ Modal funciona correctamente
- [ ] ✅ Imágenes cargan sin problemas
- [ ] ✅ Puede agregar al carrito

#### Página de Productos
- [ ] Ir a: http://localhost:8000/gestion/productos/ventas/
- [ ] Buscar/filtrar productos
- [ ] Hacer clic en "Ver" en varios productos
- [ ] ✅ Modales funcionan para todos los productos
- [ ] ✅ Imágenes se cargan correctamente

#### Detalle de Producto
- [ ] Entrar al detalle de un producto
- [ ] Scroll hasta "Productos Relacionados"
- [ ] Hacer clic en "Ver" en producto relacionado
- [ ] ✅ Modal se abre sin error "Error al conectar con servidor"
- [ ] ✅ Imagen carga con sistema seguro (token)
- [ ] ✅ Stock muestra colores visuales (verde/amarillo/rojo)
- [ ] ✅ Botones se habilitan/deshabilitan según stock

---

### 👔 4. PRUEBAS COMO ADMINISTRADOR/VENDEDOR

#### Login Admin
- [ ] Cerrar sesión anterior
- [ ] Iniciar sesión como administrador o vendedor
- [ ] ✅ Login exitoso

#### Página Principal
- [ ] Navegar a página principal
- [ ] Abrir modal de productos destacados
- [ ] ✅ Modal funciona correctamente
- [ ] ✅ Toda la información visible

#### Gestión de Productos
- [ ] Ir a panel de gestión
- [ ] Probar modales en catálogo
- [ ] ✅ Modales funcionan sin problemas

---

### 🖼️ 5. PRUEBAS ESPECÍFICAS DE IMÁGENES

#### Productos con Imagen
- [ ] Abrir modal de producto con imagen
- [ ] Abrir DevTools (F12) > Network
- [ ] ✅ Petición a `/productos/detalle/<id>/` → 200 OK
- [ ] ✅ Petición a `/imagen-segura/<token>/` → 200 OK
- [ ] ✅ Imagen se muestra correctamente

#### Productos sin Imagen
- [ ] Abrir modal de producto sin imagen
- [ ] ✅ Se muestra imagen por defecto (default-product.png)
- [ ] ✅ No aparece icono de imagen rota

#### Fallback de Imágenes
- [ ] Verificar que si una imagen falla, aparece imagen por defecto
- [ ] ✅ Sistema de fallback funciona automáticamente

---

### 📦 6. PRUEBAS DE STOCK Y BOTONES

#### Producto con Stock Alto (> 5 unidades)
- [ ] Abrir modal
- [ ] ✅ Indicador VERDE: "✓ Disponible (X unidades)"
- [ ] ✅ Botones + y - habilitados
- [ ] ✅ Botón "Agregar al Carrito" habilitado
- [ ] ✅ Puede aumentar/disminuir cantidad

#### Producto con Stock Bajo (1-5 unidades)
- [ ] Abrir modal
- [ ] ✅ Indicador AMARILLO: "⚠ Pocas unidades (X disponibles)"
- [ ] ✅ Botones funcionan correctamente
- [ ] ✅ No permite cantidad mayor al stock

#### Producto Sin Stock (0 unidades)
- [ ] Abrir modal
- [ ] ✅ Indicador ROJO: "✕ Sin stock"
- [ ] ✅ Botones + y - DESHABILITADOS
- [ ] ✅ Botón muestra "✗ Sin Stock" y está deshabilitado
- [ ] ✅ No permite agregar al carrito

---

### 🔍 7. VERIFICACIÓN TÉCNICA (DevTools)

#### Consola JavaScript (F12)
- [ ] Abrir DevTools > Console
- [ ] Abrir varios modales
- [ ] ✅ Aparece: "Datos del producto: {...}"
- [ ] ✅ NO hay errores como:
  - "Error al cargar producto"
  - "Failed to fetch"
  - "404 Not Found"
  - "Error al conectar con servidor"

#### Network Tab
- [ ] Abrir DevTools > Network
- [ ] Abrir modal de producto
- [ ] Verificar peticiones:
  - [ ] ✅ `/productos/detalle/<id>/` → Status 200
  - [ ] ✅ `/imagen-segura/<token>/` → Status 200
  - [ ] ✅ NO aparece `/gestion/productos/detalle/` (URL antigua)

#### Console Tab - Sin Errores
- [ ] ✅ Sin errores de JavaScript
- [ ] ✅ Sin warnings críticos
- [ ] ✅ Logs informativos presentes

---

### 🌐 8. VERIFICACIÓN DE URLs

#### URL de API Correcta
- [ ] Abrir: http://localhost:8000/productos/detalle/1/
- [ ] ✅ Muestra JSON con estructura correcta:
  ```json
  {
    "success": true,
    "nombre": "...",
    "precio": ...,
    "imagen_url": "...",
    "cantidades": ...,
    ...
  }
  ```

#### URL Antigua No Funciona (Esperado)
- [ ] Intentar: http://localhost:8000/gestion/productos/detalle/1/
- [ ] ✅ Debe dar error 404 (esto es correcto, URL antigua)

---

### 🎨 9. PRUEBAS DE UI/UX

#### Experiencia Visual
- [ ] ✅ Modal se abre con animación suave
- [ ] ✅ Información bien organizada y legible
- [ ] ✅ Colores de stock son claros (verde/amarillo/rojo)
- [ ] ✅ Botones tienen feedback visual (hover, disabled)
- [ ] ✅ Imágenes tienen buen aspecto

#### Responsividad
- [ ] ✅ Modal funciona en escritorio
- [ ] ✅ Modal se cierra correctamente
- [ ] ✅ No hay elementos superpuestos

---

### 🧪 10. PRUEBAS DE NAVEGACIÓN

#### Dentro del Modal
- [ ] ✅ Botón "Ver Detalle Completo" redirige correctamente
- [ ] ✅ Botón de cerrar (X) funciona
- [ ] ✅ Click fuera del modal lo cierra (si aplica)

#### Agregar al Carrito
- [ ] Desde modal, agregar producto al carrito
- [ ] ✅ Se agrega correctamente
- [ ] ✅ Contador de carrito se actualiza
- [ ] ✅ Mensaje de confirmación aparece

---

## 📊 RESUMEN FINAL

### Contadores de Pruebas
- **Total de pruebas**: ~70 ítems
- **Completadas**: [ ] / 70
- **Fallidas**: [ ] / 70

### Estado General
- [ ] 🟢 TODAS LAS PRUEBAS PASARON
- [ ] 🟡 ALGUNAS PRUEBAS FALLARON (documentar abajo)
- [ ] 🔴 MUCHAS PRUEBAS FALLARON (revisar implementación)

---

## 🐛 PROBLEMAS ENCONTRADOS

Si encuentras problemas, documéntalos aquí:

### Problema 1:
**Descripción:**
**Ubicación:**
**Error:**
**Solución:**

### Problema 2:
**Descripción:**
**Ubicación:**
**Error:**
**Solución:**

---

## ✅ CONCLUSIÓN

Después de completar todas las pruebas:

**Estado Final:** ___________________________

**Fecha de Prueba:** ___________________________

**Probado por:** ___________________________

**Comentarios adicionales:**
_______________________________________________
_______________________________________________
_______________________________________________

---

## 📚 DOCUMENTACIÓN DE REFERENCIA

Si necesitas más información, consulta:
- `CORRECCION_MODAL_PRODUCTOS_COMPLETA.md` - Documentación técnica
- `PRUEBA_CORRECCION_MODALES.md` - Guía detallada de pruebas
- `RESUMEN_EJECUTIVO_CORRECCIONES.txt` - Resumen ejecutivo

---

**Fecha de creación:** 02 de febrero de 2026  
**Versión:** 1.0  
**Estado:** ✅ Listo para usar
