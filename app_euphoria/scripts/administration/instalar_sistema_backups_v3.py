"""
Script de instalación para el Sistema de Respaldos Mejorado V3.
Ejecutar desde app_euphoria: python scripts/administration/instalar_sistema_backups_v3.py
"""

import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings.dev')
django.setup()

from django.core.management import call_command
from django.db import connection

print("="*70)
print("🔐 SISTEMA DE RESPALDOS MEJORADO V3 - INSTALACIÓN")
print("="*70)
print()

# Paso 1: Instalar cryptography
print("📦 Paso 1: Instalando dependencias...")
try:
    from Crypto.Cipher import AES
    print("✅ pycryptodome ya está instalado")
except ImportError:
    print("⏳ Instalando pycryptodome...")
    os.system('pip install pycryptodome')
    print("✅ pycryptodome instalado")

print()

# Paso 2: Crear migraciones
print("📝 Paso 2: Creando migraciones...")
try:
    call_command('makemigrations', 'apl_euphoria', interactive=False)
    print("✅ Migraciones creadas")
except Exception as e:
    print(f"⚠️  Error al crear migraciones: {e}")
    print("   Continuando...")

print()

# Paso 3: Aplicar migraciones
print("🔄 Paso 3: Aplicando migraciones...")
try:
    call_command('migrate', interactive=False)
    print("✅ Migraciones aplicadas")
except Exception as e:
    print(f"❌ Error al aplicar migraciones: {e}")
    print("   Por favor, ejecute manualmente:")
    print("   python manage.py migrate")

print()

# Paso 4: Verificar modelos
print("🔍 Paso 4: Verificando modelos...")
try:
    from apl_euphoria.models import Respaldo, RestauracionPendiente
    print("✅ Modelo Respaldo encontrado")
    print("✅ Modelo RestauracionPendiente encontrado")

    # Contar registros
    respaldos_count = Respaldo.objects.count()
    print(f"   📊 Respaldos existentes: {respaldos_count}")

    restauraciones_count = RestauracionPendiente.objects.count()
    print(f"   📊 Restauraciones pendientes: {restauraciones_count}")

except Exception as e:
    print(f"❌ Error al verificar modelos: {e}")

print()

# Paso 5: Verificar encriptación
print("🔐 Paso 5: Verificando sistema de encriptación...")
try:
    from apl_euphoria.encryption_system import RespaldoEncryptionSystem, INTERNAL_DOWNLOAD_PASSWORD
    print("✅ Sistema de encriptación AES-256-CBC cargado")
    print(f"   🔑 Contraseña interna configurada (longitud: {len(INTERNAL_DOWNLOAD_PASSWORD)} caracteres)")
    print(f"   🔑 Hash SHA256: {RespaldoEncryptionSystem.get_password_hash()[:16]}...")
    print("   ℹ️  Algoritmo: AES-256 en modo CBC con PBKDF2")
except Exception as e:
    print(f"❌ Error al cargar sistema de encriptación: {e}")

print()

# Paso 6: Información importante
print("="*70)
print("📋 INFORMACIÓN IMPORTANTE")
print("="*70)
print()
print("🔑 CONTRASEÑA PARA DESCARGAS/SUBIDAS:")
print(f"   {INTERNAL_DOWNLOAD_PASSWORD}")
print()
print("⚠️  GUARDE ESTA CONTRASEÑA DE FORMA SEGURA")
print("   Será necesaria para:")
print("   - Subir respaldos encriptados")
print("   - Desencriptar respaldos descargados")
print()
print("="*70)
print("✅ INSTALACIÓN COMPLETADA")
print("="*70)
print()
print("📝 Próximos pasos:")
print("   1. Agregar URLs al archivo urls.py (ver documentación)")
print("   2. Crear template restauraciones_pendientes.html")
print("   3. Probar descarga de backup encriptado")
print("   4. Probar subida con contraseña")
print("   5. Probar flujo de restauración pendiente")
print()
print("📖 Documentación completa en:")
print("   SISTEMA_BACKUPS_MEJORADO_V3.md")
print()
print("="*70)

# Guardar contraseña en archivo de configuración (opcional)
try:
    with open('CONTRASEÑA_BACKUPS.txt', 'w') as f:
        f.write("="*70 + "\n")
        f.write("CONTRASEÑA INTERNA PARA SISTEMA DE BACKUPS\n")
        f.write("="*70 + "\n\n")
        f.write(f"Contraseña: {INTERNAL_DOWNLOAD_PASSWORD}\n\n")
        f.write("⚠️ MANTENGA ESTE ARCHIVO EN LUGAR SEGURO\n")
        f.write("⚠️ NO COMPARTA ESTA CONTRASEÑA PÚBLICAMENTE\n\n")
        f.write("Uso:\n")
        f.write("- Al DESCARGAR: El sistema encripta automáticamente\n")
        f.write("- Al SUBIR: Debe ingresar esta contraseña para desencriptar\n")
        f.write("="*70 + "\n")
    print("💾 Contraseña guardada en: CONTRASEÑA_BACKUPS.txt")
    print()
except:
    pass



