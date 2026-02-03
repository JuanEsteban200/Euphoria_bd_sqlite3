# 🔧 Guía de Prueba - Backups Funcionando

## ✅ Problema SOLUCIONADO

Los botones de **Eliminar** y **Restaurar** ahora funcionan correctamente.

## 🧪 Pasos para Probar

### 1. Probar Eliminar Backup

1. Inicia el servidor si no está corriendo:
   ```bash
   cd app_euphoria
   python manage.py runserver
   ```

2. Abre tu navegador y ve a: `http://127.0.0.1:8000/backups/`

3. Busca cualquier backup en la lista

4. Presiona el botón **rojo con icono de basura** (Eliminar)

5. **Resultado esperado**:
   - ✅ Debe aparecer un mensaje de confirmación de SweetAlert
   - ✅ Al confirmar, debe mostrar "¡Eliminado!"
   - ✅ La página se recarga y el backup desaparece de la lista
   - ❌ Ya NO debe mostrar "Error al eliminar"

### 2. Probar Restaurar Backup

1. En la lista de backups, busca uno con estado **"Completado"** (badge verde)

2. Presiona el botón **verde con icono de deshacer** (Restaurar)

3. **Resultado esperado**:
   - ✅ Debe aparecer advertencia con mensaje en rojo
   - ✅ Al confirmar, debe mostrar "Restaurando..." con spinner
   - ✅ Después debe mostrar "¡Restaurado!" si todo va bien
   - ✅ La base de datos se restaura con los datos del backup
   - ❌ Ya NO debe mostrar "Error al restaurar"

### 3. Probar Cambiar Estado (Backups Pendientes)

1. Si tienes un backup con estado **"Pendiente"** (badge amarillo)

2. Presiona el botón **amarillo con check** (Marcar como completado)

3. **Resultado esperado**:
   - ✅ Debe aparecer confirmación
   - ✅ Al confirmar, el estado cambia a "Completado"
   - ✅ La página se recarga mostrando el nuevo estado

## 🔍 Verificar Consola del Navegador

### Antes (Error):
```
GET http://127.0.0.1:8000/backups/123/eliminar/ 404 (Not Found)
```

### Después (Correcto):
```
POST http://127.0.0.1:8000/backups/123/eliminar/ 200 (OK)
```

Para ver la consola:
1. Presiona **F12** en tu navegador
2. Ve a la pestaña **"Console"** o **"Network"**
3. Realiza una acción (eliminar/restaurar)
4. Verifica que NO aparezcan errores 404

## 🎯 ¿Qué se Corrigió?

Las URLs en JavaScript ahora usan los template tags de Django:

```javascript
// Antes (❌ Error)
url: '/backups/${backupId}/eliminar/'

// Ahora (✅ Correcto)
url: '{% url "apl_euphoria:backup_eliminar" 0 %}'.replace('0', backupId)
```

## 📝 Notas

- ⚠️ **IMPORTANTE**: Al restaurar un backup, se sobrescribirán TODOS los datos actuales
- 💡 **Recomendación**: Crea un backup nuevo antes de restaurar uno antiguo
- 🔒 Solo los administradores pueden eliminar y restaurar backups
- 🔄 No es necesario reiniciar el servidor

## 🐛 Si Aún Hay Problemas

1. **Limpiar caché del navegador**:
   - Chrome: Ctrl + Shift + Delete
   - Selecciona "Archivos e imágenes en caché"
   - Presiona "Borrar datos"

2. **Recargar página sin caché**:
   - Windows: Ctrl + F5
   - Mac: Cmd + Shift + R

3. **Verificar consola del navegador** (F12):
   - ¿Hay errores 404?
   - ¿Hay errores de CSRF token?
   - ¿Hay errores de permisos?

4. **Verificar que eres administrador**:
   - Tu usuario debe ser superusuario o tener rol de administrador

## ✅ Checklist de Verificación

- [ ] Puedo ver la lista de backups
- [ ] El botón de eliminar muestra confirmación
- [ ] Al confirmar, el backup se elimina correctamente
- [ ] El botón de restaurar muestra advertencia
- [ ] Al confirmar, el backup se restaura correctamente
- [ ] No aparecen errores 404 en la consola
- [ ] Los mensajes de éxito se muestran correctamente

---

**Estado**: ✅ FUNCIONANDO
**Fecha**: 2 de febrero de 2026
