"""
Script de prueba para el sistema de backups avanzado
Ejecutar con: python manage.py shell < test_backup_system.py
"""

from apl_euphoria.backup_utils import BackupManager, BackupValidator, BackupEncryption
from apl_euphoria.models import Backup
import os
from pathlib import Path

print("="*60)
print("PRUEBA DEL SISTEMA DE BACKUPS AVANZADO")
print("="*60)

# Test 1: Crear backup sin encriptar
print("\n[TEST 1] Creando backup sin encriptación...")
resultado = BackupManager.crear_backup_completo(
    descripcion="Test backup sin encriptación",
    usuario=None,
    encriptar=False
)

if resultado['exito']:
    backup = resultado['backup']
    print(f"✓ Backup creado exitosamente")
    print(f"  - ID: {backup.id_backup}")
    print(f"  - Versión: v{backup.version}")
    print(f"  - Tamaño: {resultado['tamanio_mb']} MB")
    print(f"  - Checksum: {resultado['checksum'][:16]}...")
    print(f"  - Django: {backup.django_version}")
    print(f"  - Git commit: {backup.git_commit[:8] if backup.git_commit else 'N/A'}")
    
    # Test 2: Validar el backup creado
    print(f"\n[TEST 2] Validando backup {backup.id_backup}...")
    validacion = BackupManager.validar_backup_completo(backup.id_backup)
    
    if validacion['valido']:
        print("✓ Backup válido para restaurar")
        if validacion['advertencias']:
            print(f"  ⚠ Advertencias ({len(validacion['advertencias'])}):")
            for adv in validacion['advertencias']:
                print(f"    - {adv}")
    else:
        print("✗ Backup inválido")
        print(f"  Errores:")
        for err in validacion['errores']:
            print(f"    - {err}")
    
    # Test 3: Calcular checksum manualmente
    print(f"\n[TEST 3] Verificando checksum manualmente...")
    checksum_manual = BackupValidator.calcular_checksum(backup.ruta_archivo)
    if checksum_manual == backup.checksum_sha256:
        print("✓ Checksum verificado correctamente")
    else:
        print("✗ Checksum no coincide")
    
    # Test 4: Validar versión Django
    print(f"\n[TEST 4] Validando versión Django...")
    resultado_version = BackupValidator.validar_version_django(backup.django_version)
    print(f"  Compatible: {resultado_version['compatible']}")
    print(f"  Mensaje: {resultado_version['mensaje']}")
    
    # Test 5: Validar tamaño
    print(f"\n[TEST 5] Validando tamaño del archivo...")
    resultado_tamanio = BackupValidator.validar_tamanio(
        backup.ruta_archivo,
        backup.tamanio
    )
    print(f"  Válido: {resultado_tamanio['valido']}")
    print(f"  {resultado_tamanio['mensaje']}")
    
    # Test 6: Validar contenido SQL
    print(f"\n[TEST 6] Validando contenido SQL...")
    resultado_sql = BackupValidator.validar_archivo_sql(backup.ruta_archivo)
    print(f"  Válido: {resultado_sql['valido']}")
    print(f"  {resultado_sql['mensaje']}")
    
else:
    print(f"✗ Error al crear backup: {resultado['mensaje']}")

# Test 7: Crear backup con encriptación
print("\n[TEST 7] Creando backup con encriptación AES-256...")
resultado_enc = BackupManager.crear_backup_completo(
    descripcion="Test backup encriptado",
    usuario=None,
    encriptar=True,
    password="test_password_123"
)

if resultado_enc['exito']:
    backup_enc = resultado_enc['backup']
    print(f"✓ Backup encriptado creado exitosamente")
    print(f"  - ID: {backup_enc.id_backup}")
    print(f"  - Versión: v{backup_enc.version}")
    print(f"  - Encriptado: {backup_enc.encriptado}")
    print(f"  - Tamaño: {resultado_enc['tamanio_mb']} MB")
else:
    print(f"✗ Error al crear backup encriptado: {resultado_enc['mensaje']}")

# Resumen
print("\n" + "="*60)
print("RESUMEN")
print("="*60)
total_backups = Backup.objects.count()
ultima_version = Backup.objects.aggregate(models.Max('version'))['version__max'] or 0
backups_encriptados = Backup.objects.filter(encriptado=True).count()
backups_validados = Backup.objects.filter(validado=True).count()

print(f"Total de backups: {total_backups}")
print(f"Última versión: v{ultima_version}")
print(f"Backups encriptados: {backups_encriptados}")
print(f"Backups validados: {backups_validados}")

print("\n✓ Todas las pruebas completadas")
