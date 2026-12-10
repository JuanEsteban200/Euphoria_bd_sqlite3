"""
Utilidades para el manejo seguro de imágenes de productos
"""
import os
import uuid
import base64
from django.core.signing import Signer, BadSignature
from django.utils import timezone
from datetime import timedelta
from pathlib import Path


def generate_secure_filename(instance, filename):
    """
    Genera un nombre de archivo único y genérico para las imágenes de productos.
    No expone el nombre original del archivo.

    Args:
        instance: Instancia del modelo (Producto)
        filename: Nombre original del archivo

    Returns:
        str: Ruta relativa para guardar el archivo (ej: 'productos/IMG_abc123def456.jpg')
    """
    # Obtener la extensión del archivo original
    ext = Path(filename).suffix.lower()

    # Si no tiene extensión o no es válida, usar .jpg por defecto
    if not ext or ext not in ['.jpg', '.jpeg', '.png', '.webp', '.gif']:
        ext = '.jpg'

    # Generar un UUID único
    unique_id = uuid.uuid4().hex[:12]  # Tomamos solo 12 caracteres del UUID

    # Crear un nombre genérico con formato IMG_XXXXXXXXXXXX
    new_filename = f"IMG_{unique_id}{ext}"

    # Retornar la ruta completa
    return os.path.join('productos', new_filename)


def generate_image_token(image_path, expiry_hours=24):
    """
    Genera un token firmado para acceder a una imagen de forma segura.
    El token expira después de las horas especificadas.

    Args:
        image_path: Ruta de la imagen (ej: 'productos/IMG_abc123.jpg')
        expiry_hours: Horas de validez del token (por defecto 24)

    Returns:
        str: Token firmado y codificado en base64 URL-safe
    """
    signer = Signer()

    # Crear el timestamp de expiración
    expiry = (timezone.now() + timedelta(hours=expiry_hours)).timestamp()

    # Crear el payload: ruta|timestamp_expiracion
    payload = f"{image_path}|{expiry}"

    # Firmar el payload
    signed_payload = signer.sign(payload)

    # Codificar en base64 URL-safe
    token = base64.urlsafe_b64encode(signed_payload.encode()).decode()

    return token


def verify_image_token(token):
    """
    Verifica un token de imagen y devuelve la ruta si es válido.

    Args:
        token: Token firmado y codificado en base64

    Returns:
        str: Ruta de la imagen si el token es válido
        None: Si el token es inválido o ha expirado
    """
    signer = Signer()

    try:
        # Decodificar desde base64 URL-safe
        signed_payload = base64.urlsafe_b64decode(token.encode()).decode()

        # Verificar la firma
        payload = signer.unsign(signed_payload)

        # Separar la ruta y el timestamp
        parts = payload.split('|')
        if len(parts) != 2:
            return None

        image_path, expiry_str = parts

        # Verificar si el token ha expirado
        expiry = float(expiry_str)
        if timezone.now().timestamp() > expiry:
            return None  # Token expirado

        return image_path

    except (BadSignature, ValueError, AttributeError, Exception):
        return None


def get_secure_image_url(image_field, request=None, expiry_hours=24):
    """
    Obtiene una URL segura para acceder a una imagen.

    Args:
        image_field: Campo ImageField del modelo
        request: Objeto request (opcional, para construir URL absoluta)
        expiry_hours: Tiempo de validez del token de imagen en horas

    Returns:
        str: URL segura para acceder a la imagen
        None: Si no hay imagen
    """
    if not image_field:
        return None

    # Generar token para la imagen
    token = generate_image_token(image_field.name, expiry_hours=expiry_hours)

    # Construir la URL
    from django.urls import reverse
    url = reverse('secure_image', kwargs={'token': token})

    # Si se proporciona request, construir URL absoluta
    if request:
        return request.build_absolute_uri(url)

    return url


def clean_old_image(image_field):
    """
    Elimina la imagen antigua del sistema de archivos cuando se reemplaza.

    Args:
        image_field: Campo ImageField del modelo
    """
    if image_field:
        try:
            # Verificar si el archivo existe
            if os.path.isfile(image_field.path):
                os.remove(image_field.path)
        except Exception as e:
            # Ignorar errores (archivo no existe, sin permisos, etc.)
            pass
