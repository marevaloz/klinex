from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Obtiene un item de un diccionario usando una clave"""
    return dictionary.get(key, [])

@register.filter
def status_color(status):
    """Devuelve el color Bootstrap para un estado de tarea"""
    colors = {
        'planned': 'secondary',
        'in_progress': 'primary',
        'completed': 'success',
        'cancelled': 'danger',
        'overdue': 'warning'
    }
    return colors.get(status, 'secondary')

@register.filter
def alert_icon(alert_type):
    """Devuelve el icono Bootstrap para un tipo de alerta"""
    icons = {
        'critical': 'exclamation-triangle-fill',
        'warning': 'clock-fill',
        'info': 'info-circle-fill',
        'success': 'check-circle-fill',
        'upcoming': 'clock',
        'overdue': 'x-circle-fill',
        'completed': 'check-circle-fill'
    }
    return icons.get(alert_type, 'bell')

@register.filter
def priority_color(priority):
    """Devuelve el color para una prioridad de tarea"""
    colors = {
        'low': '#28a745',
        'normal': '#007bff',
        'high': '#ffc107',
        'critical': '#dc3545'
    }
    return colors.get(priority, '#007bff')

@register.filter
def time_format(time_obj):
    """Formatea un objeto time para mostrar"""
    if time_obj:
        return time_obj.strftime('%H:%M')
    return '-'

@register.filter
def duration_format(minutes):
    """Convierte minutos a formato legible"""
    if not minutes:
        return '-'
    
    if minutes < 60:
        return f"{minutes} min"
    
    hours = minutes // 60
    remaining_minutes = minutes % 60
    
    if remaining_minutes == 0:
        return f"{hours}h"
    else:
        return f"{hours}h {remaining_minutes}min"

@register.filter
def task_type_icon(task_type_name):
    """Devuelve el icono para un tipo de tarea"""
    icons = {
        'Medicamento': 'capsule',
        'Alimentación': 'cup-straw',
        'Tratamiento': 'bandaid',
        'Observación': 'eye',
        'Ejercicio': 'activity',
        'Limpieza': 'droplet',
        'Revisión': 'search'
    }
    return icons.get(task_type_name, 'circle')

@register.simple_tag
def get_task_delay(task):
    """Calcula el retraso de una tarea"""
    if not task.completed_at or not task.scheduled_time:
        return None
    
    from datetime import datetime, timedelta
    
    # Combinar fecha y hora programada
    scheduled_datetime = datetime.combine(task.scheduled_date, task.scheduled_time)
    
    # Calcular diferencia en minutos
    delay = (task.completed_at - scheduled_datetime).total_seconds() / 60
    
    return int(delay)

@register.simple_tag
def get_time_remaining(task):
    """Calcula el tiempo restante para una tarea"""
    from datetime import datetime, timedelta
    
    now = datetime.now()
    scheduled_datetime = datetime.combine(task.scheduled_date, task.scheduled_time)
    
    if scheduled_datetime < now:
        # Tarea vencida
        overdue = now - scheduled_datetime
        if overdue.days > 0:
            return f"{overdue.days} días"
        elif overdue.seconds > 3600:
            hours = overdue.seconds // 3600
            return f"{hours} horas"
        else:
            minutes = overdue.seconds // 60
            return f"{minutes} minutos"
    else:
        # Tiempo restante
        remaining = scheduled_datetime - now
        if remaining.days > 0:
            return f"{remaining.days} días"
        elif remaining.seconds > 3600:
            hours = remaining.seconds // 3600
            return f"{hours} horas"
        else:
            minutes = remaining.seconds // 60
            return f"{minutes} minutos"

@register.filter
def multiply(value, arg):
    """Multiplica dos valores"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def role_color(role):
    """Devuelve el color Bootstrap para un rol"""
    colors = {
        'admin': 'danger',
        'veterinarian': 'primary',
        'technician': 'success',
        'receptionist': 'info'
    }
    return colors.get(role, 'secondary')

