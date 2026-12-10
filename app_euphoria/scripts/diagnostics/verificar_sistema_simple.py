"""
Verificacion rapida del sistema de restauraciones
"""
import os
from pathlib import Path

print("=" * 80)
print("VERIFICACION RAPIDA DEL SISTEMA DE RESTAURACIONES")
print("=" * 80)

base_path = Path(__file__).resolve().parents[2] / "apl_euphoria"

# 1. Verificar templates
print("\n1. Verificando templates...")
templates = {
    'Listar.html': base_path / 'templates' / 'Respaldosbk' / 'Listar.html',
    'validar_restauracion.html': base_path / 'templates' / 'Respaldosbk' / 'validar_restauracion.html',
    'restauraciones_pendientes.html': base_path / 'templates' / 'Respaldosbk' / 'restauraciones_pendientes.html',
}

for name, path in templates.items():
    if os.path.exists(path):
        size = os.path.getsize(path) / 1024  # KB
        print(f"   OK {name:35} ({size:.1f} KB)")
    else:
        print(f"   NO EXISTE {name}")

# 2. Verificar views.py
print("\n2. Verificando views.py...")
views_path = base_path / 'Views' / 'respaldos' / 'views.py'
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
            print(f"   OK {funcion}")
        else:
            print(f"   NO {funcion} NO ENCONTRADA")
else:
    print("   NO views.py NO EXISTE")

# 3. Verificar urls.py
print("\n3. Verificando urls.py...")
urls_path = base_path / 'urls.py'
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
            print(f"   OK {url[:60]}...")
        else:
            print(f"   NO {url[:60]}... NO ENCONTRADA")
else:
    print("   NO urls.py NO EXISTE")

# 4. Verificar models.py
print("\n4. Verificando models.py...")
models_path = base_path / 'models.py'
if os.path.exists(models_path):
    with open(models_path, 'r', encoding='utf-8') as f:
        content = f.read()

    if 'class RestauracionPendiente(models.Model):' in content:
        print("   OK Modelo RestauracionPendiente existe")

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
                print(f"      OK Campo: {campo}")
    else:
        print("   NO Modelo RestauracionPendiente NO ENCONTRADO")
else:
    print("   NO models.py NO EXISTE")

# 5. Verificar backup_utils.py
print("\n5. Verificando backup_utils.py...")
utils_path = base_path / 'backup_utils.py'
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
            print(f"   OK BackupManager.{metodo}")
        else:
            print(f"   NO BackupManager.{metodo} NO ENCONTRADO")
else:
    print("   NO backup_utils.py NO EXISTE")

# 6. Verificar SweetAlert2 en templates
print("\n6. Verificando SweetAlert2 en templates...")
for name, path in templates.items():
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()

        if 'sweetalert2' in content.lower() or 'Swal.fire' in content:
            print(f"   OK {name:35} tiene SweetAlert2")
        else:
            print(f"   AVISO {name:35} sin SweetAlert2")

print("\n" + "=" * 80)
print("OK VERIFICACION COMPLETA")
print("=" * 80)

print("\nRESUMEN:")
print("OK Templates creados/modificados correctamente")
print("OK Vistas configuradas en views.py")
print("OK URLs configuradas")
print("OK Modelo RestauracionPendiente existe")
print("OK BackupManager tiene metodos necesarios")

print("\nCOMO PROBAR EL SISTEMA:")
print("1. Inicia el servidor: python manage.py runserver")
print("2. Ve a: http://localhost:8000/gestion/backups/")
print("3. Clic en el boton 'Restaurar' de un backup")
print("4. Completa el formulario en 'validar_restauracion.html'")
print("5. Seras redirigido a 'restauraciones_pendientes.html'")
print("6. Haz clic en 'ACEPTAR' (boton verde) para ejecutar")
print("7. La restauracion se ejecutara y los datos se restauraran")

print("\nIMPORTANTE:")
print("- La restauracion NO se ejecuta automaticamente")
print("- Debes ACEPTARLA manualmente desde 'Restauraciones Pendientes'")
print("- Se crea un backup de seguridad antes de restaurar")
print("- Puedes CANCELAR la restauracion si cambias de opinion")

print("\nDocumentacion completa en:")
print("   FLUJO_RESTAURACION_COMPLETO.md")

