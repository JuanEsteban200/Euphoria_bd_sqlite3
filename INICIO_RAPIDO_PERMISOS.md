# ⚡ Inicio Rápido - Sistema de Permisos Automáticos

## 🎯 ¿Qué hace este sistema?

Asigna **automáticamente** grupos de permisos a los usuarios según su rol (ADMIN, VENDEDOR, CLIENTE, PROVEEDOR).

## 🚀 Instalación en 3 Pasos

### Paso 1: Cargar los Grupos y Permisos

```bash
cd app_euphoria
python manage.py cargar_permisos_grupos
```

✅ Esto crea los grupos: `Administrador_group`, `Vendedor_group`, `Cliente_group`, `Proveedor_group`

### Paso 2: Sincronizar Usuarios Existentes

```bash
python manage.py sincronizar_permisos_usuarios
```

✅ Esto asigna el grupo correcto a todos tus usuarios según su rol

### Paso 3: Verificar que Todo Funciona

```bash
python manage.py verificar_permisos_sistema
```

✅ Muestra un resumen del estado del sistema

## 📝 Uso Diario

### Los permisos se asignan **AUTOMÁTICAMENTE** cuando:

- Creas un nuevo usuario
- Cambias el rol de un usuario
- Actualizas un UserRole

**¡No tienes que hacer nada manualmente!** 🎉

### Verificar un usuario específico:

```bash
python manage.py verificar_permisos_sistema --usuario nombre_usuario
```

### Ver usuarios de un rol:

```bash
python manage.py verificar_permisos_sistema --rol ADMIN
```

## 🔧 Modificar Permisos

1. Edita: `apl_euphoria/fixtures/grupospermisos.json`
2. Recarga: `python manage.py cargar_permisos_grupos`
3. ¡Listo! Los cambios se aplican automáticamente

## 📚 Documentación Completa

Ver: `SISTEMA_PERMISOS_AUTOMATICOS.md` para detalles completos

## ✅ Verificación Rápida

```bash
# Ver estado completo del sistema
python manage.py verificar_permisos_sistema

# Sincronizar si encuentras problemas
python manage.py sincronizar_permisos_usuarios

# Recargar permisos si modificaste el JSON
python manage.py cargar_permisos_grupos
```

## 🎯 Archivos Importantes

- `apl_euphoria/fixtures/grupospermisos.json` - Configuración de permisos
- `apl_euphoria/permissions_utils.py` - Utilidades del sistema
- `customlogin/signals.py` - Asignación automática

---

**¿Problema?** Ejecuta: `python manage.py verificar_permisos_sistema`
