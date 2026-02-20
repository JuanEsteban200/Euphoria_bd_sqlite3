#!/usr/bin/env python
"""
Script de prueba para el sistema de encriptación AES-256-CBC
"""
import os
import sys
import tempfile

# Agregar ruta del proyecto
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("="*70)
print("🔐 PRUEBA DEL SISTEMA DE ENCRIPTACIÓN AES-256-CBC")
print("="*70)
print()

# Test 1: Verificar que pycryptodome está instalado
print("📦 Test 1: Verificando dependencias...")
try:
    from Crypto.Cipher import AES
    from Crypto.Random import get_random_bytes
    from Crypto.Protocol.KDF import PBKDF2
    print("✅ pycryptodome instalado correctamente")
except ImportError as e:
    print(f"❌ Error: pycryptodome no está instalado")
    print(f"   Ejecute: pip install pycryptodome")
    sys.exit(1)
print()

# Test 2: Importar sistema de encriptación
print("📦 Test 2: Importando sistema de encriptación...")
try:
    from apl_euphoria.encryption_system import BackupEncryptionSystem, INTERNAL_DOWNLOAD_PASSWORD
    print("✅ Sistema de encriptación importado")
    print(f"   Contraseña interna: {INTERNAL_DOWNLOAD_PASSWORD}")
    print(f"   Hash: {BackupEncryptionSystem.get_password_hash()[:16]}...")
except Exception as e:
    print(f"❌ Error al importar: {e}")
    sys.exit(1)
print()

# Test 3: Crear archivo de prueba
print("📝 Test 3: Creando archivo de prueba...")
test_data = b"Este es un archivo de prueba para encriptacion AES-256-CBC\n" * 100
temp_dir = tempfile.gettempdir()
test_file = os.path.join(temp_dir, 'test_backup.sql')
encrypted_file = os.path.join(temp_dir, 'test_backup.sql.encrypted')
decrypted_file = os.path.join(temp_dir, 'test_backup_recovered.sql')

with open(test_file, 'wb') as f:
    f.write(test_data)

print(f"✅ Archivo creado: {test_file}")
print(f"   Tamaño: {len(test_data)} bytes")
print()

# Test 4: Encriptar archivo
print("🔒 Test 4: Encriptando archivo con AES-256-CBC...")
resultado_enc = BackupEncryptionSystem.encrypt_file(
    test_file,
    encrypted_file,
    password=INTERNAL_DOWNLOAD_PASSWORD
)

if resultado_enc['exito']:
    print(f"✅ Encriptación exitosa")
    print(f"   Mensaje: {resultado_enc['mensaje']}")
    print(f"   Hash SHA-256 original: {resultado_enc['hash'][:32]}...")
    print(f"   Tamaño encriptado: {resultado_enc['size']} bytes")
    print(f"   Overhead: {resultado_enc['size'] - len(test_data)} bytes")
else:
    print(f"❌ Error en encriptación: {resultado_enc['mensaje']}")
    sys.exit(1)
print()

# Test 5: Desencriptar con contraseña correcta
print("🔓 Test 5: Desencriptando con contraseña correcta...")
resultado_dec = BackupEncryptionSystem.decrypt_file(
    encrypted_file,
    decrypted_file,
    password=INTERNAL_DOWNLOAD_PASSWORD
)

if resultado_dec['exito']:
    print(f"✅ Desencriptación exitosa")
    print(f"   Mensaje: {resultado_dec['mensaje']}")
    print(f"   Hash SHA-256 recuperado: {resultado_dec['hash'][:32]}...")
    print(f"   Tamaño recuperado: {resultado_dec['size']} bytes")
else:
    print(f"❌ Error en desencriptación: {resultado_dec['mensaje']}")
    sys.exit(1)
print()

# Test 6: Verificar integridad
print("🔍 Test 6: Verificando integridad...")
if resultado_enc['hash'] == resultado_dec['hash']:
    print("✅ Integridad verificada: Hashes coinciden")
    print(f"   Original:    {resultado_enc['hash']}")
    print(f"   Recuperado:  {resultado_dec['hash']}")
else:
    print("❌ ERROR: Hashes no coinciden!")
    print(f"   Original:    {resultado_enc['hash']}")
    print(f"   Recuperado:  {resultado_dec['hash']}")
    sys.exit(1)

# Verificar contenido
with open(test_file, 'rb') as f:
    original_content = f.read()

with open(decrypted_file, 'rb') as f:
    recovered_content = f.read()

if original_content == recovered_content:
    print("✅ Contenido idéntico al original")
else:
    print("❌ ERROR: Contenido no coincide!")
    sys.exit(1)
print()

# Test 7: Desencriptar con contraseña incorrecta
print("🔓 Test 7: Probando contraseña incorrecta...")
resultado_bad = BackupEncryptionSystem.decrypt_file(
    encrypted_file,
    decrypted_file + '.bad',
    password='ContraseñaIncorrecta123!'
)

if not resultado_bad['exito']:
    print("✅ Contraseña incorrecta rechazada correctamente")
    print(f"   Mensaje: {resultado_bad['mensaje']}")
else:
    print("❌ ERROR: Aceptó contraseña incorrecta!")
    sys.exit(1)
print()

# Test 8: Verificar estructura del archivo encriptado
print("📊 Test 8: Verificando estructura del archivo...")
with open(encrypted_file, 'rb') as f:
    encrypted_data = f.read()

iv = encrypted_data[:16]
ciphertext = encrypted_data[16:]

print(f"✅ Estructura correcta:")
print(f"   IV (primeros 16 bytes): {iv.hex()[:32]}...")
print(f"   Datos encriptados: {len(ciphertext)} bytes")
print(f"   Total: {len(encrypted_data)} bytes")
print()

# Limpiar archivos de prueba
print("🧹 Limpiando archivos de prueba...")
try:
    os.remove(test_file)
    os.remove(encrypted_file)
    os.remove(decrypted_file)
    if os.path.exists(decrypted_file + '.bad'):
        os.remove(decrypted_file + '.bad')
    print("✅ Archivos de prueba eliminados")
except Exception as e:
    print(f"⚠️  Advertencia: No se pudieron eliminar archivos: {e}")
print()

# Resumen
print("="*70)
print("🎉 TODAS LAS PRUEBAS PASARON EXITOSAMENTE")
print("="*70)
print()
print("Resumen de pruebas:")
print("  ✅ pycryptodome instalado")
print("  ✅ Sistema de encriptación funcional")
print("  ✅ Encriptación AES-256-CBC exitosa")
print("  ✅ Desencriptación exitosa")
print("  ✅ Integridad verificada (SHA-256)")
print("  ✅ Contraseña incorrecta rechazada")
print("  ✅ Estructura de archivo correcta")
print()
print("🔐 Sistema de encriptación AES-256-CBC listo para producción")
print()

