from django.core.exceptions import ValidationError
from django.core.files.images import get_image_dimensions
import os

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

