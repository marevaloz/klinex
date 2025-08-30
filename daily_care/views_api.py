from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Q, Count
from datetime import datetime, timedelta
import json

from .models import DailyTask, TaskType, TaskTemplate
from clients_pets.models import Pet
from accounts.models import User


@login_required
def tasks_api(request):
    """API para obtener tareas para el calendario"""
    start_str = request.GET.get('start')
    end_str = request.GET.get('end')
    pet_id = request.GET.get('pet')
    veterinarian_id = request.GET.get('veterinarian')
    status_filter = request.GET.get('status', 'all')
    priority_filter = request.GET.get('priority', 'all')
    
    try:
        start_date = datetime.fromisoformat(start_str.replace('Z', '+00:00')).date()
        end_date = datetime.fromisoformat(end_str.replace('Z', '+00:00')).date()
    except (ValueError, AttributeError):
        return JsonResponse({'error': 'Fechas inválidas'}, status=400)
    
    # Consulta base
    tasks_query = DailyTask.objects.select_related(
        'pet', 'task_type', 'assigned_to', 'assigned_by'
    ).filter(
        scheduled_date__gte=start_date,
        scheduled_date__lte=end_date
    )
    
    # Aplicar filtros
    if pet_id:
        tasks_query = tasks_query.filter(pet_id=pet_id)
    
    if veterinarian_id:
        tasks_query = tasks_query.filter(assigned_to_id=veterinarian_id)
    
    if status_filter != 'all':
        if status_filter == 'overdue':
            today = timezone.now().date()
            now = timezone.now().time()
            tasks_query = tasks_query.filter(
                Q(scheduled_date__lt=today) |
                Q(scheduled_date=today, scheduled_time__lt=now),
                status__in=['planned', 'in_progress']
            )
        else:
            tasks_query = tasks_query.filter(status=status_filter)
    
    if priority_filter != 'all':
        tasks_query = tasks_query.filter(priority=priority_filter)
    
    # Convertir a formato para FullCalendar
    tasks_data = []
    for task in tasks_query:
        # Calcular hora de fin
        end_time = None
        if task.estimated_duration:
            start_datetime = datetime.combine(task.scheduled_date, task.scheduled_time)
            end_datetime = start_datetime + timedelta(minutes=task.estimated_duration)
            end_time = end_datetime.time().strftime('%H:%M:%S')
        
        # Determinar si está vencida
        is_overdue = False
        if task.status in ['planned', 'in_progress']:
            now = timezone.now()
            task_datetime = datetime.combine(task.scheduled_date, task.scheduled_time)
            task_datetime = timezone.make_aware(task_datetime)
            is_overdue = task_datetime < now
        
        tasks_data.append({
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'scheduled_date': task.scheduled_date.isoformat(),
            'scheduled_time': task.scheduled_time.strftime('%H:%M:%S'),
            'end_time': end_time,
            'status': task.status,
            'priority': task.priority,
            'is_critical': task.is_critical,
            'is_overdue': is_overdue,
            'pet_id': task.pet.id,
            'pet_name': task.pet.name,
            'pet_species': task.pet.species,
            'task_type_id': task.task_type.id,
            'task_type_name': task.task_type.name,
            'task_type_color': task.task_type.color,
            'task_type_icon': task.task_type.icon,
            'assigned_to_id': task.assigned_to.id if task.assigned_to else None,
            'assigned_to_name': task.assigned_to.get_full_name() if task.assigned_to else None,
            'assigned_by_id': task.assigned_by.id if task.assigned_by else None,
            'assigned_by_name': task.assigned_by.get_full_name() if task.assigned_by else None,
            'estimated_duration': task.estimated_duration,
            'created_at': task.created_at.isoformat(),
            'updated_at': task.updated_at.isoformat(),
        })
    
    # Calcular estadísticas
    today = timezone.now().date()
    stats = {
        'today_tasks': DailyTask.objects.filter(scheduled_date=today).count(),
        'overdue_tasks': DailyTask.objects.filter(
            scheduled_date__lt=today,
            status__in=['planned', 'in_progress']
        ).count(),
        'completed_tasks': DailyTask.objects.filter(
            scheduled_date=today,
            status='completed'
        ).count(),
        'total_tasks': tasks_query.count(),
    }
    
    return JsonResponse({
        'tasks': tasks_data,
        'stats': stats
    })


@login_required
def pet_tasks_api(request, pet_id, date_str):
    """API para obtener tareas de una mascota en una fecha específica"""
    try:
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        pet = Pet.objects.get(id=pet_id)
    except (ValueError, Pet.DoesNotExist):
        return JsonResponse({'error': 'Mascota o fecha inválida'}, status=400)
    
    tasks = DailyTask.objects.filter(
        pet=pet,
        scheduled_date=target_date
    ).select_related('task_type', 'assigned_to').order_by('scheduled_time')
    
    tasks_data = []
    for task in tasks:
        tasks_data.append({
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'scheduled_time': task.scheduled_time.strftime('%H:%M'),
            'status': task.status,
            'priority': task.priority,
            'is_critical': task.is_critical,
            'task_type': {
                'name': task.task_type.name,
                'color': task.task_type.color,
                'icon': task.task_type.icon,
            },
            'assigned_to': task.assigned_to.get_full_name() if task.assigned_to else None,
        })
    
    return JsonResponse({'tasks': tasks_data})


@login_required
@require_http_methods(["POST"])
def update_task_position_api(request, task_id):
    """API para actualizar la posición de una tarea (drag & drop)"""
    try:
        task = DailyTask.objects.get(id=task_id)
        data = json.loads(request.body)
        
        new_date = datetime.fromisoformat(data['date']).date()
        new_time = datetime.fromisoformat(data['time']).time()
        
        # Verificar permisos
        if not (request.user.role in ['admin', 'veterinarian'] or task.assigned_by == request.user):
            return JsonResponse({'error': 'Sin permisos'}, status=403)
        
        # Actualizar tarea
        task.scheduled_date = new_date
        task.scheduled_time = new_time
        task.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Tarea reprogramada exitosamente'
        })
        
    except DailyTask.DoesNotExist:
        return JsonResponse({'error': 'Tarea no encontrada'}, status=404)
    except (ValueError, KeyError) as e:
        return JsonResponse({'error': 'Datos inválidos'}, status=400)


@login_required
@require_http_methods(["POST"])
def create_task_from_template_api(request):
    """API para crear tarea desde plantilla"""
    try:
        data = json.loads(request.body)
        template_id = data.get('template_id')
        pet_id = data.get('pet_id')
        scheduled_date = datetime.fromisoformat(data['scheduled_date']).date()
        scheduled_time = datetime.fromisoformat(data['scheduled_time']).time()
        
        template = TaskTemplate.objects.get(id=template_id)
        pet = Pet.objects.get(id=pet_id)
        
        # Crear tarea
        task = DailyTask.objects.create(
            pet=pet,
            task_type=template.task_type,
            template=template,
            title=template.name,
            description=template.description,
            instructions=template.instructions,
            scheduled_date=scheduled_date,
            scheduled_time=scheduled_time,
            assigned_by=request.user,
            estimated_duration=template.estimated_duration,
            priority='normal'
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Tarea creada desde plantilla',
            'task_id': task.id
        })
        
    except (TaskTemplate.DoesNotExist, Pet.DoesNotExist):
        return JsonResponse({'error': 'Plantilla o mascota no encontrada'}, status=404)
    except (ValueError, KeyError) as e:
        return JsonResponse({'error': 'Datos inválidos'}, status=400)


@login_required
def task_types_api(request):
    """API para obtener tipos de tareas"""
    task_types = TaskType.objects.filter(is_active=True).order_by('order', 'name')
    
    data = []
    for task_type in task_types:
        data.append({
            'id': task_type.id,
            'name': task_type.name,
            'description': task_type.description,
            'color': task_type.color,
            'icon': task_type.icon,
            'estimated_duration': task_type.estimated_duration,
        })
    
    return JsonResponse({'task_types': data})


@login_required
def task_templates_api(request):
    """API para obtener plantillas de tareas"""
    templates = TaskTemplate.objects.filter(is_active=True).select_related('task_type').order_by('task_type__name', 'name')
    
    data = []
    for template in templates:
        data.append({
            'id': template.id,
            'name': template.name,
            'description': template.description,
            'instructions': template.instructions,
            'estimated_duration': template.estimated_duration,
            'task_type': {
                'id': template.task_type.id,
                'name': template.task_type.name,
                'color': template.task_type.color,
                'icon': template.task_type.icon,
            }
        })
    
    return JsonResponse({'templates': data})


@login_required
def pets_api(request):
    """API para obtener mascotas"""
    pets = Pet.objects.filter(is_active=True).order_by('name')
    
    data = []
    for pet in pets:
        data.append({
            'id': pet.id,
            'name': pet.name,
            'species': pet.species,
            'breed': pet.breed,
            'age': pet.age,
            'owner_name': pet.primary_owner.get_full_name() if pet.primary_owner else None,
        })
    
    return JsonResponse({'pets': data})


@login_required
def veterinarians_api(request):
    """API para obtener veterinarios"""
    veterinarians = User.objects.filter(
        is_active=True,
        role__in=['veterinarian', 'admin']
    ).order_by('first_name', 'last_name')
    
    data = []
    for vet in veterinarians:
        data.append({
            'id': vet.id,
            'name': vet.get_full_name(),
            'email': vet.email,
            'role': vet.role,
            'specialties': getattr(vet, 'specialties', ''),
        })
    
    return JsonResponse({'veterinarians': data})


@login_required
def dashboard_stats_api(request):
    """API para estadísticas del dashboard"""
    today = timezone.now().date()
    
    # Tareas de hoy
    today_tasks = DailyTask.objects.filter(scheduled_date=today)
    
    # Tareas vencidas
    overdue_tasks = DailyTask.objects.filter(
        scheduled_date__lt=today,
        status__in=['planned', 'in_progress']
    )
    
    # Tareas por estado
    status_counts = DailyTask.objects.filter(
        scheduled_date=today
    ).values('status').annotate(count=Count('id'))
    
    # Tareas por prioridad
    priority_counts = DailyTask.objects.filter(
        scheduled_date=today
    ).values('priority').annotate(count=Count('id'))
    
    # Tareas por veterinario
    vet_counts = DailyTask.objects.filter(
        scheduled_date=today
    ).values('assigned_to__first_name', 'assigned_to__last_name').annotate(count=Count('id'))
    
    stats = {
        'today_total': today_tasks.count(),
        'today_completed': today_tasks.filter(status='completed').count(),
        'today_in_progress': today_tasks.filter(status='in_progress').count(),
        'today_planned': today_tasks.filter(status='planned').count(),
        'overdue_total': overdue_tasks.count(),
        'status_distribution': {item['status']: item['count'] for item in status_counts},
        'priority_distribution': {item['priority']: item['count'] for item in priority_counts},
        'veterinarian_workload': [
            {
                'name': f"{item['assigned_to__first_name']} {item['assigned_to__last_name']}",
                'count': item['count']
            }
            for item in vet_counts if item['assigned_to__first_name']
        ]
    }
    
    return JsonResponse(stats)


@login_required
@require_http_methods(["DELETE"])
def delete_task_api(request, task_id):
    """API para eliminar una tarea"""
    try:
        task = DailyTask.objects.get(id=task_id)
        
        # Verificar permisos
        if not (request.user.role in ['admin', 'veterinarian'] or task.assigned_by == request.user):
            return JsonResponse({'error': 'Sin permisos'}, status=403)
        
        # No permitir eliminar tareas completadas
        if task.status == 'completed':
            return JsonResponse({'error': 'No se puede eliminar una tarea completada'}, status=400)
        
        task.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Tarea eliminada exitosamente'
        })
        
    except DailyTask.DoesNotExist:
        return JsonResponse({'error': 'Tarea no encontrada'}, status=404)


@login_required
def calendar_events_api(request):
    """API compatible con FullCalendar para eventos"""
    start_str = request.GET.get('start')
    end_str = request.GET.get('end')
    
    try:
        start_date = datetime.fromisoformat(start_str.replace('Z', '+00:00')).date()
        end_date = datetime.fromisoformat(end_str.replace('Z', '+00:00')).date()
    except (ValueError, AttributeError):
        return JsonResponse({'error': 'Fechas inválidas'}, status=400)
    
    tasks = DailyTask.objects.filter(
        scheduled_date__gte=start_date,
        scheduled_date__lte=end_date
    ).select_related('pet', 'task_type', 'assigned_to')
    
    events = []
    for task in tasks:
        # Calcular hora de fin
        start_datetime = datetime.combine(task.scheduled_date, task.scheduled_time)
        if task.estimated_duration:
            end_datetime = start_datetime + timedelta(minutes=task.estimated_duration)
        else:
            end_datetime = start_datetime + timedelta(minutes=30)  # Duración por defecto
        
        # Determinar color según estado
        color = task.task_type.color
        if task.status == 'completed':
            color = '#28a745'  # Verde
        elif task.status == 'in_progress':
            color = '#ffc107'  # Amarillo
        elif task.is_overdue():
            color = '#dc3545'  # Rojo
        
        events.append({
            'id': str(task.id),
            'title': f"{task.pet.name} - {task.title}",
            'start': start_datetime.isoformat(),
            'end': end_datetime.isoformat(),
            'backgroundColor': color,
            'borderColor': color,
            'textColor': '#ffffff' if task.status != 'completed' else '#000000',
            'extendedProps': {
                'id': task.id,
                'pet_name': task.pet.name,
                'pet_id': task.pet.id,
                'task_type': task.task_type.name,
                'status': task.status,
                'priority': task.priority,
                'is_critical': task.is_critical,
                'description': task.description,
                'assigned_to': task.assigned_to.get_full_name() if task.assigned_to else None,
                'is_overdue': task.is_overdue(),
            }
        })
    
    return JsonResponse(events, safe=False)

