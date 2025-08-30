from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """
    Filtro personalizado para acceder a elementos de diccionario en templates
    """
    if isinstance(dictionary, dict):
        return dictionary.get(key, {})
    return {}

@register.filter
def get_drugs(events_by_hour, hour):
    """
    Obtiene los eventos de fármacos para una hora específica
    """
    if isinstance(events_by_hour, dict) and hour in events_by_hour:
        return events_by_hour[hour].get('drugs', [])
    return []

@register.filter
def get_parameters(events_by_hour, hour):
    """
    Obtiene los eventos de parámetros para una hora específica
    """
    if isinstance(events_by_hour, dict) and hour in events_by_hour:
        return events_by_hour[hour].get('parameters', [])
    return []

@register.filter
def get_notes(events_by_hour, hour):
    """
    Obtiene los eventos de notas para una hora específica
    """
    if isinstance(events_by_hour, dict) and hour in events_by_hour:
        return events_by_hour[hour].get('notes', [])
    return []

