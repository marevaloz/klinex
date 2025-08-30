from django import template

register = template.Library()

@register.filter
def lookup(dictionary, key):
    """
    Permite acceder a valores de diccionario usando una clave dinámica en templates
    Uso: {{ dict|lookup:key }}
    """
    if isinstance(dictionary, dict):
        return dictionary.get(key, [])
    return []

