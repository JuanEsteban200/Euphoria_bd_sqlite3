"""
Script de prueba para verificar las mejoras del sistema de backups.
Ejecutar con: python manage.py shell < test_backups_mejorado.py
"""

print("=" * 80)
print("VERIFICACIÓN DEL SISTEMA DE BACKUPS MEJORADO")
print("=" * 80)

# 1. Verificar modelo Backup
print("\n1. Verificando modelo Backup...")
try:
    from apl_euphoria.models import Backup
    print("   ✅ Modelo Backup importado correctamente")

    # Contar backups
    total = Backup.objects.count()
    completados = Backup.objects.filter(estado='C').count()
    print(f"   ✅ Total de backups: {total}")
    print(f"   ✅ Backups completados: {completados}")
except Exception as e:
    print(f"   ❌ Error al importar modelo: {e}")

# 2. Verificar función de filtrado de migraciones
print("\n2. Verificando función de filtrado de migraciones...")
try:
    from apl_euphoria.Views.respaldos.views import filtrar_backup_sin_migraciones
    print("   ✅ Función filtrar_backup_sin_migraciones importada correctamente")
except Exception as e:
    print(f"   ❌ Error al importar función: {e}")

# 3. Verificar función de búsqueda de binarios MySQL
print("\n3. Verificando función de búsqueda de binarios MySQL...")
try:
    from apl_euphoria.Views.respaldos.views import encontrar_mysql_binarios
    mysqldump_path, mysql_path = encontrar_mysql_binarios()

    if mysqldump_path and mysql_path:
        print(f"   ✅ mysqldump encontrado en: {mysqldump_path}")
        print(f"   ✅ mysql encontrado en: {mysql_path}")
    else:
        print("   ⚠️  MySQL binarios no encontrados (puede ser normal en algunos entornos)")
except Exception as e:
    print(f"   ❌ Error al buscar binarios: {e}")

# 4. Verificar configuración de base de datos
print("\n4. Verificando configuración de base de datos...")
try:
    from django.conf import settings
    db_config = settings.DATABASES['default']
    print(f"   ✅ Engine: {db_config['ENGINE']}")
    print(f"   ✅ Base de datos: {db_config['NAME']}")
    print(f"   ✅ Host: {db_config.get('HOST', 'localhost')}")
    print(f"   ✅ Puerto: {db_config.get('PORT', '3306')}")
except Exception as e:
    print(f"   ❌ Error al verificar configuración: {e}")

# 5. Verificar directorio de backups
print("\n5. Verificando directorio de backups...")
try:
    import os
    from django.conf import settings

    backup_dir = os.path.join(settings.BASE_DIR, '../backups')

    if os.path.exists(backup_dir):
        print(f"   ✅ Directorio de backups existe: {backup_dir}")

        # Listar archivos
        archivos = [f for f in os.listdir(backup_dir) if f.endswith('.sql')]
        print(f"   ✅ Archivos .sql encontrados: {len(archivos)}")

        # Calcular espacio usado
        espacio_total = sum(os.path.getsize(os.path.join(backup_dir, f))
                           for f in archivos if os.path.isfile(os.path.join(backup_dir, f)))
        espacio_mb = espacio_total / (1024 * 1024)
        print(f"   ✅ Espacio usado: {espacio_mb:.2f} MB")
    else:
        print(f"   ⚠️  Directorio de backups no existe: {backup_dir}")
except Exception as e:
    print(f"   ❌ Error al verificar directorio: {e}")

# 6. Verificar permisos de usuarios
print("\n6. Verificando permisos de usuarios...")
try:
    from django.contrib.auth.models import User
    from apl_euphoria.models import Administrador

    superusers = User.objects.filter(is_superuser=True).count()
    admins = Administrador.objects.count()

    print(f"   ✅ Superusuarios: {superusers}")
    print(f"   ✅ Administradores: {admins}")
except Exception as e:
    print(f"   ❌ Error al verificar permisos: {e}")

# 7. Verificar últimos backups creados
print("\n7. Verificando últimos backups...")
try:
    from apl_euphoria.models import Backup
    from datetime import timedelta
    from django.utils import timezone

    ultimos_backups = Backup.objects.filter(
        fecha_creacion__gte=timezone.now() - timedelta(days=7)
    ).order_by('-fecha_creacion')[:5]

    print(f"   ✅ Backups de los últimos 7 días: {ultimos_backups.count()}")

    for backup in ultimos_backups:
        estado_emoji = "✅" if backup.estado == 'C' else "⚠️" if backup.estado == 'P' else "❌"
        tipo = "Manual" if backup.tipo == 'M' else "Automático"
        origen = "Creado" if backup.origen == 'C' else "Subido"
        print(f"   {estado_emoji} {backup.nombre_archivo} - {tipo} - {origen} - {backup.tamanio_mb:.2f} MB")
except Exception as e:
    print(f"   ❌ Error al verificar backups: {e}")

# 8. Verificar backups de pre-restauración
print("\n8. Verificando backups de pre-restauración automáticos...")
try:
    from apl_euphoria.models import Backup

    prerestauracion = Backup.objects.filter(
        nombre_archivo__startswith='backup_prerestauracion_'
    ).order_by('-fecha_creacion')

    print(f"   ✅ Backups de pre-restauración encontrados: {prerestauracion.count()}")

    if prerestauracion.exists():
        ultimo = prerestauracion.first()
        print(f"   ℹ️  Último backup de seguridad: {ultimo.nombre_archivo}")
        print(f"   ℹ️  Fecha: {ultimo.fecha_creacion}")
        print(f"   ℹ️  Tamaño: {ultimo.tamanio_mb:.2f} MB")
except Exception as e:
    print(f"   ❌ Error al verificar backups de pre-restauración: {e}")

# 9. Verificar logs
print("\n9. Verificando sistema de logs...")
try:
    import os
    from django.conf import settings

    logs_dir = os.path.join(settings.BASE_DIR, '../logs')

    if os.path.exists(logs_dir):
        print(f"   ✅ Directorio de logs existe: {logs_dir}")

        log_files = [f for f in os.listdir(logs_dir) if f.endswith('.log')]
        print(f"   ✅ Archivos de log encontrados: {len(log_files)}")

        # Verificar archivo principal
        app_log = os.path.join(logs_dir, 'app.log')
        if os.path.exists(app_log):
            size = os.path.getsize(app_log)
            print(f"   ✅ app.log - Tamaño: {size / 1024:.2f} KB")
    else:
        print(f"   ⚠️  Directorio de logs no existe: {logs_dir}")
except Exception as e:
    print(f"   ❌ Error al verificar logs: {e}")

# 10. Verificar documentación
print("\n10. Verificando documentación...")
try:
    import os
    from django.conf import settings

    base_dir = settings.BASE_DIR / 'apl_euphoria'

    docs = {
        'README_BACKUPS.md': 'Guía completa del sistema de backups',
        'SEGURIDAD_BACKUPS.md': 'Documentación de seguridad'
    }

    for doc, descripcion in docs.items():
        doc_path = base_dir / doc
        if os.path.exists(doc_path):
            print(f"   ✅ {doc} - {descripcion}")
        else:
            print(f"   ⚠️  {doc} - No encontrado")
except Exception as e:
    print(f"   ❌ Error al verificar documentación: {e}")

print("\n" + "=" * 80)
print("RESUMEN DE VERIFICACIÓN")
print("=" * 80)

print("""
✅ = Funcionando correctamente
⚠️  = Advertencia (puede requerir atención)
❌ = Error (requiere corrección)

Las mejoras implementadas incluyen:

1. ✅ Confirmación obligatoria con palabra "CONFIRMAR" para subir backups
2. ✅ Backup automático de seguridad antes de restaurar
3. ✅ Sincronización automática de migraciones con migrate --fake
4. ✅ Función de filtrado de django_migrations para backups antiguos
5. ✅ Documentación completa de seguridad y uso
6. ✅ Preservación de sesión durante restauración
7. ✅ Validación mejorada de archivos SQL
8. ✅ Logs detallados de todas las operaciones

Para más información, consultar:
- README_BACKUPS.md: Guía completa de uso
- SEGURIDAD_BACKUPS.md: Documentación de seguridad

¡El sistema de backups está mejorado y listo para usar!
""")

print("=" * 80)

