from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils import timezone
from datetime import datetime, timedelta

from accounts.decorators import role_required
from accounts.models import User
from clients_pets.models import Pet
from clinical_records.models import Attention
from .models import DailyTask, TaskType, TaskTemplate, TaskExecution
from .forms_tasks import (
    QuickTaskForm, TaskFromTemplateForm, TaskExecutionForm, 
    BulkTaskActionForm, TaskFilterForm
)


@login_required
def task_detail(request, task_id):
    """Vista detallada de una tarea"""
    task = get_object_or_404(DailyTask, id=task_id)
    
    # Verificar permisos
    if not (request.user.role in ['admin', 'veterinarian'] or task.assigned_to == request.user):
        messages.error(request, 'No tiene permisos para ver esta tarea.')
        return redirect('daily_care:daily_schedule')
    
    # Obtener ejecuciones de la tarea
    executions = task.executions.all().order_by('-executed_at')
    
    # Obtener historial de cambios de estado
    status_history = task.status_history.all().order_by('-changed_at')
    
    # Obtener alertas relacionadas
    alerts = task.alerts.filter(target_user=request.user, is_dismissed=False).order_by('-created_at')
    
    context = {
        'title': f'Tarea: {task.title}',
        'task': task,
        'executions': executions,
        'status_history': status_history,
        'alerts': alerts,
        'can_edit': request.user.role in ['admin', 'veterinarian'] or task.assigned_to == request.user,
        'can_execute': task.assigned_to == request.user or request.user.role in ['admin', 'veterinarian'],
    }
    
    return render(request, 'daily_care/task_detail.html', context)


@login_required
def edit_task(request, task_id):
    """Editar una tarea existente"""
    task = get_object_or_404(DailyTask, id=task_id)
    
    # Verificar permisos
    if not (request.user.role in ['admin', 'veterinarian'] or task.assigned_by == request.user):
        messages.error(request, 'No tiene permisos para editar esta tarea.')
        return redirect('daily_care:task_detail', task_id=task_id)
    
    # No permitir editar tareas completadas
    if task.status == 'completed':
        messages.error(request, 'No se puede editar una tarea completada.')
        return redirect('daily_care:task_detail', task_id=task_id)
    
    if request.method == 'POST':
        form = DailyTaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            task = form.save()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': 'Tarea actualizada exitosamente'
                })
            
            messages.success(request, 'Tarea actualizada exitosamente')
            return redirect('daily_care:task_detail', task_id=task_id)
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
    else:
        form = DailyTaskForm(instance=task, user=request.user)
    
    context = {
        'title': f'Editar Tarea: {task.title}',
        'form': form,
        'task': task,
        'is_edit': True,
    }
    
    return render(request, 'daily_care/edit_task.html', context)


@login_required
def execute_task(request, task_id):
    """Registrar la ejecución de una tarea"""
    task = get_object_or_404(DailyTask, id=task_id)
    
    # Verificar permisos
    if not (task.assigned_to == request.user or request.user.role in ['admin', 'veterinarian']):
        return JsonResponse({
            'success': False,
            'message': 'No tiene permisos para ejecutar esta tarea.'
        })
    
    # Verificar que la tarea no esté ya completada
    if task.status == 'completed':
        return JsonResponse({
            'success': False,
            'message': 'Esta tarea ya está completada.'
        })
    
    if request.method == 'POST':
        form = TaskExecutionForm(request.POST, task=task, user=request.user)
        if form.is_valid():
            execution = form.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Tarea ejecutada exitosamente',
                'execution_id': execution.id
            })
        else:
            return JsonResponse({
                'success': False,
                'errors': form.errors
            })
    else:
        form = TaskExecutionForm(task=task, user=request.user)
    
    context = {
        'title': f'Ejecutar Tarea: {task.title}',
        'form': form,
        'task': task,
    }
    
    return render(request, 'daily_care/execute_task.html', context)


@login_required
def reschedule_task(request, task_id):
    """Reprogramar una tarea"""
    task = get_object_or_404(DailyTask, id=task_id)
    
    # Verificar permisos
    if not (request.user.role in ['admin', 'veterinarian'] or task.assigned_by == request.user):
        return JsonResponse({
            'success': False,
            'message': 'No tiene permisos para reprogramar esta tarea.'
        })
    
    if request.method == 'POST':
        new_date = request.POST.get('new_date')
        new_time = request.POST.get('new_time')
        reason = request.POST.get('reason', '')
        
        if not new_date or not new_time:
            return JsonResponse({
                'success': False,
                'message': 'Debe especificar nueva fecha y hora.'
            })
        
        try:
            new_date = datetime.strptime(new_date, '%Y-%m-%d').date()
            new_time = datetime.strptime(new_time, '%H:%M').time()
            
            # Validar que la nueva fecha no sea en el pasado
            if new_date < timezone.now().date():
                return JsonResponse({
                    'success': False,
                    'message': 'La nueva fecha no puede ser en el pasado.'
                })
            
            # Reprogramar la tarea
            task.reschedule(new_date, new_time, request.user)
            
            return JsonResponse({
                'success': True,
                'message': f'Tarea reprogramada para {new_date} a las {new_time}'
            })
            
        except ValueError:
            return JsonResponse({
                'success': False,
                'message': 'Formato de fecha u hora inválido.'
            })
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'})


@login_required
def duplicate_task(request, task_id):
    """Duplicar una tarea"""
    task = get_object_or_404(DailyTask, id=task_id)
    
    # Verificar permisos
    if not (request.user.role in ['admin', 'veterinarian']):
        return JsonResponse({
            'success': False,
            'message': 'No tiene permisos para duplicar tareas.'
        })
    
    if request.method == 'POST':
        new_date = request.POST.get('new_date')
        new_time = request.POST.get('new_time')
        
        if not new_date or not new_time:
            return JsonResponse({
                'success': False,
                'message': 'Debe especificar fecha y hora para la nueva tarea.'
            })
        
        try:
            new_date = datetime.strptime(new_date, '%Y-%m-%d').date()
            new_time = datetime.strptime(new_time, '%H:%M').time()
            
            # Crear nueva tarea duplicada
            new_task = DailyTask.objects.create(
                pet=task.pet,
                attention=task.attention,
                task_type=task.task_type,
                template=task.template,
                assigned_by=request.user,
                assigned_to=task.assigned_to,
                title=f"{task.title} (Copia)",
                description=task.description,
                instructions=task.instructions,
                priority=task.priority,
                scheduled_date=new_date,
                scheduled_time=new_time,
                estimated_duration=task.estimated_duration,
                frequency='once',
                alert_before_minutes=task.alert_before_minutes,
                is_critical=task.is_critical,
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Tarea duplicada exitosamente',
                'task_id': new_task.id
            })
            
        except ValueError:
            return JsonResponse({
                'success': False,
                'message': 'Formato de fecha u hora inválido.'
            })
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'})


@login_required
def tasks_list(request):
    """Lista de tareas con filtros avanzados"""
    filter_form = TaskFilterForm(request.GET)
    
    # Consulta base
    tasks_query = DailyTask.objects.select_related(
        'pet', 'task_type', 'assigned_to', 'assigned_by'
    )
    
    # Aplicar filtros
    if filter_form.is_valid():
        search = filter_form.cleaned_data.get('search')
        pet = filter_form.cleaned_data.get('pet')
        task_type = filter_form.cleaned_data.get('task_type')
        assigned_to = filter_form.cleaned_data.get('assigned_to')
        status = filter_form.cleaned_data.get('status')
        priority = filter_form.cleaned_data.get('priority')
        date_from = filter_form.cleaned_data.get('date_from')
        date_to = filter_form.cleaned_data.get('date_to')
        is_critical = filter_form.cleaned_data.get('is_critical')
        is_overdue = filter_form.cleaned_data.get('is_overdue')
        
        if search:
            tasks_query = tasks_query.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(pet__name__icontains=search)
            )
        
        if pet:
            tasks_query = tasks_query.filter(pet=pet)
        
        if task_type:
            tasks_query = tasks_query.filter(task_type=task_type)
        
        if assigned_to:
            tasks_query = tasks_query.filter(assigned_to=assigned_to)
        
        if status:
            tasks_query = tasks_query.filter(status=status)
        
        if priority:
            tasks_query = tasks_query.filter(priority=priority)
        
        if date_from:
            tasks_query = tasks_query.filter(scheduled_date__gte=date_from)
        
        if date_to:
            tasks_query = tasks_query.filter(scheduled_date__lte=date_to)
        
        if is_critical:
            tasks_query = tasks_query.filter(is_critical=True)
        
        if is_overdue:
            today = timezone.now().date()
            now = timezone.now().time()
            tasks_query = tasks_query.filter(
                Q(scheduled_date__lt=today) |
                Q(scheduled_date=today, scheduled_time__lt=now),
                status__in=['planned', 'in_progress']
            )
    
    # Ordenar por fecha y hora
    tasks = tasks_query.order_by('-scheduled_date', 'scheduled_time')
    
    # Paginación
    paginator = Paginator(tasks, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Estadísticas
    total_tasks = tasks_query.count()
    completed_tasks = tasks_query.filter(status='completed').count()
    pending_tasks = tasks_query.filter(status__in=['planned', 'in_progress']).count()
    overdue_tasks = tasks_query.filter(
        scheduled_date__lt=timezone.now().date(),
        status__in=['planned', 'in_progress']
    ).count()
    
    context = {
        'title': 'Lista de Tareas',
        'tasks': page_obj,
        'filter_form': filter_form,
        'stats': {
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'pending_tasks': pending_tasks,
            'overdue_tasks': overdue_tasks,
        }
    }
    
    return render(request, 'daily_care/tasks_list.html', context)


@login_required
@role_required(['admin', 'veterinarian'])
def bulk_task_actions(request):
    """Acciones en lote sobre tareas"""
    if request.method == 'POST':
        form = BulkTaskActionForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            task_ids = form.cleaned_data['selected_tasks']
            notes = form.cleaned_data.get('notes', '')
            
            # Obtener las tareas seleccionadas
            tasks = DailyTask.objects.filter(id__in=task_ids)
            
            if not tasks.exists():
                return JsonResponse({
                    'success': False,
                    'message': 'No se encontraron tareas seleccionadas.'
                })
            
            try:
                if action == 'complete':
                    # Marcar como completadas
                    for task in tasks:
                        if task.status not in ['completed', 'cancelled']:
                            task.mark_as_completed(request.user, notes)
                    
                    message = f'{tasks.count()} tareas marcadas como completadas'
                
                elif action == 'cancel':
                    # Cancelar tareas
                    tasks.update(status='cancelled')
                    message = f'{tasks.count()} tareas canceladas'
                
                elif action == 'reschedule':
                    # Reprogramar tareas
                    new_date = form.cleaned_data.get('new_date')
                    new_time = form.cleaned_data.get('new_time')
                    
                    if not new_date or not new_time:
                        return JsonResponse({
                            'success': False,
                            'message': 'Debe especificar nueva fecha y hora.'
                        })
                    
                    for task in tasks:
                        task.reschedule(new_date, new_time, request.user)
                    
                    message = f'{tasks.count()} tareas reprogramadas'
                
                elif action == 'reassign':
                    # Reasignar tareas
                    new_assigned_to = form.cleaned_data.get('new_assigned_to')
                    
                    if not new_assigned_to:
                        return JsonResponse({
                            'success': False,
                            'message': 'Debe especificar a quién reasignar.'
                        })
                    
                    tasks.update(assigned_to=new_assigned_to)
                    message = f'{tasks.count()} tareas reasignadas a {new_assigned_to.get_full_name()}'
                
                elif action == 'delete':
                    # Eliminar tareas (solo las que no están completadas)
                    deletable_tasks = tasks.exclude(status='completed')
                    count = deletable_tasks.count()
                    deletable_tasks.delete()
                    message = f'{count} tareas eliminadas'
                
                else:
                    return JsonResponse({
                        'success': False,
                        'message': 'Acción no válida.'
                    })
                
                return JsonResponse({
                    'success': True,
                    'message': message
                })
                
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'message': f'Error al ejecutar la acción: {str(e)}'
                })
        else:
            return JsonResponse({
                'success': False,
                'errors': form.errors
            })
    
    return JsonResponse({'success': False, 'message': 'Método no permitido'})


@login_required
def my_tasks(request):
    """Tareas asignadas al usuario actual"""
    today = timezone.now().date()
    
    # Tareas de hoy
    today_tasks = DailyTask.objects.filter(
        assigned_to=request.user,
        scheduled_date=today
    ).select_related('pet', 'task_type').order_by('scheduled_time')
    
    # Tareas pendientes (anteriores a hoy)
    pending_tasks = DailyTask.objects.filter(
        assigned_to=request.user,
        scheduled_date__lt=today,
        status__in=['planned', 'in_progress']
    ).select_related('pet', 'task_type').order_by('scheduled_date', 'scheduled_time')
    
    # Tareas futuras (próximos 7 días)
    future_tasks = DailyTask.objects.filter(
        assigned_to=request.user,
        scheduled_date__gt=today,
        scheduled_date__lte=today + timedelta(days=7)
    ).select_related('pet', 'task_type').order_by('scheduled_date', 'scheduled_time')
    
    # Estadísticas
    stats = {
        'today_total': today_tasks.count(),
        'today_completed': today_tasks.filter(status='completed').count(),
        'pending_total': pending_tasks.count(),
        'future_total': future_tasks.count(),
    }
    
    context = {
        'title': 'Mis Tareas',
        'today_tasks': today_tasks,
        'pending_tasks': pending_tasks,
        'future_tasks': future_tasks,
        'stats': stats,
        'today': today,
    }
    
    return render(request, 'daily_care/my_tasks.html', context)

