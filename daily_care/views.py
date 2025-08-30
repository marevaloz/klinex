from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import datetime, timedelta, time
from accounts.decorators import role_required
from accounts.models import User
from clients_pets.models import Pet
from .models import DailyTask, TaskType, TaskTemplate, TaskExecution, Alert
from .forms import DailyTaskForm, TaskTypeForm, TaskTemplateForm
from .forms_veterinarians import VeterinarianForm, VeterinarianSearchForm
from .forms_tasks import QuickTaskForm, TaskFromTemplateForm, TaskExecutionForm, BulkTaskActionForm, TaskFilterForm

@login_required
def dashboard(request):
    """Dashboard principal del módulo de control diario"""
    today = timezone.now().date()
    
    # Estadísticas generales
    stats = {
        'total_tasks_today': DailyTask.objects.filter(scheduled_date=today).count(),
        'completed_tasks_today': DailyTask.objects.filter(
            scheduled_date=today, 
            status='completed'
        ).count(),
        'pending_tasks_today': DailyTask.objects.filter(
            scheduled_date=today, 
            status__in=['planned', 'in_progress']
        ).count(),
        'overdue_tasks': DailyTask.objects.filter(
            scheduled_date__lt=today,
            status__in=['planned', 'in_progress']
        ).count(),
        'active_pets': Pet.objects.filter(is_active=True).count(),
        'total_veterinarians': User.objects.filter(
            role__in=['veterinarian', 'admin'], 
            is_active=True
        ).count(),
    }
    
    # Tareas próximas a vencer (próximas 2 horas)
    now = timezone.now()
    upcoming_deadline = now + timedelta(hours=2)
    
    upcoming_tasks = DailyTask.objects.filter(
        scheduled_date=today,
        scheduled_time__lte=upcoming_deadline.time(),
        status__in=['planned', 'in_progress']
    ).select_related('pet', 'task_type', 'assigned_to').order_by('scheduled_time')[:10]
    
    # Tareas vencidas
    overdue_tasks = DailyTask.objects.filter(
        Q(scheduled_date__lt=today) | 
        Q(scheduled_date=today, scheduled_time__lt=now.time()),
        status__in=['planned', 'in_progress']
    ).select_related('pet', 'task_type', 'assigned_to').order_by('scheduled_date', 'scheduled_time')[:10]
    
    # Rendimiento del equipo (últimos 7 días)
    week_ago = today - timedelta(days=7)
    team_performance = User.objects.filter(
        role__in=['veterinarian', 'technician', 'admin'],
        is_active=True
    ).annotate(
        total_tasks=Count('responsible_daily_tasks', filter=Q(
            responsible_daily_tasks__scheduled_date__gte=week_ago
        )),
        completed_tasks=Count('responsible_daily_tasks', filter=Q(
            responsible_daily_tasks__scheduled_date__gte=week_ago,
            responsible_daily_tasks__status='completed'
        ))
    )
    
    context = {
        'title': 'Control Diario - Dashboard',
        'stats': stats,
        'upcoming_tasks': upcoming_tasks,
        'overdue_tasks': overdue_tasks,
        'team_performance': team_performance,
        'today': today,
    }
    
    return render(request, 'daily_care/dashboard.html', context)

@login_required
def daily_schedule(request):
    """Vista de la agenda diaria"""
    selected_date = request.GET.get('date')
    if selected_date:
        try:
            selected_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
        except ValueError:
            selected_date = timezone.now().date()
    else:
        selected_date = timezone.now().date()
    
    selected_pet = request.GET.get('pet')
    selected_vet = request.GET.get('veterinarian')
    
    # Filtrar tareas
    tasks_query = DailyTask.objects.filter(scheduled_date=selected_date)
    
    if selected_pet:
        tasks_query = tasks_query.filter(pet_id=selected_pet)
    
    if selected_vet:
        tasks_query = tasks_query.filter(assigned_to_id=selected_vet)
    
    tasks = tasks_query.select_related(
        'pet', 'task_type', 'assigned_to', 'template__created_by'
    ).order_by('scheduled_time')
    
    # Organizar tareas por horas (0-23)
    hours_schedule = {}
    for hour in range(24):
        hours_schedule[hour] = []
    
    for task in tasks:
        if task.scheduled_time:
            hour = task.scheduled_time.hour
            hours_schedule[hour].append(task)
    
    # Obtener listas para filtros
    pets = Pet.objects.filter(is_active=True).order_by('name')
    veterinarians = User.objects.filter(
        role__in=['veterinarian', 'admin', 'technician'],
        is_active=True
    ).order_by('first_name', 'last_name')
    
    context = {
        'title': 'Agenda Diaria',
        'selected_date': selected_date,
        'hours_schedule': hours_schedule,
        'pets': pets,
        'veterinarians': veterinarians,
        'selected_pet': selected_pet,
        'selected_vet': selected_vet,
    }
    
    return render(request, 'daily_care/daily_schedule.html', context)

@login_required
@role_required(['admin', 'veterinarian'])
def create_task(request):
    """Crear nueva tarea diaria"""
    form_type = request.GET.get('type', 'full')  # full, quick, template
    
    if request.method == 'POST':
        if form_type == 'quick':
            form = QuickTaskForm(request.POST, user=request.user)
        elif form_type == 'template':
            form = TaskFromTemplateForm(request.POST)
        else:
            form = DailyTaskForm(request.POST, user=request.user)
        
        if form.is_valid():
            if form_type == 'template':
                # Crear tarea desde plantilla
                template = form.cleaned_data['template']
                pet = form.cleaned_data['pet']
                scheduled_date = form.cleaned_data['scheduled_date']
                scheduled_time = form.cleaned_data['scheduled_time']
                assigned_to = form.cleaned_data['assigned_to']
                repeat_frequency = form.cleaned_data['repeat_frequency']
                repeat_until = form.cleaned_data['repeat_until']
                
                # Crear la tarea principal
                task = DailyTask.objects.create(
                    pet=pet,
                    task_type=template.task_type,
                    template=template,
                    title=template.name,
                    description=template.description,
                    instructions=template.instructions,
                    scheduled_date=scheduled_date,
                    scheduled_time=scheduled_time,
                    frequency=repeat_frequency,
                    repeat_until=repeat_until,
                    assigned_to=assigned_to,
                    assigned_by=request.user,
                    estimated_duration=template.estimated_duration,
                    priority='normal'
                )
                
                # Si es recurrente, crear las tareas adicionales
                if repeat_frequency != 'once' and repeat_until:
                    create_recurring_tasks(task, repeat_frequency, repeat_until)
                
                message = f'Tarea creada desde plantilla "{template.name}"'
            else:
                task = form.save(commit=False)
                task.assigned_by = request.user
                task.save()
                
                # Si es recurrente, crear las tareas adicionales
                if task.frequency != 'once' and task.repeat_until:
                    create_recurring_tasks(task, task.frequency, task.repeat_until)
                
                message = 'Tarea creada exitosamente'
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': message,
                    'task_id': task.id
                })
            
            messages.success(request, message)
            return redirect('daily_care:daily_schedule')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
    else:
        if form_type == 'quick':
            form = QuickTaskForm(user=request.user)
        elif form_type == 'template':
            form = TaskFromTemplateForm()
        else:
            form = DailyTaskForm(user=request.user)
    
    # Obtener plantillas para el selector
    templates = TaskTemplate.objects.filter(is_active=True).select_related('task_type').order_by('task_type__name', 'name')
    
    context = {
        'title': 'Crear Tarea',
        'form': form,
        'form_type': form_type,
        'templates': templates,
        'today': timezone.now().date(),
    }
    
    return render(request, 'daily_care/create_task.html', context)


def create_recurring_tasks(base_task, frequency, repeat_until):
    """
    Crear tareas recurrentes basadas en una tarea base
    """
    current_date = base_task.scheduled_date
    
    while current_date < repeat_until:
        # Calcular la siguiente fecha según la frecuencia
        if frequency == 'daily':
            current_date += timedelta(days=1)
        elif frequency == 'weekly':
            current_date += timedelta(weeks=1)
        elif frequency == 'monthly':
            # Aproximación: agregar 30 días
            current_date += timedelta(days=30)
        else:
            break
        
        if current_date <= repeat_until:
            # Crear nueva tarea
            DailyTask.objects.create(
                pet=base_task.pet,
                attention=base_task.attention,
                task_type=base_task.task_type,
                template=base_task.template,
                assigned_by=base_task.assigned_by,
                assigned_to=base_task.assigned_to,
                title=base_task.title,
                description=base_task.description,
                instructions=base_task.instructions,
                priority=base_task.priority,
                scheduled_date=current_date,
                scheduled_time=base_task.scheduled_time,
                estimated_duration=base_task.estimated_duration,
                frequency='once',  # Las tareas generadas son individuales
                alert_before_minutes=base_task.alert_before_minutes,
                is_critical=base_task.is_critical,
            )

@login_required
def update_task_status(request, task_id):
    """Actualizar estado de una tarea"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Método no permitido'})
    
    task = get_object_or_404(DailyTask, id=task_id)
    new_status = request.POST.get('status')
    
    if new_status not in ['planned', 'in_progress', 'completed', 'cancelled']:
        return JsonResponse({'success': False, 'message': 'Estado inválido'})
    
    # Verificar permisos
    if task.assigned_to != request.user and not request.user.role in ['admin', 'veterinarian']:
        return JsonResponse({'success': False, 'message': 'Sin permisos'})
    
    old_status = task.status
    task.status = new_status
    
    # Si se completa la tarea, registrar la ejecución
    if new_status == 'completed' and old_status != 'completed':
        task.completed_at = timezone.now()
        
        # Crear registro de ejecución
        TaskExecution.objects.create(
            task=task,
            executed_by=request.user,
            executed_at=timezone.now(),
            notes=request.POST.get('notes', ''),
            result=request.POST.get('result', 'completed')
        )
    
    task.save()
    
    return JsonResponse({
        'success': True,
        'message': f'Tarea marcada como {task.get_status_display().lower()}',
        'new_status': new_status
    })

@login_required
def dynamic_schedule(request):
    """Vista para la agenda dinámica con FullCalendar"""
    # Obtener datos para los filtros
    pets = Pet.objects.filter(is_active=True).order_by('name')
    veterinarians = User.objects.filter(
        is_active=True,
        role__in=['veterinarian', 'admin']
    ).order_by('first_name', 'last_name')
    task_types = TaskType.objects.filter(is_active=True).order_by('order', 'name')
    task_templates = TaskTemplate.objects.filter(is_active=True).select_related('task_type').order_by('task_type__name', 'name')
    
    # Estadísticas básicas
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
    }
    
    context = {
        'title': 'Agenda Dinámica',
        'pets': pets,
        'veterinarians': veterinarians,
        'task_types': task_types,
        'task_templates': task_templates,
        'stats': stats,
    }
    
    return render(request, 'daily_care/dynamic_schedule.html', context)

@login_required
def reports(request):
    """Vista de informes"""
    # Filtros
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    report_type = request.GET.get('type', 'daily')
    pet_id = request.GET.get('pet')
    vet_id = request.GET.get('veterinarian')
    
    # Fechas por defecto
    if not date_from:
        if report_type == 'daily':
            date_from = timezone.now().date()
        elif report_type == 'weekly':
            date_from = timezone.now().date() - timedelta(days=7)
        else:  # monthly
            date_from = timezone.now().date() - timedelta(days=30)
    else:
        date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
    
    if not date_to:
        date_to = timezone.now().date()
    else:
        date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
    
    # Consulta base
    tasks_query = DailyTask.objects.filter(
        scheduled_date__range=[date_from, date_to]
    )
    
    if pet_id:
        tasks_query = tasks_query.filter(pet_id=pet_id)
    
    if vet_id:
        tasks_query = tasks_query.filter(assigned_to_id=vet_id)
    
    tasks = tasks_query.select_related(
        'pet', 'task_type', 'assigned_to', 'template__created_by'
    ).order_by('-scheduled_date', 'scheduled_time')
    
    # Estadísticas del reporte
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(status='completed').count()
    pending_tasks = tasks.filter(status__in=['planned', 'in_progress']).count()
    cancelled_tasks = tasks.filter(status='cancelled').count()
    overdue_tasks = tasks.filter(
        scheduled_date__lt=timezone.now().date(),
        status__in=['planned', 'in_progress']
    ).count()
    
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    
    # Paginación
    paginator = Paginator(tasks, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Listas para filtros
    pets = Pet.objects.filter(is_active=True).order_by('name')
    veterinarians = User.objects.filter(
        role__in=['veterinarian', 'admin', 'technician'],
        is_active=True
    ).order_by('first_name', 'last_name')
    
    context = {
        'title': 'Informes de Tareas',
        'tasks': page_obj,
        'pets': pets,
        'veterinarians': veterinarians,
        'filters': {
            'date_from': date_from,
            'date_to': date_to,
            'type': report_type,
            'pet': pet_id,
            'veterinarian': vet_id,
        },
        'stats': {
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'pending_tasks': pending_tasks,
            'cancelled_tasks': cancelled_tasks,
            'overdue_tasks': overdue_tasks,
            'completion_rate': completion_rate,
        }
    }
    
    return render(request, 'daily_care/reports.html', context)

@login_required
def alerts(request):
    """Vista de alertas"""
    # Obtener filtros de la solicitud
    alert_type_filter = request.GET.get("alert_type")
    pet_filter = request.GET.get("pet_id")
    assigned_to_filter = request.GET.get("assigned_to")
    unread_only = request.GET.get("unread_only") == "on"

    # Consulta base para alertas
    alerts_query = Alert.objects.all().select_related("target_user", "related_task__pet", "related_task__task_type", "related_pet")

    # Aplicar filtros
    if alert_type_filter:
        alerts_query = alerts_query.filter(alert_type=alert_type_filter)
    if pet_filter:
        alerts_query = alerts_query.filter(Q(task__pet__id=pet_filter) | Q(pet__id=pet_filter))
    if assigned_to_filter:
        alerts_query = alerts_query.filter(task__assigned_to__id=assigned_to_filter)
    if unread_only:
        alerts_query = alerts_query.filter(is_read=False)

    # Ordenar alertas (las más recientes o urgentes primero)
    alerts_query = alerts_query.order_by("-created_at")

    # Paginación
    paginator = Paginator(alerts_query, 20)  # 20 alertas por página
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    # Obtener listas para filtros
    pets = Pet.objects.filter(is_active=True).order_by("name")
    veterinarians = User.objects.filter(
        role__in=["veterinarian", "admin", "technician"],
        is_active=True
    ).order_by("first_name", "last_name")

    context = {
        "title": "Alertas del Sistema",
        "alerts": page_obj,
        "pets": pets,
        "veterinarians": veterinarians,
        "filters": {
            "alert_type": alert_type_filter,
            "pet_id": pet_filter,
            "assigned_to": assigned_to_filter,
            "unread_only": unread_only,
        },
    }

    return render(request, "daily_care/alerts.html", context)

# ===== GESTIÓN DE VETERINARIOS =====

@login_required
@role_required(['admin'])
def veterinarians_management(request):
    """Gestión de veterinarios"""
    # Procesar formulario de búsqueda
    search_form = VeterinarianSearchForm(request.GET)
    
    # Consulta base
    veterinarians_query = User.objects.filter(
        role__in=['admin', 'veterinarian', 'technician', 'receptionist']
    )
    
    # Aplicar filtros si el formulario es válido
    if search_form.is_valid():
        search = search_form.cleaned_data.get('search')
        role_filter = search_form.cleaned_data.get('role')
        status_filter = search_form.cleaned_data.get('status')
        specialty_filter = search_form.cleaned_data.get('specialty')
        
        if search:
            veterinarians_query = veterinarians_query.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search) |
                Q(license_number__icontains=search)
            )
        
        if role_filter:
            veterinarians_query = veterinarians_query.filter(role=role_filter)
        
        if status_filter == 'active':
            veterinarians_query = veterinarians_query.filter(is_active=True)
        elif status_filter == 'inactive':
            veterinarians_query = veterinarians_query.filter(is_active=False)
        
        if specialty_filter:
            veterinarians_query = veterinarians_query.filter(
                specialties__icontains=specialty_filter
            )
    
    veterinarians = veterinarians_query.order_by('first_name', 'last_name')
    
    # Estadísticas
    stats = {
        'total_vets': User.objects.filter(
            role__in=['admin', 'veterinarian', 'technician', 'receptionist']
        ).count(),
        'active_vets': User.objects.filter(
            role__in=['admin', 'veterinarian', 'technician', 'receptionist'],
            is_active=True
        ).count(),
        'veterinarians_count': User.objects.filter(role='veterinarian').count(),
        'technicians_count': User.objects.filter(role='technician').count(),
    }
    
    # Obtener especialidades únicas para filtro
    specialties = set()
    for vet in User.objects.filter(
        role__in=['admin', 'veterinarian', 'technician', 'receptionist'],
        specialties__isnull=False
    ).exclude(specialties=''):
        if vet.specialties:
            for specialty in vet.specialties.split(','):
                specialties.add(specialty.strip())
    
    specialties = sorted(list(specialties))
    
    # Paginación
    paginator = Paginator(veterinarians, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Agregar datos adicionales a cada veterinario
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    
    for vet in page_obj:
        # Especialidades como lista
        vet.specialties_list = []
        if vet.specialties:
            vet.specialties_list = [s.strip() for s in vet.specialties.split(',')]
        
        # Carga de trabajo (tareas asignadas esta semana)
        vet.weekly_tasks = DailyTask.objects.filter(
            assigned_to=vet,
            scheduled_date__gte=week_ago
        ).count()
        
        vet.completed_tasks = DailyTask.objects.filter(
            assigned_to=vet,
            scheduled_date__gte=week_ago,
            status='completed'
        ).count()
        
        vet.total_tasks = vet.weekly_tasks
        
        # Calcular porcentaje de carga de trabajo
        if vet.total_tasks > 0:
            vet.workload_percentage = min(int((vet.total_tasks / 20) * 100), 100)  # Máximo 20 tareas = 100%
        else:
            vet.workload_percentage = 0
        
        # Nivel de carga
        if vet.workload_percentage >= 80:
            vet.workload_level = 'high'
        elif vet.workload_percentage >= 50:
            vet.workload_level = 'medium'
        else:
            vet.workload_level = 'low'
        
        # Rendimiento
        if vet.total_tasks > 0:
            vet.performance_score = round((vet.completed_tasks / vet.total_tasks) * 10, 1)
        else:
            vet.performance_score = 0
        
        if vet.performance_score >= 8:
            vet.performance_level = 'excellent'
        elif vet.performance_score >= 6:
            vet.performance_level = 'good'
        else:
            vet.performance_level = 'needs_improvement'
        
        # Horario semanal
        work_days_list = []
        if vet.work_days:
            work_days_list = [int(d) for d in vet.work_days.split(',')]
        
        days_names = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
        days_short = ['L', 'M', 'X', 'J', 'V', 'S', 'D']
        
        vet.weekly_schedule = []
        for i in range(7):
            day_num = i + 1
            vet.weekly_schedule.append({
                'name': days_names[i],
                'short': days_short[i],
                'working': day_num in work_days_list,
                'hours': f"{vet.work_start_time or '08:00'}-{vet.work_end_time or '17:00'}" if day_num in work_days_list else ''
            })
        
        # Alertas pendientes (tareas vencidas asignadas)
        vet.pending_alerts = DailyTask.objects.filter(
            assigned_to=vet,
            scheduled_date__lt=today,
            status__in=['planned', 'in_progress']
        ).count()
    
    context = {
        'title': 'Gestión de Veterinarios',
        'veterinarians': page_obj,
        'search_form': search_form,
        'stats': stats,
        'specialties': specialties,
    }
    
    return render(request, 'daily_care/veterinarians_management.html', context)

@login_required
@role_required(['admin'])
def add_veterinarian(request):
    """Agregar nuevo veterinario"""
    if request.method == 'POST':
        form = VeterinarianForm(request.POST, is_edit=False)
        if form.is_valid():
            try:
                user = form.save()
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': 'Veterinario agregado exitosamente',
                        'veterinarian_id': user.id
                    })
                
                messages.success(request, 'Veterinario agregado exitosamente')
                return redirect('daily_care:veterinarians_management')
                
            except Exception as e:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': f'Error al crear el veterinario: {str(e)}'
                    })
                
                messages.error(request, f'Error al crear el veterinario: {str(e)}')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
    else:
        form = VeterinarianForm(is_edit=False)
    
    context = {
        'title': 'Agregar Veterinario',
        'form': form,
        'is_edit': False,
    }
    
    return render(request, 'daily_care/veterinarian_form.html', context)

@login_required
@role_required(['admin'])
def get_veterinarian(request, vet_id):
    """Obtener datos de un veterinario"""
    try:
        vet = get_object_or_404(User, id=vet_id)
        
        data = {
            'id': vet.id,
            'first_name': vet.first_name,
            'last_name': vet.last_name,
            'email': vet.email,
            'phone': vet.phone,
            'role': vet.role,
            'license_number': vet.license_number,
            'specialties': vet.specialties.split(',') if vet.specialties else [],
            'hire_date': vet.hire_date.strftime('%Y-%m-%d') if vet.hire_date else '',
            'salary': float(vet.salary) if vet.salary else None,
            'notes': vet.notes,
            'is_active': vet.is_active,
        }
        
        return JsonResponse({'success': True, 'veterinarian': data})
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})

@login_required
@role_required(['admin'])
def edit_veterinarian(request, vet_id):
    """Editar veterinario existente"""
    vet = get_object_or_404(User, id=vet_id)
    
    if request.method == 'POST':
        form = VeterinarianForm(request.POST, instance=vet, is_edit=True)
        if form.is_valid():
            try:
                user = form.save()
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': 'Veterinario actualizado exitosamente'
                    })
                
                messages.success(request, 'Veterinario actualizado exitosamente')
                return redirect('daily_care:veterinarians_management')
                
            except Exception as e:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': f'Error al actualizar el veterinario: {str(e)}'
                    })
                
                messages.error(request, f'Error al actualizar el veterinario: {str(e)}')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'errors': form.errors
                })
    else:
        form = VeterinarianForm(instance=vet, is_edit=True)
    
    context = {
        'title': f'Editar Veterinario - {vet.get_full_name()}',
        'form': form,
        'veterinarian': vet,
        'is_edit': True,
    }
    
    return render(request, 'daily_care/veterinarian_form.html', context)

@login_required
@role_required(['admin'])
def toggle_veterinarian_status(request, vet_id):
    """Cambiar estado activo/inactivo de un veterinario"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Método no permitido'})
    
    try:
        vet = get_object_or_404(User, id=vet_id)
        vet.is_active = not vet.is_active
        vet.save()
        
        status = 'activado' if vet.is_active else 'desactivado'
        
        return JsonResponse({
            'success': True,
            'message': f'Veterinario {status} exitosamente',
            'new_status': vet.is_active
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})



# ===== GESTIÓN DE TIPOS DE TAREAS =====

@login_required
@role_required(["admin", "veterinarian"])
def task_types_management(request):
    """Gestión de tipos de tareas"""
    task_types = TaskType.objects.all().order_by("order", "name")
    context = {
        "title": "Gestión de Tipos de Tareas",
        "task_types": task_types,
    }
    return render(request, "daily_care/task_types_management.html", context)

@login_required
@role_required(["admin", "veterinarian"])
def add_task_type(request):
    """Agregar nuevo tipo de tarea"""
    if request.method == "POST":
        form = TaskTypeForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Tipo de tarea agregado exitosamente")
            return redirect("daily_care:task_types_management")
    else:
        form = TaskTypeForm()
    context = {
        "title": "Agregar Tipo de Tarea",
        "form": form,
    }
    return render(request, "daily_care/task_type_form.html", context)

@login_required
@role_required(["admin", "veterinarian"])
def edit_task_type(request, type_id):
    """Editar tipo de tarea existente"""
    task_type = get_object_or_404(TaskType, id=type_id)
    if request.method == "POST":
        form = TaskTypeForm(request.POST, instance=task_type)
        if form.is_valid():
            form.save()
            messages.success(request, "Tipo de tarea actualizado exitosamente")
            return redirect("daily_care:task_types_management")
    else:
        form = TaskTypeForm(instance=task_type)
    context = {
        "title": "Editar Tipo de Tarea",
        "form": form,
    }
    return render(request, "daily_care/task_type_form.html", context)

@login_required
@role_required(["admin", "veterinarian"])
def delete_task_type(request, type_id):
    """Eliminar tipo de tarea"""
    task_type = get_object_or_404(TaskType, id=type_id)
    if request.method == "POST":
        task_type.delete()
        messages.success(request, "Tipo de tarea eliminado exitosamente")
        return redirect("daily_care:task_types_management")
    context = {
        "title": "Eliminar Tipo de Tarea",
        "task_type": task_type,
    }
    return render(request, "daily_care/task_type_confirm_delete.html", context)

# ===== GESTIÓN DE PLANTILLAS DE TAREAS =====

@login_required
@role_required(["admin", "veterinarian"])
def task_templates_management(request):
    """Gestión de plantillas de tareas"""
    task_templates = TaskTemplate.objects.all().order_by("name")
    context = {
        "title": "Gestión de Plantillas de Tareas",
        "task_templates": task_templates,
    }
    return render(request, "daily_care/task_templates_management.html", context)

@login_required
@role_required(["admin", "veterinarian"])
def add_task_template(request):
    """Agregar nueva plantilla de tarea"""
    if request.method == "POST":
        form = TaskTemplateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Plantilla de tarea agregada exitosamente")
            return redirect("daily_care:task_templates_management")
    else:
        form = TaskTemplateForm()
    context = {
        "title": "Agregar Plantilla de Tarea",
        "form": form,
    }
    return render(request, "daily_care/task_template_form.html", context)

@login_required
@role_required(["admin", "veterinarian"])
def edit_task_template(request, template_id):
    """Editar plantilla de tarea existente"""
    task_template = get_object_or_404(TaskTemplate, id=template_id)
    if request.method == "POST":
        form = TaskTemplateForm(request.POST, instance=task_template)
        if form.is_valid():
            form.save()
            messages.success(request, "Plantilla de tarea actualizada exitosamente")
            return redirect("daily_care:task_templates_management")
    else:
        form = TaskTemplateForm(instance=task_template)
    context = {
        "title": "Editar Plantilla de Tarea",
        "form": form,
    }
    return render(request, "daily_care/task_template_form.html", context)

@login_required
@role_required(["admin", "veterinarian"])
def delete_task_template(request, template_id):
    """Eliminar plantilla de tarea"""
    task_template = get_object_or_404(TaskTemplate, id=template_id)
    if request.method == "POST":
        task_template.delete()
        messages.success(request, "Plantilla de tarea eliminada exitosamente")
        return redirect("daily_care:task_templates_management")
    context = {
        "title": "Eliminar Plantilla de Tarea",
        "task_template": task_template,
    }
    return render(request, "daily_care/task_template_confirm_delete.html", context)




@login_required
def mark_alert_as_read(request, alert_id):
    """Marca una alerta específica como leída."""
    if request.method == "POST":
        alert = get_object_or_404(Alert, id=alert_id)
        alert.is_read = True
        alert.read_at = timezone.now()
        alert.save()
        return JsonResponse({"success": True, "message": "Alerta marcada como leída."})



@login_required
def mark_all_as_read(request):
    """Marca todas las alertas como leídas."""
    if request.method == "POST":
        Alert.objects.filter(is_read=False).update(is_read=True, read_at=timezone.now())
        return JsonResponse({"success": True, "message": "Todas las alertas han sido marcadas como leídas."})

