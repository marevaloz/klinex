from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import json

from .models_evolution import HourlyEvent, HospitalizationAttention


@login_required
@require_http_methods(["GET"])
def get_event_detail(request, event_id):
    """
    API para obtener los detalles de un evento específico
    """
    try:
        event = get_object_or_404(HourlyEvent, id=event_id)
        attention = event.evolution_sheet.attention
        
        # Verificar permisos
        if not (attention.veterinarian == request.user or attention.technician == request.user or request.user.is_superuser):
            return JsonResponse({'success': False, 'error': 'Sin permisos para esta atención'})
        
        event_data = {
            'id': event.id,
            'hour': event.hour,
            'event_type': event.event_type,
            'event_type_display': event.get_event_type_display(),
            'execution_date_time': event.execution_date_time.isoformat(),
            'notes': event.notes,
            'assigned_by': event.assigned_by.get_full_name() if event.assigned_by else None,
            'assigned_to': event.assigned_to.get_full_name() if event.assigned_to else None,
            'technician_registered': event.technician_registered.get_full_name() if event.technician_registered else None,
        }
        
        # Agregar campos específicos según el tipo
        if event.event_type == 'F':
            event_data.update({
                'drug_procedure_name': event.drug_procedure_name,
                'dose': event.dose,
                'ml': event.ml,
                'via': event.via,
                'rhythm': event.rhythm,
                'days': event.days,
            })
        elif event.event_type == 'P':
            event_data.update({
                'parameter_name': event.parameter_name,
                'value': event.value,
            })
        
        return JsonResponse({'success': True, 'event': event_data})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@csrf_exempt
@require_http_methods(["PUT", "POST"])
def update_event(request, event_id):
    """
    API para actualizar un evento existente
    """
    try:
        event = get_object_or_404(HourlyEvent, id=event_id)
        attention = event.evolution_sheet.attention
        
        # Verificar permisos
        if not (attention.veterinarian == request.user or attention.technician == request.user or request.user.is_superuser):
            return JsonResponse({'success': False, 'error': 'Sin permisos para esta atención'})
        
        data = json.loads(request.body)
        
        # Actualizar campos básicos
        if 'execution_date_time' in data:
            from datetime import datetime
            event.execution_date_time = datetime.fromisoformat(data['execution_date_time'].replace('Z', '+00:00'))
        
        if 'notes' in data:
            event.notes = data.get('notes', '')
        
        # Actualizar campos específicos según el tipo
        if event.event_type == 'F':
            event.drug_procedure_name = data.get('drug_procedure_name', '')
            event.dose = data.get('dose', '')
            event.ml = data.get('ml', '')
            event.via = data.get('via', '')
            event.rhythm = data.get('rhythm', '')
            event.days = data.get('days', '')
        elif event.event_type == 'P':
            event.parameter_name = data.get('parameter_name', '')
            event.value = data.get('value', '')
        
        # Si es un técnico actualizando, marcar como registrado por él
        if request.user.role == 'technician':
            event.technician_registered = request.user
        
        event.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Evento actualizado exitosamente'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Datos JSON inválidos'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@csrf_exempt
@require_http_methods(["DELETE"])
def delete_event(request, event_id):
    """
    API para eliminar un evento
    """
    try:
        event = get_object_or_404(HourlyEvent, id=event_id)
        attention = event.evolution_sheet.attention
        
        # Verificar permisos
        if not (attention.veterinarian == request.user or attention.technician == request.user or request.user.is_superuser):
            return JsonResponse({'success': False, 'error': 'Sin permisos para esta atención'})
        
        event.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Evento eliminado exitosamente'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

