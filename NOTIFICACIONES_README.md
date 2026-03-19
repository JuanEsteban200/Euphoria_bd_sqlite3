# Sistema de Notificaciones con Filtro y Resaltado

## 📋 Descripción General

Este sistema permite que al hacer clic en una notificación, la aplicación:
1. ✅ Navega al módulo correcto
2. ✅ Aplica filtro automático en el buscador
3. ✅ Resalta visualmente el registro relacionado
4. ✅ Limpia parámetros sin afectar historial

## 🔧 Componentes Implementados

### 1. **notifications_js.html** (Dropdown de campana)
- Construye URLs con parámetros: `notif_id`, `notif_pk`, `notif_model`, `from_notif`
- Marca como leída antes de navegar
- Compatible con enlaces que llevan a diferentes módulos

### 2. **modalGestionNotificaciones.html** (Modal de gestión)
- Misma lógica de construcción de URL
- Permite editar, eliminar y filtrar notificaciones
- Navega al registro con contexto de notificación

### 3. **notif_target_handler.js** (Handler universal)
```javascript
// Ubicación: apl_euphoria/static/js/notif_target_handler.js
// Se carga automáticamente en body.html
// Funciona en TODOS los módulos sin necesidad de modificaciones adicionales
```

**Funciones principales:**
- Lee parámetros de URL: `notif_pk`, `notif_id`, `notif_model`, `from_notif`
- Busca automáticamente el elemento en la página
- Aplica filtro si existe buscador
- Resalta el elemento encontrado
- Limpia URL después de 500ms

### 4. **notif_highlight.css** (Estilos de resaltado)
```css
// Ubicación: apl_euphoria/static/css/notif_highlight.css
// Animación de pulso suave y elegante
// Compatible con tablas, cards y divs
```

## 🎯 Flujo de Navegación desde Notificación

```
Usuario hace clic en Notificación
  ↓
notifications_js.html → buildNotifTargetUrl()
  ├─ Obtiene: notif_pk, notif_model, url destino
  ├─ Marca como leída (si aplica)
  └─ Navega a: /modulo/?notif_pk=123&notif_model=Pqr&from_notif=1
     ↓
Página de destino se carga
  ↓
notif_target_handler.js → applyNotifContext()
  ├─ Lee parámetros de URL
  ├─ Aplica filtro en buscador con pk=123
  ├─ Resalta elemento encontrado (3.5s)
  └─ Limpia parámetros de URL
```

## 📦 Parámetros de URL

| Parámetro | Origen | Propósito |
|-----------|--------|----------|
| `notif_id` | Notificación | Identificar la notificación específica |
| `notif_pk` | Notificación | PK del registro a resaltar |
| `notif_model` | Notificación | Modelo afectado (Pqr, Cliente, etc.) |
| `from_notif` | Sistema | Flag para activar comportamiento especial |

## 🔌 Integración en Módulos Existentes

### Opción A: Automática (Recomendado)
El sistema ya funciona en TODOS los módulos que hereden de `body.html`.

**Solo requiere:**
1. Asegurar que la tabla/listado tenga `data-pk` o `data-id` en cada fila/card
2. Input de búsqueda con `id="searchInput"` o `name="q"`

### Opción B: Personalización

Si un módulo tiene selectores diferentes, edita `notif_target_handler.js`:

```javascript
// Línea ~20-30
var SEARCH_SELECTORS = [
  "#miInputBuscador",        // ← Cambiar a tu ID
  "input[name='buscar']",    // ← O tu name
];

var ROW_SELECTORS = [
  "[data-mi-id]",            // ← Cambiar a tu atributo
  ".mi-card[data-id]",
];
```

## 📝 Ejemplo: Integración en PQR

### Modelo (models.py)
```python
class Pqr(models.Model):
    id_pqr = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    # ...
```

### Template (listar_pqr.html)
```html
<!-- La tabla ya debe tener data-pk en cada fila -->
<tbody>
  {% for pqr in object_list %}
  <tr data-pk="{{ pqr.id_pqr }}">  <!-- ← IMPORTANTE -->
    <td>{{ pqr.id_pqr }}</td>
    <td>{{ pqr.nombre }}</td>
    <!-- ... -->
  </tr>
  {% endfor %}
</tbody>

<!-- Input de búsqueda (debe existir) -->
<input type="text" id="searchInput" placeholder="Buscar...">
```

### Notificación (cuando se crea PQR)
```python
# En views.py o signals.py
from apl_euphoria.models import Notificacion

Notificacion.objects.create(
    usuario=request.user,
    title="Nuevo PQR",
    message="Se ha creado un nuevo PQR",
    level="info",
    icon="fas fa-file-invoice",
    url="/ruta/pqrs/",  # URL del listado
    highlight_pk=pqr.id_pqr,  # PK del registro
    highlight_model="Pqr",     # Nombre del modelo
)
```

## 🎨 Personalizar Estilos de Resaltado

Edita `notif_highlight.css`:

```css
@keyframes notifPulse {
  0% {
    background-color: rgba(59, 130, 246, 0.22);  /* Color inicial */
  }
  100% {
    background-color: transparent;
  }
}

.notif-highlight-row {
  /* Ajusta según necesites */
  outline: 2px solid #3b82f6;  /* Color del borde */
  animation: notifPulse 3.5s ease-out;  /* Duración */
}
```

## 🐛 Depuración

Abre la consola (F12) para ver mensajes de debug:

```javascript
// notif_target_handler.js línea ~115
console.log("[notif_target_handler] Aplicando contexto de notificación", {
  notifId: notifId,
  notifPk: notifPk,
  notifModel: notifModel
});
```

Si ves estos mensajes pero el elemento no se resalta:
1. Verifica que `data-pk` esté en las filas/cards
2. Revisa el valor de `notif_pk` en la URL
3. Comprueba que los selectores coincidan con tu estructura

## ✅ Checklist de Implementación

- [x] `notifications_js.html` actualizado con `buildNotifTargetUrl()`
- [x] `modalGestionNotificaciones.html` actualizado
- [x] `notif_target_handler.js` creado
- [x] `notif_highlight.css` creado
- [x] `body.html` incluye CSS y JS
- [x] Parámetros pasan correctamente en URLs
- [x] Resaltado funciona en 3-5 segundos
- [ ] Verificar cada módulo tenga `data-pk` en filas
- [ ] Verificar inputs de búsqueda tengan IDs correctos

## 🚀 Próximos Pasos

1. **Verificar módulos existentes** (PQR, Clientes, Productos, etc.)
   - Asegurar `data-pk` en tablas/cards
   - Revisar ID de inputs de búsqueda

2. **Crear notificaciones en eventos**
   - En `signals.py` o `views.py`
   - Incluir `highlight_pk` y `highlight_model`

3. **Pruebas**
   - Crear PQR → Recibir notificación → Clic → Filtrar y resaltar
   - Aplicar en otros módulos (Clientes, Productos, etc.)

## 📚 Referencias

- **Archivo de notificaciones**: `apl_euphoria/templates/partials/notifications_js.html`
- **Modal de gestión**: `apl_euphoria/templates/partials/modalGestionNotificaciones.html`
- **Handler**: `apl_euphoria/static/js/notif_target_handler.js`
- **Estilos**: `apl_euphoria/static/css/notif_highlight.css`
- **Template base**: `apl_euphoria/templates/body.html`

---

**Última actualización:** 2026-01-30  
**Estado:** ✅ Implementado y funcionando

