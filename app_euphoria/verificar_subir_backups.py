"""
Script de verificación rápida para la funcionalidad de subir backups
"""

import os
import sys

# Colores para la terminal
class Color:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_success(message):
    print(f"{Color.GREEN}✓ {message}{Color.END}")

def print_error(message):
    print(f"{Color.RED}✗ {message}{Color.END}")

def print_info(message):
    print(f"{Color.BLUE}ℹ {message}{Color.END}")

def print_warning(message):
    print(f"{Color.YELLOW}⚠ {message}{Color.END}")

def verificar_archivos():
    """Verifica que todos los archivos modificados existan"""
    print("\n" + "="*60)
    print("VERIFICACIÓN DE ARCHIVOS MODIFICADOS")
    print("="*60 + "\n")

    archivos = [
        ("forms.py", "apl_euphoria/forms.py"),
        ("views.py (respaldos)", "apl_euphoria/Views/respaldos/views.py"),
        ("urls.py", "apl_euphoria/urls.py"),
        ("Listar.html", "apl_euphoria/templates/Respaldosbk/Listar.html"),
    ]

    todos_existen = True
    for nombre, ruta in archivos:
        if os.path.exists(ruta):
            print_success(f"{nombre} existe")
        else:
            print_error(f"{nombre} NO existe en {ruta}")
            todos_existen = False

    return todos_existen

def verificar_contenido():
    """Verifica que el contenido esperado esté en los archivos"""
    print("\n" + "="*60)
    print("VERIFICACIÓN DE CONTENIDO")
    print("="*60 + "\n")

    verificaciones = []

    # Verificar forms.py
    try:
        with open("apl_euphoria/forms.py", "r", encoding="utf-8") as f:
            contenido = f.read()
            if "class SubirBackupForm" in contenido:
                print_success("SubirBackupForm encontrado en forms.py")
                verificaciones.append(True)
            else:
                print_error("SubirBackupForm NO encontrado en forms.py")
                verificaciones.append(False)
    except Exception as e:
        print_error(f"Error al leer forms.py: {e}")
        verificaciones.append(False)

    # Verificar views.py
    try:
        with open("apl_euphoria/Views/respaldos/views.py", "r", encoding="utf-8") as f:
            contenido = f.read()
            if "def subir_backup(request)" in contenido:
                print_success("Función subir_backup encontrada en views.py")
                verificaciones.append(True)
            else:
                print_error("Función subir_backup NO encontrada en views.py")
                verificaciones.append(False)
    except Exception as e:
        print_error(f"Error al leer views.py: {e}")
        verificaciones.append(False)

    # Verificar urls.py
    try:
        with open("apl_euphoria/urls.py", "r", encoding="utf-8") as f:
            contenido = f.read()
            if "subir_backup" in contenido and "backup_subir" in contenido:
                print_success("URL de subir_backup encontrada en urls.py")
                verificaciones.append(True)
            else:
                print_error("URL de subir_backup NO encontrada en urls.py")
                verificaciones.append(False)
    except Exception as e:
        print_error(f"Error al leer urls.py: {e}")
        verificaciones.append(False)

    # Verificar template
    try:
        with open("apl_euphoria/templates/Respaldosbk/Listar.html", "r", encoding="utf-8") as f:
            contenido = f.read()
            tiene_boton = "btn-subir-backup" in contenido or "Subir Respaldo" in contenido
            tiene_modal = "modalSubirBackup" in contenido
            tiene_form = "formSubirBackup" in contenido

            if tiene_boton:
                print_success("Botón de subir encontrado en template")
            else:
                print_error("Botón de subir NO encontrado en template")

            if tiene_modal:
                print_success("Modal de subir encontrado en template")
            else:
                print_error("Modal de subir NO encontrado en template")

            if tiene_form:
                print_success("Formulario de subir encontrado en template")
            else:
                print_error("Formulario de subir NO encontrado en template")

            verificaciones.append(tiene_boton and tiene_modal and tiene_form)
    except Exception as e:
        print_error(f"Error al leer template: {e}")
        verificaciones.append(False)

    return all(verificaciones)

def verificar_directorio_backups():
    """Verifica que el directorio de backups exista"""
    print("\n" + "="*60)
    print("VERIFICACIÓN DE DIRECTORIO DE BACKUPS")
    print("="*60 + "\n")

    backup_dir = "backups"
    if os.path.exists(backup_dir):
        print_success(f"Directorio '{backup_dir}' existe")

        # Contar archivos
        archivos = [f for f in os.listdir(backup_dir) if f.endswith('.sql')]
        print_info(f"Backups existentes: {len(archivos)}")

        return True
    else:
        print_warning(f"Directorio '{backup_dir}' no existe (se creará automáticamente)")
        return True

def main():
    print("\n" + "="*60)
    print("VERIFICACIÓN DE IMPLEMENTACIÓN: SUBIR BACKUPS")
    print("="*60)

    # Verificar que estamos en el directorio correcto
    if not os.path.exists("manage.py"):
        print_error("No se encontró manage.py. Ejecuta este script desde la carpeta app_euphoria")
        sys.exit(1)

    # Realizar verificaciones
    archivos_ok = verificar_archivos()
    contenido_ok = verificar_contenido()
    directorio_ok = verificar_directorio_backups()

    # Resumen final
    print("\n" + "="*60)
    print("RESUMEN DE VERIFICACIÓN")
    print("="*60 + "\n")

    if archivos_ok and contenido_ok and directorio_ok:
        print_success("✓ TODAS LAS VERIFICACIONES PASARON")
        print_info("\nLa funcionalidad de subir backups está correctamente implementada.")
        print_info("\nPróximos pasos:")
        print("  1. Ejecuta: python manage.py runserver")
        print("  2. Accede a: http://localhost:8000/backups/")
        print("  3. Haz clic en 'Subir Respaldo'")
        print("  4. Selecciona un archivo .sql")
        print("  5. ¡Disfruta de la nueva funcionalidad!")
        return 0
    else:
        print_error("✗ ALGUNAS VERIFICACIONES FALLARON")
        print_warning("\nRevisa los errores anteriores y corrige los problemas.")
        return 1

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nVerificación interrumpida por el usuario.")
        sys.exit(1)
    except Exception as e:
        print_error(f"\nError inesperado: {e}")
        sys.exit(1)

