"""
Template tags para el manejo seguro de imágenes de productos
"""
from django import template
from django.urls import reverse
from apl_euphoria.image_utils import generate_image_token

register = template.Library()


@register.simple_tag
def secure_image_url(image_field):
    """
    Retorna la URL segura de la imagen con token de larga duración.
    """
    if not image_field or not image_field.name:
        return ''

    try:
        from apl_euphoria.image_utils import generate_image_token
        from django.urls import reverse
        # Aumentar expiración a 720 horas (30 días) para evitar
        # que el token expire mientras la página está en uso
        token = generate_image_token(image_field.name, expiry_hours=720)
        return reverse('apl_euphoria:secure_image', kwargs={'token': token})
    except Exception:
        try:
            return image_field.url
        except Exception:
            return ''


@register.filter
def has_image(image_field):
    """
    Verifica si un campo de imagen tiene un archivo asociado.

    Uso en templates:
        {% if producto.imagen|has_image %}
            <img src="{% secure_image_url producto.imagen %}" alt="Imagen">
        {% endif %}

    Args:
        image_field: Campo ImageField del modelo

    Returns:
        bool: True si hay imagen, False en caso contrario
    """
    return bool(image_field and image_field.name)


@register.simple_tag
def get_image_name(image_field):
    """
    Obtiene solo el nombre del archivo de imagen (sin la ruta completa).

    Uso en templates:
        {% load image_tags %}
        Archivo: {% get_image_name producto.imagen %}

    Args:
        image_field: Campo ImageField del modelo

    Returns:
        str: Nombre del archivo (ej: "IMG_abc123.jpg")
        str: String vacío si no hay imagen
    """
    if not image_field:
        return ''

    try:
        import os
        return os.path.basename(image_field.name)
    except Exception:
        return ''
