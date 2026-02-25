"""
Script para buscar y configurar MySQL en el PATH automáticamente
"""
import os
import sys
import subprocess

def buscar_mysql():
    """Busca MySQL en ubicaciones comunes"""
    rutas_comunes = [
        r'C:\Program Files\MySQL\MySQL Server 8.0\bin',
        r'C:\Program Files\MySQL\MySQL Server 8.1\bin',
        r'C:\Program Files\MySQL\MySQL Server 5.7\bin',
        r'C:\xampp\mysql\bin',
        r'C:\wamp64\bin\mysql\mysql8.0.30\bin',
        r'C:\wamp64\bin\mysql\mysql8.0.31\bin',
        r'C:\wamp\bin\mysql\mysql8.0.30\bin',
        r'C:\laragon\bin\mysql\mysql-8.0.30-winx64\bin',
        r'C:\MariaDB 10.5\bin',
        r'C:\MariaDB 10.6\bin',
    ]

    print("Buscando MySQL/MariaDB en el sistema...")
    print()

    encontradas = []

    for ruta in rutas_comunes:
        mysqldump = os.path.join(ruta, 'mysqldump.exe')
        mysql = os.path.join(ruta, 'mysql.exe')

        if os.path.exists(mysqldump) and os.path.exists(mysql):
            encontradas.append(ruta)
            print(f"✓ Encontrado: {ruta}")

    # Buscar en todas las unidades
    print()
    print("Buscando en otras ubicaciones...")
    for letra in ['C', 'D', 'E']:
        try:
            for root, dirs, files in os.walk(f'{letra}:\\'):
                if 'mysqldump.exe' in files:
                    if root not in encontradas:
                        encontradas.append(root)
                        print(f"✓ Encontrado: {root}")
                # Limitar profundidad para que no tarde mucho
                if root.count(os.sep) > 4:
                    del dirs[:]
        except:
            pass

    return encontradas

def verificar_en_path():
    """Verifica si MySQL ya está en el PATH"""
    try:
        result = subprocess.run(
            ['mysqldump', '--version'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        if result.returncode == 0:
            return True
    except:
        pass
    return False

def main():
    print("="*70)
    print("CONFIGURADOR DE MYSQL PARA BACKUPS")
    print("="*70)
    print()

    # Verificar si ya está en PATH
    if verificar_en_path():
        print("✓ MySQL ya está configurado en el PATH del sistema")
        print()
        result = subprocess.run(['mysqldump', '--version'], capture_output=True, text=True)
        print(result.stdout)
        print()
        print("Ya puedes crear backups desde la aplicación.")
        return

    print("⚠ MySQL NO está en el PATH del sistema")
    print()

    # Buscar MySQL
    rutas = buscar_mysql()

    print()
    print("="*70)

    if not rutas:
        print("✗ No se encontró MySQL/MariaDB en el sistema")
        print()
        print("SOLUCIONES:")
        print("1. Instala MySQL: https://dev.mysql.com/downloads/installer/")
        print("2. Instala XAMPP: https://www.apachefriends.org/")
        print("3. O especifica manualmente la ruta en el código")
        return

    print(f"Se encontraron {len(rutas)} instalación(es) de MySQL")
    print()
    print("OPCIONES:")
    print()

    for i, ruta in enumerate(rutas, 1):
        print(f"{i}. {ruta}")

    print()
    print("Para agregar MySQL al PATH, tienes 2 opciones:")
    print()
    print("OPCIÓN A: Temporal (solo esta sesión de PowerShell)")
    print("-" * 70)
    for i, ruta in enumerate(rutas, 1):
        print(f"{i}. Copia y ejecuta este comando en PowerShell:")
        print(f'   $env:Path += ";{ruta}"')
        print()

    print()
    print("OPCIÓN B: Permanente (recomendado)")
    print("-" * 70)
    print("1. Presiona Windows + R")
    print("2. Escribe: sysdm.cpl")
    print("3. Ve a 'Opciones avanzadas' → 'Variables de entorno'")
    print("4. En 'Variables del sistema', busca 'Path' → 'Editar'")
    print("5. Clic en 'Nuevo' y pega una de estas rutas:")
    for ruta in rutas:
        print(f"   {ruta}")
    print("6. Aceptar todo y reinicia PowerShell")
    print()
    print("="*70)
    print()
    print("Después de configurar:")
    print("1. Cierra y abre una nueva terminal")
    print("2. Verifica con: mysqldump --version")
    print("3. Recarga la aplicación web")
    print("4. Intenta crear un backup")
    print()

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrumpido por el usuario")
    except Exception as e:
        print(f"\n✗ Error: {e}")

