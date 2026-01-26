# 🧪 Guía de Pruebas: Nuevas Visualizaciones de Productos

## 📋 Escenarios de Prueba

---

## Prueba 1: Productos Destacados (Clientes)

### Objetivo:
Verificar que el botón "Ver" redirige a la página completa con carrusel

### Pasos:
1. Ir a la página principal (home)
2. Buscar la sección "Productos Destacados"
3. Hacer clic en el botón "Ver" de cualquier producto

### Resultado Esperado:
- ✅ Se abre una nueva página (no modal)
- ✅ URL: `/productos/ver/<id_producto>/`
- ✅ Se muestra un carrusel con las imágenes del producto
- ✅ El carrusel cambia automáticamente cada 3 segundos
- ✅ Se puede navegar con flechas ← →
- ✅ Los indicadores (●○○) funcionan al hacer clic
- ✅ Se muestra toda la información del producto:
  - Nombre
  - Marca y Categoría
  - Precio
  - Stock disponible
  - Descripción
  - Estado
- ✅ Hay un botón "Volver" que regresa a la página anterior

---

## Prueba 2: Productos Más Vendidos (Clientes)

### Objetivo:
Verificar que el botón "Ver" en la pestaña "Más Vendidos" funciona igual

### Pasos:
1. Ir a la página principal
2. Hacer clic en el botón "Más Vendidos" en Productos Destacados
3. Hacer clic en el botón "Ver" de cualquier producto

### Resultado Esperado:
- ✅ Mismo comportamiento que Prueba 1
- ✅ Se abre página completa con carrusel
- ✅ URL correcta
- ✅ Información completa del producto

---

## Prueba 3: Página de Productos/Ventas (Clientes)

### Objetivo:
Verificar que el botón "Ver" en la página de productos funciona igual

### Pasos:
1. Ir a la página de productos (menú → Productos)
2. Buscar cualquier producto en la lista
3. Hacer clic en el botón "Ver"

### Resultado Esperado:
- ✅ Se abre página completa con carrusel
- ✅ Comportamiento igual a Pruebas 1 y 2
- ✅ Experiencia unificada

---

## Prueba 4: Lista de Productos Admin - 1 Imagen

### Objetivo:
Verificar que el modal muestra correctamente productos con 1 sola imagen

### Pasos:
1. Iniciar sesión como administrador
2. Ir a Productos → Lista de Productos
3. Buscar un producto que tenga solo 1 imagen
4. Hacer clic en el botón "Ver" (ícono ojo 👁️)

### Resultado Esperado:
- ✅ Se abre un modal centrado
- ✅ Título: "Imágenes de: [Nombre del Producto]"
- ✅ Se muestra la única imagen
- ✅ NO aparecen controles (flechas ni indicadores)
- ✅ Imagen centrada y bien ajustada
- ✅ Fondo negro para resaltar la imagen
- ✅ Botón [X] para cerrar funciona

---

## Prueba 5: Lista de Productos Admin - 2 Imágenes

### Objetivo:
Verificar el carrusel con 2 imágenes

### Pasos:
1. Como administrador, ir a Lista de Productos
2. Buscar un producto con 2 imágenes
3. Hacer clic en "Ver"

### Resultado Esperado:
- ✅ Se abre modal con carrusel
- ✅ Aparecen controles (flechas + indicadores)
- ✅ 2 indicadores: ● ○
- ✅ Carrusel cambia automáticamente cada 3 segundos
- ✅ Flecha izquierda ← funciona
- ✅ Flecha derecha → funciona
- ✅ Indicadores funcionan al hacer clic
- ✅ La rotación se reinicia después de navegar manualmente

---

## Prueba 6: Lista de Productos Admin - 3 Imágenes

### Objetivo:
Verificar el carrusel completo con 3 imágenes

### Pasos:
1. Crear un producto con 3 imágenes (si no existe)
2. Ir a Lista de Productos
3. Hacer clic en "Ver" del producto con 3 imágenes

### Resultado Esperado:
- ✅ Modal muestra carrusel con las 3 imágenes
- ✅ 3 indicadores: ● ○ ○
- ✅ Rotación automática completa: 1 → 2 → 3 → 1
- ✅ Todos los controles funcionan
- ✅ Se puede navegar a cualquier imagen con los indicadores
- ✅ Las flechas navegan en orden

---

## Prueba 7: Pausa del Carrusel (Admin)

### Objetivo:
Verificar que el carrusel se pausa al pasar el mouse

### Pasos:
1. Abrir modal con carrusel (producto con 2+ imágenes)
2. Esperar a que empiece la rotación automática
3. Pasar el mouse sobre el modal
4. Observar durante 10 segundos
5. Quitar el mouse del modal

### Resultado Esperado:
- ✅ Al pasar el mouse, el carrusel SE DETIENE
- ✅ No cambia de imagen mientras el mouse está sobre el modal
- ✅ Al quitar el mouse, la rotación SE REANUDA
- ✅ Continúa desde donde se quedó

---

## Prueba 8: Producto sin Imágenes (Admin)

### Objetivo:
Verificar el manejo de productos sin imágenes

### Pasos:
1. Ir a Lista de Productos
2. Buscar un producto sin imágenes (o crear uno)
3. Hacer clic en "Ver"

### Resultado Esperado:
- ✅ Aparece una alerta: "Este producto no tiene imágenes disponibles"
- ✅ NO se abre el modal
- ✅ El usuario permanece en la lista de productos

---

## Prueba 9: Cerrar Modal (Admin)

### Objetivo:
Verificar que el modal se cierra correctamente

### Pasos:
1. Abrir modal con carrusel
2. Método 1: Hacer clic en el botón [X]
3. Reabrir modal
4. Método 2: Hacer clic fuera del modal
5. Reabrir modal
6. Método 3: Presionar tecla ESC

### Resultado Esperado:
- ✅ El modal se cierra con cualquiera de los 3 métodos
- ✅ La rotación automática se detiene al cerrar
- ✅ Al reabrir, el carrusel empieza desde la primera imagen
- ✅ La rotación se reinicia correctamente

---

## Prueba 10: Navegación Manual vs Automática (Admin)

### Objetivo:
Verificar la interacción entre navegación manual y automática

### Pasos:
1. Abrir modal con carrusel de 3 imágenes
2. Esperar a que muestre la imagen 2 automáticamente
3. Hacer clic en el indicador de la imagen 1
4. Esperar 3 segundos
5. Observar qué imagen muestra

### Resultado Esperado:
- ✅ Al hacer clic manual, va a la imagen 1
- ✅ La rotación automática se reinicia
- ✅ Después de 3 segundos, pasa automáticamente a la imagen 2
- ✅ La rotación continúa normalmente: 2 → 3 → 1

---

## Prueba 11: Responsive - Modal (Admin)

### Objetivo:
Verificar que el modal se adapta a diferentes tamaños de pantalla

### Pasos:
1. Abrir modal en pantalla completa (escritorio)
2. Reducir el ancho del navegador
3. Probar en tablet (768px)
4. Probar en móvil (480px)

### Resultado Esperado:
- ✅ Escritorio: Modal de 800px, imágenes grandes
- ✅ Tablet: Modal se ajusta al ancho disponible
- ✅ Móvil: Modal ocupa casi toda la pantalla
- ✅ Imágenes siempre visibles y bien proporcionadas
- ✅ Controles accesibles en todos los tamaños

---

## Prueba 12: Responsive - Página de Detalle (Clientes)

### Objetivo:
Verificar la página de detalle en diferentes dispositivos

### Pasos:
1. Abrir página de detalle en escritorio
2. Reducir ventana a tablet
3. Reducir a móvil

### Resultado Esperado:
- ✅ Escritorio: Layout de 2 columnas (carrusel | info)
- ✅ Tablet: Empieza a adaptarse
- ✅ Móvil: Layout de 1 columna (carrusel arriba, info abajo)
- ✅ Carrusel funciona en todos los tamaños
- ✅ Todo el contenido es legible

---

## Prueba 13: Múltiples Productos en Secuencia (Admin)

### Objetivo:
Verificar que el modal funciona correctamente al ver varios productos seguidos

### Pasos:
1. Abrir modal del Producto A (3 imágenes)
2. Cerrar modal
3. Abrir modal del Producto B (1 imagen)
4. Cerrar modal
5. Abrir modal del Producto C (2 imágenes)

### Resultado Esperado:
- ✅ Cada modal muestra las imágenes correctas
- ✅ El título se actualiza con el nombre correcto
- ✅ Los controles aparecen/desaparecen según el número de imágenes
- ✅ No hay imágenes residuales de productos anteriores
- ✅ La rotación funciona correctamente en cada uno

---

## Prueba 14: Velocidad de Carga (Performance)

### Objetivo:
Verificar que las imágenes cargan rápidamente

### Pasos:
1. Limpiar caché del navegador
2. Abrir página de productos destacados
3. Hacer clic en "Ver"
4. Medir tiempo de carga

### Resultado Esperado:
- ✅ La página de detalle carga en < 2 segundos
- ✅ El carrusel aparece inmediatamente
- ✅ Las imágenes se muestran sin demora
- ✅ No hay parpadeos o saltos visuales

---

## Prueba 15: Edición de Producto (Admin)

### Objetivo:
Verificar que se pueden editar productos y ver los cambios reflejados

### Pasos:
1. Editar un producto y agregar/cambiar imagen_2
2. Guardar cambios
3. Ir a Lista de Productos
4. Hacer clic en "Ver" del producto editado

### Resultado Esperado:
- ✅ El modal muestra la nueva imagen_2
- ✅ El carrusel funciona con las imágenes actualizadas
- ✅ Los indicadores reflejan el número correcto de imágenes

---

## 📊 Checklist de Pruebas

| # | Prueba | Estado |
|---|--------|--------|
| 1 | Productos Destacados (Clientes) | ⬜ |
| 2 | Productos Más Vendidos (Clientes) | ⬜ |
| 3 | Página de Productos (Clientes) | ⬜ |
| 4 | Modal Admin - 1 Imagen | ⬜ |
| 5 | Modal Admin - 2 Imágenes | ⬜ |
| 6 | Modal Admin - 3 Imágenes | ⬜ |
| 7 | Pausa del Carrusel | ⬜ |
| 8 | Producto sin Imágenes | ⬜ |
| 9 | Cerrar Modal | ⬜ |
| 10 | Navegación Manual vs Automática | ⬜ |
| 11 | Responsive - Modal | ⬜ |
| 12 | Responsive - Página Detalle | ⬜ |
| 13 | Múltiples Productos | ⬜ |
| 14 | Velocidad de Carga | ⬜ |
| 15 | Edición de Producto | ⬜ |

---

## 🐛 Reporte de Problemas

Si encuentras algún problema, anota:

1. **Prueba #**: 
2. **Qué esperabas**: 
3. **Qué sucedió**: 
4. **Pasos para reproducir**: 
5. **Navegador**: 
6. **Captura de pantalla** (si es posible)

---

## ✅ Criterios de Aceptación

Para que la implementación sea considerada exitosa:

- ✅ Todos los botones "Ver" funcionan correctamente
- ✅ Clientes ven página completa con carrusel
- ✅ Administradores ven modal compacto con carrusel
- ✅ Rotación automática funciona (3 segundos)
- ✅ Pausa al hover funciona
- ✅ Controles manuales funcionan
- ✅ Productos sin imágenes se manejan correctamente
- ✅ El modal se cierra correctamente
- ✅ Responsive en móviles, tablets y escritorio
- ✅ Performance aceptable (< 2 seg carga)

---

## 🎉 ¡Listo para Probar!

Usa esta guía para verificar que todo funciona correctamente. Marca cada prueba completada en el checklist.

**¡Buena suerte con las pruebas!** 🚀

