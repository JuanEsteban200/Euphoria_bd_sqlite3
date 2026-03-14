import re
from django.core.exceptions import ValidationError
from django.core.files.images import get_image_dimensions
import os


# ─────────────────────────────────────────────
# Validadores para campos numéricos
# ─────────────────────────────────────────────

def validate_solo_digitos(value):
    """Solo dígitos (0-9), sin letras, sin 'e', sin caracteres especiales."""
    val = str(value).strip()
    if not val.isdigit():
        raise ValidationError(
            "Este campo solo acepta dígitos (0-9). No se permiten letras, "
            "la letra 'e', ni caracteres especiales."
        )


def validate_telefono(value):
    """Teléfono: solo dígitos, entre 7 y 15 caracteres."""
    val = str(value).strip()
    if not val.isdigit():
        raise ValidationError(
            "El teléfono solo debe contener dígitos (0-9). No se permiten "
            "letras, la letra 'e', ni caracteres especiales."
        )
    if len(val) < 7 or len(val) > 15:
        raise ValidationError("El teléfono debe tener entre 7 y 15 dígitos.")


def validate_documento(value):
    """Número de documento: solo dígitos, entre 5 y 20 caracteres."""
    val = str(value).strip()
    if not val.isdigit():
        raise ValidationError(
            "El número de documento solo debe contener dígitos (0-9). "
            "No se permiten letras, la letra 'e', ni caracteres especiales."
        )
    if len(val) < 5 or len(val) > 20:
        raise ValidationError("El número de documento debe tener entre 5 y 20 dígitos.")


def validate_numero_positivo(value):
    """Valida que el valor sea un número positivo (sin 'e' ni caracteres especiales)."""
    val = str(value).strip()
    if 'e' in val.lower():
        raise ValidationError("No se permite la letra 'e' en campos numéricos.")
    if not re.match(r'^\d+(\.\d+)?$', val):
        raise ValidationError(
            "Solo se permiten números positivos (sin letras ni caracteres especiales)."
        )
    try:
        from decimal import Decimal
        num = Decimal(val)
        if num < 0:
            raise ValidationError("El valor debe ser mayor o igual a 0.")
    except Exception:
        raise ValidationError("Ingrese un número válido.")


def validate_cantidad_entera(value):
    """Valida que la cantidad sea un entero >= 0 (sin 'e' ni letras)."""
    val = str(value).strip()
    if 'e' in val.lower():
        raise ValidationError("No se permite la letra 'e' en campos de cantidad.")
    if not val.isdigit():
        raise ValidationError(
            "La cantidad solo debe contener dígitos enteros (0-9). "
            "No se permiten letras ni caracteres especiales."
        )
    if int(val) < 0:
        raise ValidationError("La cantidad no puede ser negativa.")


# ─────────────────────────────────────────────
# Validadores para campos de texto / nombres
# ─────────────────────────────────────────────

def validate_solo_letras(value):
    """
    Solo letras (incluyendo tildes y ñ) y espacios.
    No se permiten números ni caracteres especiales.
    """
    val = str(value).strip()
    if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]+$', val):
        raise ValidationError(
            "Este campo solo acepta letras y espacios. "
            "No se permiten números ni caracteres especiales."
        )


def validate_nombre_completo(value):
    """
    Nombre completo: solo letras, tildes, ñ y espacios.
    Mínimo 2 palabras (nombre y apellido).
    """
    val = str(value).strip()
    if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]+$', val):
        raise ValidationError(
            "El nombre solo acepta letras y espacios. "
            "No se permiten números ni caracteres especiales."
        )
    palabras = [p for p in val.split() if p]
    if len(palabras) < 2:
        raise ValidationError("Ingrese nombre y apellido completos.")


def validate_sin_especiales(value):
    """
    Texto general: permite letras, números, espacios y guiones/puntos básicos.
    No permite caracteres especiales peligrosos: <, >, ", ', /, \\, ;, =, %, &, etc.
    """
    val = str(value).strip()
    if re.search(r'[<>"\'\/\\;=&%$#@!*\^`~|{}()\[\]]', val):
        raise ValidationError(
            "No se permiten caracteres especiales en este campo."
        )

def validate_image_file(file):
    """
    Valida que el archivo sea una imagen válida.
    Verifica la extensión y el tipo MIME.
    """
    # Extensiones permitidas
    valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']

    # Obtener la extensión del archivo
    ext = os.path.splitext(file.name)[1].lower()

    if not ext in valid_extensions:
        raise ValidationError(
            f'Tipo de archivo no permitido. Solo se permiten imágenes: '
            f'{", ".join(valid_extensions)}'
        )

    # Verificar que el archivo sea realmente una imagen válida
    try:
        # get_image_dimensions verifica que sea una imagen real
        width, height = get_image_dimensions(file)
        if width is None or height is None:
            raise ValidationError('El archivo no es una imagen válida.')
    except Exception:
        raise ValidationError('El archivo no es una imagen válida o está corrupto.')


def validate_image_size(file):
    """
    Valida que el tamaño del archivo no exceda 5MB.
    """
    # Tamaño máximo en bytes (5 MB = 5 * 1024 * 1024 bytes)
    max_size = 5 * 1024 * 1024  # 5 MB

    if file.size > max_size:
        # Convertir a MB para el mensaje
        max_size_mb = max_size / (1024 * 1024)
        actual_size_mb = file.size / (1024 * 1024)
        raise ValidationError(
            f'El tamaño de la imagen es demasiado grande ({actual_size_mb:.2f} MB). '
            f'El tamaño máximo permitido es {max_size_mb:.0f} MB.'
        )


def validate_image_dimensions(file):
    """
    Valida las dimensiones de la imagen.
    Mínimo: 100x100 px
    Máximo: 4000x4000 px
    """
    try:
        width, height = get_image_dimensions(file)

        # Dimensiones mínimas
        min_width, min_height = 100, 100
        if width < min_width or height < min_height:
            raise ValidationError(
                f'La imagen es demasiado pequeña ({width}x{height} px). '
                f'Las dimensiones mínimas son {min_width}x{min_height} px.'
            )

        # Dimensiones máximas
        max_width, max_height = 4000, 4000
        if width > max_width or height > max_height:
            raise ValidationError(
                f'La imagen es demasiado grande ({width}x{height} px). '
                f'Las dimensiones máximas son {max_width}x{max_height} px.'
            )
    except Exception as e:
        raise ValidationError(f'No se pudo validar las dimensiones de la imagen: {str(e)}')

