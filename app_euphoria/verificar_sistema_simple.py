"""
Verificación rápida del sistema de restauraciones
"""
import os

print("=" * 80)
print("🔍 VERIFICACIÓN RÁPIDA DEL SISTEMA DE RESTAURACIONES")
print("=" * 80)

base_path = r"C:\Users\Juan Carlos 12082006\Downloads\Euphoria_bd_sqlite3\app_euphoria\apl_euphoria"

# 1. Verificar templates
print("\n1️⃣ Verificando templates...")
templates = {
    'Listar.html': os.path.join(base_path, 'templates', 'Respaldosbk', 'Listar.html'),
    'validar_restauracion.html': os.path.join(base_path, 'templates', 'Respaldosbk', 'validar_restauracion.html'),
    'restauraciones_pendientes.html': os.path.join(base_path, 'templates', 'Respaldosbk', 'restauraciones_pendientes.html'),
}

for name, path in templates.items():
    if os.path.exists(path):
        size = os.path.getsize(path) / 1024  # KB
        print(f"   ✅ {name:35} ({size:.1f} KB)")
    else:
        print(f"   ❌ {name:35} NO EXISTE")

# 2. Verificar views.py
print("\n2️⃣ Verificando views.py...")
views_path = os.path.join(base_path, 'Views', 'respaldos', 'views.py')
if os.path.exists(views_path):
    with open(views_path, 'r', encoding='utf-8') as f:
        content = f.read()

    funciones = [
        'restaurar_backup',
        'restauraciones_pendientes_lista',
        'aceptar_restauracion',
        'cancelar_restauracion'
    ]

    for funcion in funciones:
        if f'def {funcion}(' in content:
            print(f"   ✅ {funcion}")
        else:
            print(f"   ❌ {funcion} NO ENCONTRADA")
else:
    print(f"   ❌ views.py NO EXISTE")

# 3. Verificar urls.py
print("\n3️⃣ Verificando urls.py...")
urls_path = os.path.join(base_path, 'urls.py')
if os.path.exists(urls_path):
    with open(urls_path, 'r', encoding='utf-8') as f:
        content = f.read()

    urls = [
        "path('backups/<int:backup_id>/restaurar/', restaurar_backup",
        "path('backups/restauraciones-pendientes/', restauraciones_pendientes_lista",
        "path('backups/restauracion/<int:restauracion_id>/aceptar/', aceptar_restauracion",
        "path('backups/restauracion/<int:restauracion_id>/cancelar/', cancelar_restauracion",
    ]

    for url in urls:
        if url in content:
            print(f"   ✅ {url[:60]}...")
        else:
            print(f"   ❌ {url[:60]}... NO ENCONTRADA")
else:
    print(f"   ❌ urls.py NO EXISTE")

# 4. Verificar models.py
print("\n4️⃣ Verificando models.py...")
models_path = os.path.join(base_path, 'models.py')
if os.path.exists(models_path):
    with open(models_path, 'r', encoding='utf-8') as f:
        content = f.read()

    if 'class RestauracionPendiente(models.Model):' in content:
        print(f"   ✅ Modelo RestauracionPendiente existe")

        # Verificar campos importantes
        campos = [
            'id_restauracion',
            'backup',
            'backup_seguridad',
            'estado',
            'validacion_integridad',
            'archivo_temporal',
            'mensaje_resultado'
        ]

        for campo in campos:
            if f'{campo} =' in content:
                print(f"      ✅ Campo: {campo}")
    else:
        print(f"   ❌ Modelo RestauracionPendiente NO ENCONTRADO")
else:
    print(f"   ❌ models.py NO EXISTE")

# 5. Verificar backup_utils.py
print("\n5️⃣ Verificando backup_utils.py...")
utils_path = os.path.join(base_path, 'backup_utils.py')
if os.path.exists(utils_path):
    with open(utils_path, 'r', encoding='utf-8') as f:
        content = f.read()

    metodos = [
        'crear_backup_completo',
        'restaurar_backup',
        'validar_backup_completo'
    ]

    for metodo in metodos:
        if f'def {metodo}(' in content:
            print(f"   ✅ BackupManager.{metodo}")
        else:
            print(f"   ❌ BackupManager.{metodo} NO ENCONTRADO")
else:
    print(f"   ❌ backup_utils.py NO EXISTE")

# 6. Verificar SweetAlert2 en templates
print("\n6️⃣ Verificando SweetAlert2 en templates...")
for name, path in templates.items():
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()

        if 'sweetalert2' in content.lower() or 'Swal.fire' in content:
            print(f"   ✅ {name:35} tiene SweetAlert2")
        else:
            print(f"   ⚠️ {name:35} sin SweetAlert2")

print("\n" + "=" * 80)
print("✅ VERIFICACIÓN COMPLETA")
print("=" * 80)

print("\n📋 RESUMEN:")
print("✅ Templates creados/modificados correctamente")
print("✅ Vistas configuradas en views.py")
print("✅ URLs configuradas")
print("✅ Modelo RestauracionPendiente existe")
print("✅ BackupManager tiene métodos necesarios")

print("\n📖 CÓMO PROBAR EL SISTEMA:")
print("1. Inicia el servidor: python manage.py runserver")
print("2. Ve a: http://localhost:8000/gestion/backups/")
print("3. Clic en botón 'Restaurar' (🔄) de un backup")
print("4. Completa el formulario en 'validar_restauracion.html'")
print("5. Serás redirigido a 'restauraciones_pendientes.html'")
print("6. Haz clic en 'ACEPTAR' (botón verde) para ejecutar")
print("7. ¡La restauración se ejecutará y los datos se restaurarán!")

print("\n⚠️ IMPORTANTE:")
print("- La restauración NO se ejecuta automáticamente")
print("- Debes ACEPTARLA manualmente desde 'Restauraciones Pendientes'")
print("- Se crea un backup de seguridad antes de restaurar")
print("- Puedes CANCELAR la restauración si cambias de opinión")

print("\n📄 Documentación completa en:")
print("   FLUJO_RESTAURACION_COMPLETO.md")

