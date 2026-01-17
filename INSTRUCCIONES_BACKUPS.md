# 📚 Manual de Uso - Sistema de Copias de Seguridad Euphoria

## 🎯 Descripción General

El sistema de copias de seguridad permite a los administradores crear, subir, restaurar y gestionar backups de la base de datos MySQL de forma segura y eficiente.

---

## 🚀 Funcionalidades Principales

### 1. **Crear Respaldo** 📦

**¿Qué hace?**
- Crea una copia de seguridad completa de la base de datos MySQL
- Incluye estructura, datos, procedimientos almacenados, triggers y eventos

**Cómo usar:**
1. Haz clic en el botón **"Crear Respaldo"**
2. Espera a que se complete el proceso (puede tomar varios minutos)
3. Recibirás una notificación de éxito con el tamaño del archivo
4. El backup aparecerá en la lista con estado **"Completado"** y origen **"Creado"**

**Formato del archivo:**
```
backup_20251208_143052.sql
```

---

### 2. **Subir Respaldo** ⬆️

**¿Qué hace?**
- Permite subir archivos de backup existentes (.sql) al sistema
- Útil para importar backups de otros sistemas o ubicaciones

**Cómo usar:**
1. Haz clic en el botón **"Subir Respaldo"**
2. Selecciona un archivo .sql (máximo 500MB)
3. Opcionalmente, agrega una descripción
4. Haz clic en **"Subir Respaldo"**
5. El archivo aparecerá en la lista con origen **"Subido"**

**Validaciones:**
- ✅ Solo archivos .sql
- ✅ Tamaño máximo: 500MB
- ✅ Nombre automático: `backup_subido_{fecha}_{hora}.sql`

---

### 3. **Restaurar Respaldo** 🔄

**¿Qué hace?**
- Restaura la base de datos a un estado anterior usando un backup

**Cómo usar:**
1. Localiza el backup que deseas restaurar (debe estar en estado **"Completado"**)
2. Haz clic en el botón **🔄 Restaurar** (verde)
3. Lee la **ADVERTENCIA** cuidadosamente
4. Se recomienda **crear un backup actual** antes de restaurar
5. Confirma la acción
6. Espera a que se complete el proceso
7. El sistema actualizará el estado del backup:
   - ✅ **"Completado"** si la restauración fue exitosa
   - ❌ **"Fallido"** si hubo algún error

**⚠️ ADVERTENCIA:**
> La restauración sobrescribirá **TODOS** los datos actuales de la base de datos. Esta acción no se puede deshacer. **Se recomienda crear un backup actual antes de restaurar.**

---

### 4. **Gestionar Estados** 🔧

#### **Para Backups Pendientes (Estado "P")**

Si un backup queda en estado **"Pendiente"**, tienes dos opciones:

**a) Marcar como Completado ✅**
- Usa el botón amarillo **✓**
- Útil si el backup se completó pero el estado no se actualizó

**b) Cancelar Respaldo ❌**
- Usa el botón gris **✗**
- Marca el backup como fallido
- Útil si quieres cancelar un backup que no se completó

**Cómo usar:**
1. Localiza el backup con estado **"Pendiente"**
2. Haz clic en el botón correspondiente:
   - **✓** (amarillo) = Marcar como completado
   - **✗** (gris) = Cancelar/Fallar
3. Confirma la acción

---

### 5. **Descargar Respaldo** ⬇️

**¿Qué hace?**
- Descarga el archivo .sql del backup a tu computadora

**Cómo usar:**
1. Localiza el backup que deseas descargar (debe estar en estado **"Completado"**)
2. Haz clic en el botón **📥 Descargar** (azul)
3. El archivo se descargará automáticamente

**Usos:**
- Crear copias locales de seguridad
- Transferir backups a otros servidores
- Respaldar en almacenamiento externo

---

### 6. **Eliminar Respaldo** 🗑️

**¿Qué hace?**
- Elimina permanentemente el backup del sistema
- Borra tanto el archivo físico como el registro de la base de datos

**Cómo usar:**
1. Localiza el backup que deseas eliminar
2. Haz clic en el botón **🗑️ Eliminar** (rojo)
3. Confirma la acción
4. El backup será eliminado permanentemente

**⚠️ ADVERTENCIA:**
> Esta acción no se puede deshacer. El archivo será eliminado permanentemente.

---

### 7. **Limpiar Respaldos Antiguos** 🧹

**¿Qué hace?**
- Elimina automáticamente todos los backups con más de 30 días de antigüedad
- Ayuda a liberar espacio en el servidor

**Cómo usar:**
1. Haz clic en el botón **"Limpiar Antiguos"**
2. Confirma la acción
3. El sistema eliminará todos los backups antiguos
4. Recibirás un mensaje indicando cuántos backups fueron eliminados

---

## 🔍 Filtros y Búsqueda

### **Filtrar por Estado**
- **Todos los estados**: Muestra todos los backups
- **Pendiente**: Backups en proceso o sin completar
- **Completado**: Backups exitosos y disponibles
- **Fallido**: Backups que tuvieron errores

### **Filtrar por Tipo**
- **Todos los tipos**: Muestra todos los backups
- **Manual**: Backups creados o subidos manualmente
- **Automático**: Backups creados por tareas programadas

### **Filtrar por Fecha**
- **Desde**: Fecha inicial del rango
- **Hasta**: Fecha final del rango
- Puedes usar ambos o solo uno

### **Búsqueda Rápida**
- Usa el campo "Buscar" para encontrar backups por nombre, descripción, usuario, etc.

### **Limpiar Filtros**
- Haz clic en el botón **"Limpiar"** para quitar todos los filtros aplicados

---

## 📱 Uso en Dispositivos Móviles

### **Vista Responsiva**
En dispositivos móviles o tablets, la tabla se adapta automáticamente:

1. **Columna de Control**: Primera columna con botón **+** verde
2. **Columnas Visibles**: ID, Nombre, Estado, Acciones
3. **Columnas Ocultas**: Fecha, Tamaño, Tipo, Origen, Usuario, Descripción

### **Ver Más Información**
Para ver todas las columnas:
1. Haz clic en el botón **+** verde al inicio de la fila
2. Se expandirá mostrando toda la información
3. El botón se vuelve rojo **-**
4. Haz clic nuevamente para contraer

### **Navegación Táctil**
- Desliza horizontalmente para ver más opciones
- Los botones se adaptan al tamaño de pantalla
- Los diálogos se ajustan al ancho de la pantalla

---

## 📊 Información de Columnas

| Columna | Descripción |
|---------|-------------|
| **ID** | Identificador único del backup |
| **Nombre Archivo** | Nombre del archivo .sql |
| **Fecha Creación** | Fecha y hora cuando se creó/subió |
| **Tamaño (MB)** | Tamaño del archivo en megabytes |
| **Estado** | Pendiente / Completado / Fallido |
| **Tipo** | Manual / Automático |
| **Origen** | Creado / Subido |
| **Usuario** | Administrador que creó/subió el backup |
| **Descripción** | Información adicional del backup |
| **Acciones** | Botones para gestionar el backup |

---

## 🎨 Código de Colores

### **Estados**
- 🟢 **Verde (Completado)**: Backup exitoso y disponible
- 🟡 **Amarillo (Pendiente)**: En proceso o sin completar
- 🔴 **Rojo (Fallido)**: Error durante el proceso

### **Tipos**
- 🔵 **Azul (Manual)**: Creado/subido manualmente
- 🔷 **Celeste (Automático)**: Creado por tarea programada

### **Origen**
- ⚫ **Gris (Creado)**: Generado por el sistema
- 🟢 **Verde (Subido)**: Cargado desde archivo externo

### **Botones de Acción**
- 🔵 **Azul**: Descargar
- 🟢 **Verde**: Restaurar
- 🟡 **Amarillo**: Marcar completado
- ⚫ **Gris**: Cancelar
- 🔴 **Rojo**: Eliminar

---

## ⚠️ Consideraciones Importantes

### **Espacio en Disco**
- Los backups pueden ocupar mucho espacio
- Usa "Limpiar Antiguos" regularmente
- Descarga y almacena backups importantes en otra ubicación

### **Tiempo de Proceso**
- Crear backup: Depende del tamaño de la base de datos (segundos a minutos)
- Subir backup: Depende del tamaño del archivo y velocidad de internet
- Restaurar backup: Puede tomar varios minutos, **NO interrumpas el proceso**

### **Seguridad**
- Solo los **administradores** pueden acceder a esta funcionalidad
- Los archivos se almacenan en el servidor en la carpeta `/backups/`
- Se recomienda cambiar permisos de la carpeta para mayor seguridad

### **Buenas Prácticas**
1. ✅ Crear backups antes de actualizaciones importantes
2. ✅ Mantener al menos 3 backups recientes
3. ✅ Descargar backups críticos a ubicaciones externas
4. ✅ Verificar que los backups se completen correctamente
5. ✅ Probar restauraciones en entorno de desarrollo primero
6. ✅ Limpiar backups antiguos regularmente

---

## 🐛 Solución de Problemas

### **Backup queda en "Pendiente"**
**Causa**: El proceso se interrumpió o hubo un error
**Solución**: 
1. Verifica el archivo en la carpeta `/backups/`
2. Si existe y es válido, márcalo como "Completado"
3. Si no existe o está corrupto, márcalo como "Fallido"

### **Error al crear backup**
**Causa**: Problemas con MySQL o permisos
**Solución**:
1. Verifica que MySQL esté en el PATH del sistema
2. Verifica los permisos de la carpeta `/backups/`
3. Revisa los logs del servidor

### **Error al restaurar**
**Causa**: Archivo corrupto o incompatible
**Solución**:
1. Verifica que el archivo .sql sea válido
2. Prueba con otro backup
3. Si persiste, contacta al administrador del sistema

### **No se pueden subir archivos grandes**
**Causa**: Límite de tamaño en el servidor
**Solución**:
1. Verifica el límite configurado (máx. 500MB)
2. Comprime el backup si es posible
3. Ajusta la configuración del servidor si es necesario

---

## 📞 Soporte

Si tienes problemas o dudas:
1. Revisa este manual primero
2. Verifica los logs del sistema
3. Contacta al administrador del sistema
4. Documenta el error con capturas de pantalla

---

## 🔄 Historial de Cambios

### Versión 2.0 (Diciembre 2025)
- ✅ Sistema de estados automático implementado
- ✅ Interfaz completamente responsiva
- ✅ Mejoras en UX para dispositivos móviles
- ✅ Gestión manual de estados para backups pendientes
- ✅ Validaciones mejoradas
- ✅ Mensajes en español con tildes correctas

---

**© 2025 Euphoria - Sistema de Gestión de Copias de Seguridad**

