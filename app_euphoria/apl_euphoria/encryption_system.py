"""
Sistema de encriptación seguro para respaldos usando AES-256
Contraseña interna: EuphoriaBackup2026!Secure#
"""

import os
import hashlib
import logging
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Protocol.KDF import PBKDF2

logger = logging.getLogger(__name__)

# CONTRASEÑA INTERNA PARA ENCRIPTACIÓN DE DESCARGAS
# Esta contraseña se usa automáticamente al descargar respaldos
INTERNAL_DOWNLOAD_PASSWORD = "EuphoriaBackup2026!Secure#"

# Salt fijo para la derivación de claves (debe ser fijo para poder desencriptar)
FIXED_SALT = b'Euphoria_Backup_Salt_2026_v1'

# Constantes de AES
AES_KEY_SIZE = 32  # 256 bits
AES_BLOCK_SIZE = 16  # 128 bits


class RespaldoEncryptionSystem:
    """Sistema de encriptación/desencriptación de respaldos usando AES-256-CBC"""

    @staticmethod
    def derive_key_from_password(password: str, salt: bytes = FIXED_SALT) -> bytes:
        """
        Deriva una clave de encriptación desde una contraseña usando PBKDF2

        Args:
            password: Contraseña en texto plano
            salt: Salt para la derivación (usa el salt fijo por defecto)

        Returns:
            bytes: Clave de 32 bytes para AES-256
        """
        key = PBKDF2(
            password=password.encode('utf-8'),
            salt=salt,
            dkLen=AES_KEY_SIZE,
            count=100000  # 100,000 iteraciones para seguridad
        )
        return key

    @staticmethod
    def pad_data(data: bytes) -> bytes:
        """
        Aplica padding PKCS7 a los datos

        Args:
            data: Datos a rellenar

        Returns:
            bytes: Datos con padding
        """
        padding_length = AES_BLOCK_SIZE - (len(data) % AES_BLOCK_SIZE)
        padding = bytes([padding_length] * padding_length)
        return data + padding

    @staticmethod
    def unpad_data(data: bytes) -> bytes:
        """
        Remueve padding PKCS7 de los datos

        Args:
            data: Datos con padding

        Returns:
            bytes: Datos sin padding
        """
        padding_length = data[-1]
        return data[:-padding_length]

    @staticmethod
    def encrypt_file(input_path: str, output_path: str, password: str = None) -> dict:
        """
        Encripta un archivo usando AES-256-CBC

        Args:
            input_path: Ruta del archivo a encriptar
            output_path: Ruta donde guardar el archivo encriptado
            password: Contraseña (usa la interna si no se proporciona)

        Returns:
            dict: {'exito': bool, 'mensaje': str, 'hash': str}
        """
        try:
            # Usar contraseña interna si no se proporciona
            if password is None:
                password = INTERNAL_DOWNLOAD_PASSWORD
                logger.info("Usando contraseña interna para encriptación AES-256")

            # Derivar clave desde la contraseña
            key = RespaldoEncryptionSystem.derive_key_from_password(password)

            # Leer archivo original
            with open(input_path, 'rb') as file:
                file_data = file.read()

            # Calcular hash del archivo original
            hash_original = hashlib.sha256(file_data).hexdigest()

            # Generar IV aleatorio (16 bytes)
            iv = get_random_bytes(AES_BLOCK_SIZE)

            # Aplicar padding a los datos
            padded_data = RespaldoEncryptionSystem.pad_data(file_data)

            # Crear cifrador AES en modo CBC
            cipher = AES.new(key, AES.MODE_CBC, iv)

            # Encriptar
            encrypted_data = cipher.encrypt(padded_data)

            # Guardar IV + datos encriptados
            with open(output_path, 'wb') as file:
                file.write(iv)  # Primeros 16 bytes: IV
                file.write(encrypted_data)  # Resto: datos encriptados

            logger.info(f"Archivo encriptado con AES-256-CBC: {input_path} -> {output_path}")
            logger.info(f"Hash SHA256 del original: {hash_original}")

            return {
                'exito': True,
                'mensaje': 'Archivo encriptado exitosamente con AES-256',
                'hash': hash_original,
                'size': len(iv) + len(encrypted_data)
            }

        except Exception as e:
            logger.exception(f"Error al encriptar archivo: {e}")
            return {
                'exito': False,
                'mensaje': f'Error al encriptar: {str(e)}',
                'hash': None
            }

    @staticmethod
    def decrypt_file(input_path: str, output_path: str, password: str) -> dict:
        """
        Desencripta un archivo usando AES-256-CBC

        Args:
            input_path: Ruta del archivo encriptado
            output_path: Ruta donde guardar el archivo desencriptado
            password: Contraseña para desencriptar

        Returns:
            dict: {'exito': bool, 'mensaje': str, 'hash': str}
        """
        try:
            # Derivar clave desde la contraseña
            key = RespaldoEncryptionSystem.derive_key_from_password(password)

            # Leer archivo encriptado
            with open(input_path, 'rb') as file:
                encrypted_file_data = file.read()

            # Extraer IV (primeros 16 bytes)
            iv = encrypted_file_data[:AES_BLOCK_SIZE]
            encrypted_data = encrypted_file_data[AES_BLOCK_SIZE:]

            # Validar que haya datos suficientes
            if len(encrypted_data) == 0:
                return {
                    'exito': False,
                    'mensaje': 'Archivo encriptado corrupto o vacío',
                    'hash': None
                }

            # Crear descifrador AES en modo CBC
            cipher = AES.new(key, AES.MODE_CBC, iv)

            # Desencriptar
            try:
                decrypted_padded_data = cipher.decrypt(encrypted_data)

                # Remover padding
                decrypted_data = RespaldoEncryptionSystem.unpad_data(decrypted_padded_data)

            except ValueError as padding_error:
                logger.error(f"Error al desencriptar (contraseña incorrecta?): {padding_error}")
                return {
                    'exito': False,
                    'mensaje': 'Contraseña incorrecta o archivo corrupto',
                    'hash': None
                }

            # Calcular hash del archivo desencriptado
            hash_desencriptado = hashlib.sha256(decrypted_data).hexdigest()

            # Guardar archivo desencriptado
            with open(output_path, 'wb') as file:
                file.write(decrypted_data)

            logger.info(f"Archivo desencriptado con AES-256-CBC: {input_path} -> {output_path}")
            logger.info(f"Hash SHA256 del desencriptado: {hash_desencriptado}")

            return {
                'exito': True,
                'mensaje': 'Archivo desencriptado exitosamente con AES-256',
                'hash': hash_desencriptado,
                'size': len(decrypted_data)
            }

        except FileNotFoundError:
            return {
                'exito': False,
                'mensaje': 'Archivo no encontrado',
                'hash': None
            }
        except Exception as e:
            logger.exception(f"Error al desencriptar archivo: {e}")
            return {
                'exito': False,
                'mensaje': f'Error al desencriptar: {str(e)}',
                'hash': None
            }

    @staticmethod
    def verify_password(password: str) -> bool:
        """
        Verifica si una contraseña coincide con la contraseña interna

        Args:
            password: Contraseña a verificar

        Returns:
            bool: True si coincide
        """
        return password == INTERNAL_DOWNLOAD_PASSWORD

    @staticmethod
    def get_password_hash() -> str:
        """
        Obtiene el hash SHA256 de la contraseña interna (para almacenamiento)

        Returns:
            str: Hash hexadecimal
        """
        return hashlib.sha256(INTERNAL_DOWNLOAD_PASSWORD.encode()).hexdigest()

    @staticmethod
    def generate_file_hash(file_path: str) -> str:
        """
        Genera hash SHA256 de un archivo

        Args:
            file_path: Ruta del archivo

        Returns:
            str: Hash hexadecimal
        """
        sha256_hash = hashlib.sha256()

        with open(file_path, "rb") as f:
            # Leer por bloques para archivos grandes
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)

        return sha256_hash.hexdigest()


def get_internal_password():
    """Obtiene la contraseña interna (para uso en el sistema)"""
    return INTERNAL_DOWNLOAD_PASSWORD


def validate_upload_password(password: str) -> bool:
    """
    Valida la contraseña al subir un respaldo

    Args:
        password: Contraseña proporcionada por el usuario

    Returns:
        bool: True si es correcta
    """
    return RespaldoEncryptionSystem.verify_password(password)


