from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count, Avg, Sum
from django.utils import timezone
from datetime import datetime, timedelta, date
import json

from accounts.decorators import role_required
from accounts.models import User
from clients_pets.models import Pet
from .models import DailyTask, TaskType
from .models_reports import Report, ReportSchedule
from .forms_reports import ReportForm, ReportFilterForm


@login_required
@role_required(['admin', 'veterinarian'])
def reports_dashboard(request):
    """Dashboard principal de reportes"""
    # Reportes recientes
    recent_reports = Report.objects.filter(
        created_by=request.user
    ).order_by('-created_at')[:10]
    
    # Estadísticas rápidas
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    stats = {
        'today_tasks': DailyTask.objects.filter(scheduled_date=today).count(),
        'week_tasks': DailyTask.objects.filter(
            scheduled_date__gte=week_ago,
            scheduled_date__lte=today
        ).count(),
        'month_tasks': DailyTask.objects.filter(
            scheduled_date__gte=month_ago,
            scheduled_date__lte=today
        ).count(),
        'completion_rate_today': 0,
        'completion_rate_week': 0,
        'completion_rate_month': 0,
    }
    
    # Calcular tasas de completación
    for period in ['today', 'week', 'month']:
        if period == 'today':
            tasks = DailyTask.objects.filter(scheduled_date=today)
        elif period == 'week':
            tasks = DailyTask.objects.filter(
                scheduled_date__gte=week_ago,
                scheduled_date__lte=today
            )
        else:  # month
            tasks = DailyTask.objects.filter(
                scheduled_date__gte=month_ago,
                scheduled_date__lte=today
            )
        
        total = tasks.count()
        completed = tasks.filter(status='completed').count()
        
        if total > 0:
            stats[f'completion_rate_{period}'] = round((completed / total) * 100, 2)
    
    # Reportes programados
    scheduled_reports = ReportSchedule.objects.filter(
        is_active=True,
        recipients=request.user
    ).order_by('next_run')[:5]
    
    context = {
        'title': 'Dashboard de Reportes',
        'recent_reports': recent_reports,
        'stats': stats,
        'scheduled_reports': scheduled_reports,
    }
    
    return render(request, 'daily_care/reports_dashboard.html', context)


@login_required
@role_required(['admin', 'veterinarian'])
def create_report(request):
    """Crear nuevo reporte"""
    if request.method == 'POST':
        form = ReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.created_by = request.user
            report.save()
            
            # Guardar relaciones many-to-many
            form.save_m2m()
            
            # Generar el reporte en background (o inmediatamente para demo)
            try:
                report.generate_data()
                messages.success(request, 'Reporte generado exitosamente')
                return redirect('daily_care:report_detail', report_id=report.id)
            except Exception as e:
                messages.error(request, f'Error al generar el reporte: {str(e)}')
                return redirect('daily_care:reports_dashboard')
        else:
            messages.error(request, 'Error en el formulario. Verifique los datos.')
    else:
        form = ReportForm()
        
        # Valores por defecto
        today = date.today()
        form.fields['date_to'].initial = today
        form.fields['date_from'].initial = today - timedelta(days=30)
    
    context = {
        'title': 'Crear Reporte',
        'form': form,
    }
    
    return render(request, 'daily_care/create_report.html', context)


@login_required
def report_detail(request, report_id):
    """Ver detalle de un reporte"""
    report = get_object_or_404(Report, id=report_id)
    
    # Verificar permisos
    if not (request.user.role in ['admin', 'veterinarian'] or report.created_by == request.user):
        messages.error(request, 'No tiene permisos para ver este reporte.')
        return redirect('daily_care:reports_dashboard')
    
    context = {
        'title': f'Reporte: {report.title}',
        'report': report,
    }
    
    return render(request, 'daily_care/report_detail.html', context)


@login_required
def reports_list(request):
    """Lista de reportes con filtros"""
    filter_form = ReportFilterForm(request.GET)
    
    # Consulta base
    reports_query = Report.objects.all()
    
    # Filtrar por usuario si no es admin
    if request.user.role != 'admin':
        reports_query = reports_query.filter(created_by=request.user)
    
    # Aplicar filtros
    if filter_form.is_valid():
        report_type = filter_form.cleaned_data.get('report_type')
        status = filter_form.cleaned_data.get('status')
        date_from = filter_form.cleaned_data.get('date_from')
        date_to = filter_form.cleaned_data.get('date_to')
        created_by = filter_form.cleaned_data.get('created_by')
        
        if report_type:
            reports_query = reports_query.filter(report_type=report_type)
        
        if status:
            reports_query = reports_query.filter(status=status)
        
        if date_from:
            reports_query = reports_query.filter(created_at__date__gte=date_from)
        
        if date_to:
            reports_query = reports_query.filter(created_at__date__lte=date_to)
        
        if created_by and request.user.role == 'admin':
            reports_query = reports_query.filter(created_by=created_by)
    
    # Ordenar y paginar
    reports = reports_query.order_by('-created_at')
    paginator = Paginator(reports, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'title': 'Lista de Reportes',
        'reports': page_obj,
        'filter_form': filter_form,
    }
    
    return render(request, 'daily_care/reports_list.html', context)


@login_required
def quick_report(request):
    """Generar reporte rápido con parámetros básicos"""
    report_type = request.GET.get('type', 'daily_summary')
    days = int(request.GET.get('days', 7))
    
    # Crear reporte temporal
    today = date.today()
    date_from = today - timedelta(days=days)
    
    report = Report(
        title=f"Reporte rápido - {report_type}",
        report_type=report_type,
        date_from=date_from,
        date_to=today,
        created_by=request.user,
        format='html'
    )
    
    try:
        report.generate_data()
        
        # Retornar datos como JSON para mostrar en modal
        return JsonResponse({
            'success': True,
            'data': report.data,
            'title': report.title,
            'date_range': f"{date_from.strftime('%d/%m/%Y')} - {today.strftime('%d/%m/%Y')}"
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@role_required(['admin', 'veterinarian'])
def export_report(request, report_id):
    """Exportar reporte en diferentes formatos"""
    report = get_object_or_404(Report, id=report_id)
    
    # Verificar permisos
    if not (request.user.role in ['admin', 'veterinarian'] or report.created_by == request.user):
        return JsonResponse({'error': 'Sin permisos'}, status=403)
    
    format_type = request.GET.get('format', 'json')
    
    if format_type == 'json':
        response = JsonResponse(report.data, json_dumps_params={'indent': 2})
        response['Content-Disposition'] = f'attachment; filename="{report.title}.json"'
        return response
    
    elif format_type == 'csv':
        # Implementar exportación a CSV
        pass
    
    elif format_type == 'excel':
        # Implementar exportación a Excel
        pass
    
    elif format_type == 'pdf':
        # Implementar exportación a PDF
        pass
    
    return JsonResponse({'error': 'Formato no soportado'}, status=400)


@login_required
def delete_report(request, report_id):
    """Eliminar reporte"""
    if request.method == 'DELETE':
        report = get_object_or_404(Report, id=report_id)
        
        # Verificar permisos
        if not (request.user.role == 'admin' or report.created_by == request.user):
            return JsonResponse({'error': 'Sin permisos'}, status=403)
        
        report.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Reporte eliminado exitosamente'
        })
    
    return JsonResponse({'error': 'Método no permitido'}, status=405)


@login_required
def performance_analytics(request):
    """Vista de análisis de rendimiento avanzado"""
    # Parámetros de fecha
    days = int(request.GET.get('days', 30))
    today = date.today()
    date_from = today - timedelta(days=days)
    
    # Datos para gráficos
    analytics_data = {
        'completion_trend': _get_completion_trend(date_from, today),
        'task_distribution': _get_task_distribution(date_from, today),
        'veterinarian_performance': _get_veterinarian_performance(date_from, today),
        'delay_analysis': _get_delay_analysis(date_from, today),
        'workload_distribution': _get_workload_distribution(date_from, today),
        'peak_hours': _get_peak_hours(date_from, today),
    }
    
    context = {
        'title': 'Análisis de Rendimiento',
        'analytics_data': analytics_data,
        'date_range': {
            'from': date_from.isoformat(),
            'to': today.isoformat(),
            'days': days
        }
    }
    
    return render(request, 'daily_care/performance_analytics.html', context)


def _get_completion_trend(date_from, date_to):
    """Obtener tendencia de completación por día"""
    data = []
    current_date = date_from
    
    while current_date <= date_to:
        tasks = DailyTask.objects.filter(scheduled_date=current_date)
        total = tasks.count()
        completed = tasks.filter(status='completed').count()
        
        completion_rate = 0
        if total > 0:
            completion_rate = round((completed / total) * 100, 2)
        
        data.append({
            'date': current_date.isoformat(),
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': completion_rate
        })
        
        current_date += timedelta(days=1)
    
    return data


def _get_task_distribution(date_from, date_to):
    """Obtener distribución de tareas por tipo"""
    task_types = DailyTask.objects.filter(
        scheduled_date__gte=date_from,
        scheduled_date__lte=date_to
    ).values('task_type__name', 'task_type__color').annotate(
        count=Count('id')
    ).order_by('-count')
    
    return [
        {
            'name': item['task_type__name'],
            'count': item['count'],
            'color': item['task_type__color']
        }
        for item in task_types
    ]


def _get_veterinarian_performance(date_from, date_to):
    """Obtener rendimiento por veterinario"""
    vets = DailyTask.objects.filter(
        scheduled_date__gte=date_from,
        scheduled_date__lte=date_to,
        assigned_to__isnull=False
    ).values(
        'assigned_to__first_name',
        'assigned_to__last_name'
    ).annotate(
        total_tasks=Count('id'),
        completed_tasks=Count('id', filter=Q(status='completed'))
    ).order_by('-total_tasks')
    
    data = []
    for item in vets:
        name = f"{item['assigned_to__first_name']} {item['assigned_to__last_name']}"
        total = item['total_tasks']
        completed = item['completed_tasks']
        completion_rate = 0
        
        if total > 0:
            completion_rate = round((completed / total) * 100, 2)
        
        data.append({
            'name': name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': completion_rate
        })
    
    return data


def _get_delay_analysis(date_from, date_to):
    """Análisis de retrasos"""
    completed_tasks = DailyTask.objects.filter(
        scheduled_date__gte=date_from,
        scheduled_date__lte=date_to,
        status='completed',
        completed_at__isnull=False
    )
    
    delays = []
    for task in completed_tasks:
        scheduled_datetime = timezone.make_aware(
            datetime.combine(task.scheduled_date, task.scheduled_time)
        )
        delay_minutes = (task.completed_at - scheduled_datetime).total_seconds() / 60
        delays.append(delay_minutes)
    
    if not delays:
        return {
            'average_delay': 0,
            'on_time_percentage': 0,
            'distribution': []
        }
    
    # Distribución de retrasos
    distribution = {
        'early': len([d for d in delays if d < 0]),
        'on_time': len([d for d in delays if 0 <= d <= 15]),
        'slightly_late': len([d for d in delays if 15 < d <= 30]),
        'late': len([d for d in delays if 30 < d <= 60]),
        'very_late': len([d for d in delays if d > 60]),
    }
    
    return {
        'average_delay': round(sum(delays) / len(delays), 2),
        'on_time_percentage': round(
            ((distribution['early'] + distribution['on_time']) / len(delays)) * 100, 2
        ),
        'distribution': distribution
    }


def _get_workload_distribution(date_from, date_to):
    """Distribución de carga de trabajo por día de la semana"""
    weekday_counts = {}
    current_date = date_from
    
    while current_date <= date_to:
        weekday = current_date.weekday()  # 0=Monday, 6=Sunday
        weekday_name = current_date.strftime('%A')
        
        if weekday_name not in weekday_counts:
            weekday_counts[weekday_name] = {'total': 0, 'days': 0}
        
        daily_tasks = DailyTask.objects.filter(scheduled_date=current_date).count()
        weekday_counts[weekday_name]['total'] += daily_tasks
        weekday_counts[weekday_name]['days'] += 1
        
        current_date += timedelta(days=1)
    
    # Calcular promedio por día de la semana
    data = []
    for weekday, counts in weekday_counts.items():
        average = 0
        if counts['days'] > 0:
            average = round(counts['total'] / counts['days'], 2)
        
        data.append({
            'weekday': weekday,
            'average_tasks': average,
            'total_tasks': counts['total']
        })
    
    return data


def _get_peak_hours(date_from, date_to):
    """Obtener horas pico de actividad"""
    hour_counts = {}
    
    tasks = DailyTask.objects.filter(
        scheduled_date__gte=date_from,
        scheduled_date__lte=date_to
    )
    
    for task in tasks:
        hour = task.scheduled_time.hour
        if hour not in hour_counts:
            hour_counts[hour] = 0
        hour_counts[hour] += 1
    
    # Convertir a lista ordenada
    data = []
    for hour in range(24):
        count = hour_counts.get(hour, 0)
        data.append({
            'hour': f"{hour:02d}:00",
            'task_count': count
        })
    
    return data


@login_required
def analytics_api(request):
    """API para datos de análisis en tiempo real"""
    metric = request.GET.get('metric')
    days = int(request.GET.get('days', 7))
    
    today = date.today()
    date_from = today - timedelta(days=days)
    
    if metric == 'completion_trend':
        data = _get_completion_trend(date_from, today)
    elif metric == 'task_distribution':
        data = _get_task_distribution(date_from, today)
    elif metric == 'veterinarian_performance':
        data = _get_veterinarian_performance(date_from, today)
    elif metric == 'delay_analysis':
        data = _get_delay_analysis(date_from, today)
    else:
        return JsonResponse({'error': 'Métrica no válida'}, status=400)
    
    return JsonResponse({'data': data})

