"""
Script de prueba para verificar el sistema de restauración de backups
"""

import os
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from apl_euphoria.models import Backup, RestauracionPendiente
from apl_euphoria.backup_utils import BackupManager
from django.utils import timezone


def test_crear_backup():
    """Prueba crear un backup"""
    print("\n" + "=" * 70)
    print("TEST 1: CREAR BACKUP")
    print("=" * 70)

    resultado = BackupManager.crear_backup_completo(
        descripcion="Backup de prueba del sistema",
        usuario=None,
        encriptar=False
    )

    if resultado['exito']:
        print(f"✅ Backup creado exitosamente")
        print(f"   - ID: {resultado['backup'].id_backup}")
        print(f"   - Versión: {resultado['backup'].version}")
        print(f"   - Tamaño: {resultado['tamanio_mb']} MB")
        print(f"   - Checksum: {resultado['checksum'][:16]}...")
        return resultado['backup']
    else:
        print(f"❌ Error: {resultado['mensaje']}")
        return None


def test_validar_backup(backup):
    """Prueba validar un backup"""
    print("\n" + "=" * 70)
    print("TEST 2: VALIDAR BACKUP")
    print("=" * 70)

    validacion = BackupManager.validar_backup_completo(backup.id_backup)

    print(f"Archivo existe: {'✅' if validacion.get('archivo_existe') else '❌'}")
    print(f"Integridad: {'✅' if validacion.get('integridad') else '❌'}")
    print(f"Tamaño válido: {'✅' if validacion.get('tamanio_valido') else '❌'}")
    print(f"Estado completado: {'✅' if validacion.get('estado_completado') else '❌'}")
    print(f"Válido para restaurar: {'✅' if validacion.get('valido') else '❌'}")

    if validacion.get('advertencias'):
        print("\n⚠️  Advertencias:")
        for adv in validacion['advertencias']:
            print(f"   - {adv}")

    if validacion.get('errores'):
        print("\n❌ Errores:")
        for err in validacion['errores']:
            print(f"   - {err}")

    return validacion.get('valido', False)


def test_listar_restauraciones_pendientes():
    """Prueba listar restauraciones pendientes"""
    print("\n" + "=" * 70)
    print("TEST 3: LISTAR RESTAURACIONES PENDIENTES")
    print("=" * 70)

    pendientes = RestauracionPendiente.objects.filter(estado='P')

    if pendientes.exists():
        print(f"📋 Restauraciones pendientes encontradas: {pendientes.count()}")
        for rest in pendientes:
            print(f"\n   ID: {rest.id_restauracion}")
            print(f"   Backup: {rest.backup.nombre_archivo}")
            print(f"   Usuario: {rest.usuario.nombre if rest.usuario else 'Sistema'}")
            print(f"   Fecha: {rest.fecha_solicitud}")
            print(f"   Estado: {rest.get_estado_display()}")
            print(f"   Validación Integridad: {'✅' if rest.validacion_integridad else '❌'}")
            print(f"   Validación Compatibilidad: {'✅' if rest.validacion_compatibilidad else '❌'}")
            if rest.archivo_temporal:
                print(f"   Archivo temporal: {rest.archivo_temporal}")
                print(f"   Archivo existe: {'✅' if os.path.exists(rest.archivo_temporal) else '❌'}")
    else:
        print("✅ No hay restauraciones pendientes")

    return pendientes


def test_estadisticas_backups():
    """Muestra estadísticas de backups"""
    print("\n" + "=" * 70)
    print("TEST 4: ESTADÍSTICAS DE BACKUPS")
    print("=" * 70)

    total = Backup.objects.count()
    completados = Backup.objects.filter(estado='C').count()
    pendientes = Backup.objects.filter(estado='P').count()
    fallidos = Backup.objects.filter(estado='F').count()
    encriptados = Backup.objects.filter(encriptado=True).count()

    print(f"Total de backups: {total}")
    print(f"Completados: {completados}")
    print(f"Pendientes: {pendientes}")
    print(f"Fallidos: {fallidos}")
    print(f"Encriptados: {encriptados}")

    if total > 0:
        ultimo = Backup.objects.order_by('-fecha_creacion').first()
        print(f"\nÚltimo backup:")
        print(f"   - ID: {ultimo.id_backup}")
        print(f"   - Nombre: {ultimo.nombre_archivo}")
        print(f"   - Fecha: {ultimo.fecha_creacion}")
        print(f"   - Estado: {ultimo.get_estado_display()}")
        print(f"   - Versión: {ultimo.version}")


def test_estadisticas_restauraciones():
    """Muestra estadísticas de restauraciones"""
    print("\n" + "=" * 70)
    print("TEST 5: ESTADÍSTICAS DE RESTAURACIONES")
    print("=" * 70)

    total = RestauracionPendiente.objects.count()
    pendientes = RestauracionPendiente.objects.filter(estado='P').count()
    ejecutadas = RestauracionPendiente.objects.filter(estado='E').count()
    fallidas = RestauracionPendiente.objects.filter(estado='F').count()
    rechazadas = RestauracionPendiente.objects.filter(estado='R').count()

    print(f"Total de restauraciones: {total}")
    print(f"Pendientes: {pendientes}")
    print(f"Ejecutadas: {ejecutadas}")
    print(f"Fallidas: {fallidas}")
    print(f"Rechazadas: {rechazadas}")

    if total > 0:
        ultima = RestauracionPendiente.objects.order_by('-fecha_solicitud').first()
        print(f"\nÚltima restauración:")
        print(f"   - ID: {ultima.id_restauracion}")
        print(f"   - Backup: {ultima.backup.nombre_archivo}")
        print(f"   - Estado: {ultima.get_estado_display()}")
        print(f"   - Fecha solicitud: {ultima.fecha_solicitud}")
        if ultima.fecha_respuesta:
            print(f"   - Fecha respuesta: {ultima.fecha_respuesta}")
        if ultima.mensaje_resultado:
            print(f"   - Resultado: {ultima.mensaje_resultado[:100]}...")


def main():
    """Ejecutar todas las pruebas"""
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 15 + "PRUEBAS DEL SISTEMA DE RESTAURACIÓN" + " " * 17 + "║")
    print("╚" + "=" * 68 + "╝")

    try:
        # Test 1: Crear backup
        backup = test_crear_backup()

        # Test 2: Validar backup
        if backup:
            test_validar_backup(backup)

        # Test 3: Listar restauraciones pendientes
        test_listar_restauraciones_pendientes()

        # Test 4: Estadísticas de backups
        test_estadisticas_backups()

        # Test 5: Estadísticas de restauraciones
        test_estadisticas_restauraciones()

        print("\n" + "=" * 70)
        print("✅ TODAS LAS PRUEBAS COMPLETADAS")
        print("=" * 70)
        print()

    except Exception as e:
        print(f"\n❌ ERROR EN LAS PRUEBAS: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()

