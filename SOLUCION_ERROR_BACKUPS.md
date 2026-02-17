# Solución Error Eliminar y Restaurar Backups

## Problema Identificado

Las funciones de **Eliminar** y **Restaurar** copias de seguridad no funcionaban correctamente. Al presionar los botones, se mostraba el error "Error al eliminar" o "Error al restaurar".

## Causa del Problema

El problema estaba en el archivo de plantilla `Listar.html`. Las URLs de JavaScript estaban hardcodeadas (escritas directamente) en lugar de usar los template tags de Django:

```javascript
// ❌ INCORRECTO - URLs hardcodeadas
url: `/backups/${backupId}/eliminar/`,
url: `/backups/${backupId}/restaurar/`,
url: `/backups/${backupId}/cambiar-estado/`,
```

Esto causaba que las URLs no se resolvieran correctamente porque Django necesita generar las URLs usando sus template tags.

## Solución Implementada

Se corrigieron las URLs en el archivo JavaScript para usar los template tags de Django:

```javascript
// ✅ CORRECTO - URLs con template tags
url: '{% url "apl_euphoria:backup_eliminar" 0 %}'.replace('0', backupId),
url: '{% url "apl_euphoria:backup_restaurar" 0 %}'.replace('0', backupId),
url: '{% url "apl_euphoria:backup_cambiar_estado" 0 %}'.replace('0', backupId),
```

### Cambios Realizados

1. **Función Eliminar Backup**: Línea ~637
   - Antes: `url: '/backups/${backupId}/eliminar/'`
   - Después: `url: '{% url "apl_euphoria:backup_eliminar" 0 %}'.replace('0', backupId)`

2. **Función Restaurar Backup**: Línea ~683
   - Antes: `url: '/backups/${backupId}/restaurar/'`
   - Después: `url: '{% url "apl_euphoria:backup_restaurar" 0 %}'.replace('0', backupId)`

3. **Función Cambiar Estado Backup**: Línea ~600
   - Antes: `url: '/backups/${backupId}/cambiar-estado/'`
   - Después: `url: '{% url "apl_euphoria:backup_cambiar_estado" 0 %}'.replace('0', backupId)`

## Cómo Funciona la Solución

Django genera la URL correcta en tiempo de renderizado de la plantilla:
1. `{% url "apl_euphoria:backup_eliminar" 0 %}` genera algo como `/backups/0/eliminar/`
2. `.replace('0', backupId)` reemplaza el `0` con el ID real del backup
3. Resultado final: `/backups/123/eliminar/` (donde 123 es el ID real)

## Verificación

Para verificar que todo funciona:

1. **Eliminar Backup**:
   - Ir a la lista de backups
   - Presionar el botón de eliminar (icono de basura) en cualquier backup
   - Debe aparecer una confirmación
   - Al confirmar, el backup se elimina correctamente

2. **Restaurar Backup**:
   - Ir a la lista de backups
   - Presionar el botón de restaurar (icono de deshacer) en un backup completado
   - Debe aparecer una advertencia
   - Al confirmar, el backup se restaura correctamente

3. **Cambiar Estado** (para backups pendientes):
   - Ver un backup con estado "Pendiente"
   - Presionar el botón de marcar como completado
   - El estado debe cambiar correctamente

## Archivos Modificados

- ✅ `app_euphoria/apl_euphoria/templates/Respaldosbk/Listar.html`

## Notas Importantes

- **No es necesario reiniciar el servidor** después de este cambio
- Las vistas en `views.py` ya estaban correctas
- Las URLs en `urls.py` ya estaban correctas
- El problema era solo en el template HTML/JavaScript

## Fecha de Corrección

2 de febrero de 2026

---

**Estado**: ✅ RESUELTO
