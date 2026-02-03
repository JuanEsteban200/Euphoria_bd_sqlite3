# 🎯 GUÍA RÁPIDA: Gestión de Categorías con Sistema de Estado

## 📋 ¿Qué cambió?

Ahora las categorías que tienen productos **NO se pueden eliminar**, solo activar o desactivar. Esto evita que queden productos sin categoría (huérfanos).

---

## 🟢 CATEGORÍAS CON PRODUCTOS

### ¿Qué verás en la lista?

```
┌─────────────────────────────────────────────────────────────┐
│ Nombre         │ Estado   │ Productos      │ Acciones       │
├─────────────────────────────────────────────────────────────┤
│ Cosmética      │ [Activo] │ [6 producto(s)]│ [✏️] [👁️‍🗨️]    │
│ Maquillaje     │ [Activo] │ [7 producto(s)]│ [✏️] [👁️‍🗨️]    │
└─────────────────────────────────────────────────────────────┘
```

### Acciones disponibles:

1. **✏️ Editar**: Modificar nombre y descripción
2. **👁️‍🗨️ Desactivar** (botón amarillo): Ocultar la categoría sin eliminarla

### ¿Cómo desactivar una categoría?

1. Haz clic en el botón amarillo con ícono de ojo tachado
2. Aparecerá un diálogo de confirmación:
   ```
   ⚠️ Desactivar categoría
   ¿Estás seguro de que deseas desactivar la categoría "Cosmética"?
   
   [Sí, desactivar] [Cancelar]
   ```
3. Haz clic en "Sí, desactivar"
4. ✅ Verás el mensaje: "La categoría 'Cosmética' ha sido desactivada"

---

## ⚪ CATEGORÍAS INACTIVAS

### ¿Qué verás en la lista?

```
┌─────────────────────────────────────────────────────────────┐
│ Nombre         │ Estado     │ Productos      │ Acciones     │
├─────────────────────────────────────────────────────────────┤
│ Ofertas        │ [Inactivo] │ [3 producto(s)]│ [✏️] [👁️]    │
└─────────────────────────────────────────────────────────────┘
```

### Acciones disponibles:

1. **✏️ Editar**: Modificar nombre y descripción
2. **👁️ Activar** (botón verde): Volver a activar la categoría

### ¿Cómo activar una categoría?

1. Haz clic en el botón verde con ícono de ojo
2. Aparecerá un diálogo de confirmación:
   ```
   ✅ Activar categoría
   ¿Estás seguro de que deseas activar la categoría "Ofertas"?
   
   [Sí, activar] [Cancelar]
   ```
3. Haz clic en "Sí, activar"
4. ✅ Verás el mensaje: "La categoría 'Ofertas' ha sido activada"

---

## 🔴 CATEGORÍAS SIN PRODUCTOS

### ¿Qué verás en la lista?

```
┌─────────────────────────────────────────────────────────────┐
│ Nombre         │ Estado   │ Productos        │ Acciones     │
├─────────────────────────────────────────────────────────────┤
│ Categoría Vacía│ [Activo] │ [Sin productos] │ [✏️] [🗑️]    │
└─────────────────────────────────────────────────────────────┘
```

### Acciones disponibles:

1. **✏️ Editar**: Modificar nombre y descripción
2. **🗑️ Eliminar** (botón rojo): Borrar definitivamente la categoría

### ¿Cómo eliminar una categoría?

1. Haz clic en el botón rojo con ícono de papelera
2. Serás redirigido a la página de confirmación
3. Verás los detalles de la categoría
4. Haz clic en "Sí, eliminar"
5. Aparecerá otra confirmación:
   ```
   ⚠️ ¿Estás seguro?
   Esta acción no se puede deshacer.
   
   [Sí, eliminar] [Cancelar]
   ```
6. Haz clic en "Sí, eliminar"
7. ✅ Verás el mensaje: "¡Categoría eliminada con éxito!"

---

## ⛔ INTENTAR ELIMINAR CATEGORÍA CON PRODUCTOS

### ¿Qué pasa si intentas eliminar una con productos?

Si haces clic en el botón de eliminar (que solo aparece si NO tiene productos), pero de alguna forma accedes a la URL de eliminación de una categoría con productos, verás:

```
┌──────────────────────────────────────────────────────────┐
│ ⚠️ ¡No se puede eliminar esta categoría!                  │
│                                                           │
│ Esta categoría tiene productos asociados. Para evitar    │
│ productos huérfanos, solo puedes desactivarla, no        │
│ eliminarla.                                               │
│                                                           │
│ ID de la categoría: 1                                     │
│ Nombre de la categoría: Cosmética                         │
│ Descripción: Productos de belleza                         │
│ Productos asociados: 6                                    │
│                                                           │
│              [← Volver a la lista]                        │
└──────────────────────────────────────────────────────────┘
```

---

## 📊 INDICADORES VISUALES

### Estados de las Categorías

- **🟢 Activo**: Badge verde - La categoría está visible y activa
- **⚪ Inactivo**: Badge gris - La categoría está desactivada

### Cantidad de Productos

- **🔵 6 producto(s)**: Badge azul - Tiene productos asociados
- **⚪ Sin productos**: Badge gris claro - No tiene productos

### Botones de Acción

| Botón | Color | Ícono | Acción |
|-------|-------|-------|--------|
| Editar | Azul | ✏️ | Modificar categoría |
| Desactivar | Amarillo | 👁️‍🗨️ | Ocultar categoría |
| Activar | Verde | 👁️ | Mostrar categoría |
| Eliminar | Rojo | 🗑️ | Borrar categoría |

---

## ❓ PREGUNTAS FRECUENTES

### ¿Por qué no puedo eliminar mi categoría?

Si tiene productos asociados, no se puede eliminar para evitar productos huérfanos. Debes primero:
1. Mover los productos a otra categoría, O
2. Eliminar los productos, O
3. Simplemente desactivar la categoría

### ¿Se pierden los productos al desactivar la categoría?

**NO**. Los productos siguen asociados a la categoría. La categoría solo se oculta pero los datos se mantienen.

### ¿Puedo volver a activar una categoría desactivada?

**SÍ**. Puedes activarla en cualquier momento y volverá a estar disponible con todos sus productos.

### ¿Cuándo puedo eliminar definitivamente una categoría?

Solo cuando NO tenga productos asociados. El sistema mostrará el botón de eliminar únicamente en ese caso.

### ¿Se pierden los datos al eliminar una categoría?

**SÍ**. La eliminación es permanente y no se puede deshacer. Por eso el sistema solo permite eliminar categorías sin productos.

---

## 🎯 REGLAS DE ORO

1. ✅ **Categoría con productos** → Solo activar/desactivar
2. ✅ **Categoría sin productos** → Puede eliminarse
3. ✅ **Todas las acciones** → Requieren confirmación
4. ✅ **Estados reversibles** → Activar ↔ Desactivar
5. ⛔ **Eliminación permanente** → Solo sin productos

---

## 💡 TIPS

- Usa **Desactivar** en lugar de eliminar para mantener el historial
- Revisa la columna "Productos" antes de intentar eliminar
- Los badges de color te indican rápidamente el estado
- Todas las acciones tienen doble confirmación para seguridad

---

**¡Listo! Ahora puedes gestionar tus categorías de forma segura sin riesgo de perder productos.** 🎉
