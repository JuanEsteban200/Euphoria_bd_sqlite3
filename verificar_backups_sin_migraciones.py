"""
Script de Prueba para el Nuevo Sistema de Respaldos
Verifica que los backups NO incluyan la tabla django_migrations

Uso:
    python verificar_backups_sin_migraciones.py [ruta_al_backup.sql]
"""

import sys
import os


def verificar_backup_sin_migraciones(ruta_backup):
    """
    Verifica que un archivo de backup NO contenga referencias a django_migrations

    Args:
        ruta_backup: Ruta al archivo .sql de backup

    Returns:
        tuple: (es_valido, detalles)
    """
    if not os.path.exists(ruta_backup):
        return False, f"❌ Error: El archivo '{ruta_backup}' no existe"

    print(f"\n🔍 Analizando backup: {os.path.basename(ruta_backup)}")
    print(f"📁 Ruta: {ruta_backup}")
    print(f"📦 Tamaño: {os.path.getsize(ruta_backup) / 1024 / 1024:.2f} MB\n")

    encontro_migraciones = False
    lineas_con_migraciones = []
    total_lineas = 0
    lineas_create_table = []
    lineas_insert_into = []

    try:
        with open(ruta_backup, 'r', encoding='utf-8', errors='ignore') as f:
            for num_linea, linea in enumerate(f, 1):
                total_lineas = num_linea
                linea_lower = linea.lower().strip()

                # Buscar referencias a django_migrations
                if 'django_migrations' in linea_lower:
                    encontro_migraciones = True
                    lineas_con_migraciones.append((num_linea, linea.strip()[:100]))

                # Contar tablas creadas
                if 'create table' in linea_lower and 'django_migrations' not in linea_lower:
                    # Extraer nombre de la tabla
                    partes = linea_lower.split('create table')
                    if len(partes) > 1:
                        tabla = partes[1].strip().split()[0].replace('`', '').replace('(', '')
                        if tabla and tabla != 'if':
                            lineas_create_table.append(tabla)

                # Contar inserts
                if 'insert into' in linea_lower and 'django_migrations' not in linea_lower:
                    partes = linea_lower.split('insert into')
                    if len(partes) > 1:
                        tabla = partes[1].strip().split()[0].replace('`', '')
                        if tabla and tabla not in lineas_insert_into:
                            lineas_insert_into.append(tabla)

        print("=" * 70)
        print("RESULTADOS DEL ANÁLISIS")
        print("=" * 70)

        if encontro_migraciones:
            print("\n❌ FALLO: El backup CONTIENE referencias a django_migrations")
            print(f"\n⚠️  Se encontraron {len(lineas_con_migraciones)} línea(s) con 'django_migrations':")
            for num, contenido in lineas_con_migraciones[:10]:  # Mostrar máximo 10
                print(f"   Línea {num}: {contenido}...")
            if len(lineas_con_migraciones) > 10:
                print(f"   ... y {len(lineas_con_migraciones) - 10} más")

            print("\n📝 ACCIÓN REQUERIDA:")
            print("   Este backup fue creado con el sistema antiguo.")
            print("   Para crear backups sin migraciones, asegúrate de usar")
            print("   la versión actualizada del sistema de respaldos.")

            return False, "Backup contiene migraciones"
        else:
            print("\n✅ ÉXITO: El backup NO contiene referencias a django_migrations")

            print(f"\n📊 Estadísticas del Backup:")
            print(f"   • Total de líneas: {total_lineas:,}")
            print(f"   • Tablas creadas: {len(lineas_create_table)}")
            print(f"   • Tablas con datos: {len(lineas_insert_into)}")

            if lineas_create_table:
                print(f"\n📋 Tablas incluidas en el backup (primeras 15):")
                for i, tabla in enumerate(lineas_create_table[:15], 1):
                    print(f"   {i:2d}. {tabla}")
                if len(lineas_create_table) > 15:
                    print(f"   ... y {len(lineas_create_table) - 15} más")

            print("\n✅ Este backup es compatible con el nuevo sistema.")
            print("   Solo contiene datos de la aplicación.")
            print("   Las migraciones se preservarán al restaurar.")

            return True, "Backup válido sin migraciones"

    except Exception as e:
        error_msg = f"Error al leer el archivo: {str(e)}"
        print(f"\n❌ {error_msg}")
        return False, error_msg


def verificar_directorio_backups(directorio):
    """
    Verifica todos los backups en un directorio
    """
    if not os.path.exists(directorio):
        print(f"❌ Error: El directorio '{directorio}' no existe")
        return

    archivos_sql = [f for f in os.listdir(directorio) if f.endswith('.sql')]

    if not archivos_sql:
        print(f"⚠️  No se encontraron archivos .sql en '{directorio}'")
        return

    print(f"\n{'=' * 70}")
    print(f"VERIFICACIÓN DE DIRECTORIO DE BACKUPS")
    print(f"{'=' * 70}")
    print(f"📁 Directorio: {directorio}")
    print(f"📦 Archivos encontrados: {len(archivos_sql)}\n")

    resultados = {'validos': 0, 'con_migraciones': 0, 'errores': 0}

    for i, archivo in enumerate(archivos_sql, 1):
        print(f"\n[{i}/{len(archivos_sql)}] " + "=" * 60)
        ruta_completa = os.path.join(directorio, archivo)
        es_valido, mensaje = verificar_backup_sin_migraciones(ruta_completa)

        if es_valido:
            resultados['validos'] += 1
        elif 'contiene migraciones' in mensaje.lower():
            resultados['con_migraciones'] += 1
        else:
            resultados['errores'] += 1

    # Resumen final
    print(f"\n{'=' * 70}")
    print("RESUMEN FINAL")
    print(f"{'=' * 70}")
    print(f"✅ Backups válidos (sin migraciones): {resultados['validos']}")
    print(f"⚠️  Backups con migraciones (sistema antiguo): {resultados['con_migraciones']}")
    print(f"❌ Errores: {resultados['errores']}")
    print(f"📊 Total: {len(archivos_sql)}\n")

    if resultados['validos'] == len(archivos_sql):
        print("🎉 ¡Perfecto! Todos los backups son compatibles con el nuevo sistema.")
    elif resultados['con_migraciones'] > 0:
        print("⚠️  Algunos backups fueron creados con el sistema antiguo.")
        print("   Considera crear nuevos backups con el sistema actualizado.")


def main():
    """Función principal"""
    print("\n" + "=" * 70)
    print("VERIFICADOR DE BACKUPS SIN MIGRACIONES")
    print("Sistema de Respaldos Euphoria v2.0")
    print("=" * 70)

    if len(sys.argv) > 1:
        ruta = sys.argv[1]

        # Si es un directorio, verificar todos los backups
        if os.path.isdir(ruta):
            verificar_directorio_backups(ruta)
        # Si es un archivo, verificar solo ese
        elif os.path.isfile(ruta):
            es_valido, mensaje = verificar_backup_sin_migraciones(ruta)

            print("\n" + "=" * 70)
            if es_valido:
                print("✅ RESULTADO: VÁLIDO")
                sys.exit(0)
            else:
                print("❌ RESULTADO: INVÁLIDO")
                sys.exit(1)
        else:
            print(f"❌ Error: '{ruta}' no es un archivo o directorio válido")
            sys.exit(1)
    else:
        # Buscar directorio de backups por defecto
        directorios_posibles = [
            os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'backups'),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backups'),
            'backups'
        ]

        directorio_encontrado = None
        for dir_posible in directorios_posibles:
            if os.path.exists(dir_posible):
                directorio_encontrado = os.path.abspath(dir_posible)
                break

        if directorio_encontrado:
            verificar_directorio_backups(directorio_encontrado)
        else:
            print("\n⚠️  No se especificó una ruta y no se encontró el directorio 'backups'")
            print("\nUso:")
            print("  python verificar_backups_sin_migraciones.py <ruta_al_backup.sql>")
            print("  python verificar_backups_sin_migraciones.py <directorio_de_backups>")
            print("\nEjemplos:")
            print("  python verificar_backups_sin_migraciones.py backups/backup_20260210_120000.sql")
            print("  python verificar_backups_sin_migraciones.py backups/")
            sys.exit(1)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Verificación cancelada por el usuario")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

