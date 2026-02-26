from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Permite acceder a un diccionario por clave variable en los templates Django.

    Uso en template:
        {{ mi_dict|get_item:variable_clave }}

    Ejemplo real (lista_compras.html):
        {{ productos_json_por_compra|get_item:pc.id_compra|default:'[]' }}
    """
    if dictionary is None:
        return None
    return dictionary.get(key)