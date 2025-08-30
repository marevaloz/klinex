from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.shortcuts import render
from django.db.models import Q, Count
from django.core.paginator import Paginator
from datetime import datetime, date

from .models_evolution import (
    Clinic, HospitalizationAttention, IntrahospitalEvolutionSheet, HourlyEvent
)
from clients_pets.models import Pet
from accounts.models import User


@login_required
@require_http_methods(["GET"])
def evolution_dashboard_table(request):
    """
    Vista de tabla para el módulo de Ficha de Evolución Intrahospitalaria
    """
    # Obtener las atenciones activas
    if request.user.is_superuser or request.user.role == 'admin':
        # Los administradores pueden ver todas las atenciones
        attentions = HospitalizationAttention.objects.filter(
            is_active=True
        ).select_related('patient', 'clinic', 'veterinarian', 'technician')
    else:
        # Los usuarios normales solo ven sus atenciones asignadas
        attentions = HospitalizationAttention.objects.filter(
            Q(veterinarian=request.user) | Q(technician=request.user),
            is_active=True
        ).select_related('patient', 'clinic', 'veterinarian', 'technician')
    
    # Filtros
    search = request.GET.get('search', '')
    clinic_filter = request.GET.get('clinic', '')
    veterinarian_filter = request.GET.get('veterinarian', '')
    status_filter = request.GET.get('status', '')
    
    # Aplicar filtros
    if search:
        attentions = attentions.filter(
            Q(patient__name__icontains=search) |
            Q(patient__species__icontains=search) |
            Q(patient__breed__icontains=search) |
            Q(veterinarian__first_name__icontains=search) |
            Q(veterinarian__last_name__icontains=search) |
            Q(clinic__name__icontains=search)
        )
    
    if clinic_filter:
        attentions = attentions.filter(clinic_id=clinic_filter)
    
    if veterinarian_filter:
        attentions = attentions.filter(veterinarian_id=veterinarian_filter)
    
    if status_filter:
        if status_filter == 'active':
            attentions = attentions.filter(is_active=True, end_date__isnull=True)
        elif status_filter == 'completed':
            attentions = attentions.filter(end_date__isnull=False)
        elif status_filter == 'cancelled':
            attentions = attentions.filter(is_active=False)
    
    # Ordenar por fecha de inicio descendente
    attentions = attentions.order_by('-start_date')
    
    # Paginación
    paginator = Paginator(attentions, 25)  # 25 atenciones por página
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Obtener datos para filtros
    clinics = Clinic.objects.all()
    veterinarians = User.objects.filter(role='veterinarian', is_active=True)
    
    # Opciones de estado (definidas manualmente ya que el modelo no las tiene)
    status_choices = [
        ('active', 'Activa'),
        ('completed', 'Completada'),
        ('cancelled', 'Cancelada'),
    ]
    
    context = {
        'page_obj': page_obj,
        'attentions': page_obj.object_list,
        'clinics': clinics,
        'veterinarians': veterinarians,
        'status_choices': status_choices,
        'current_search': search,
        'current_clinic': clinic_filter,
        'current_veterinarian': veterinarian_filter,
        'current_status': status_filter,
        'total_count': paginator.count,
    }
    
    return render(request, 'daily_care/evolution_dashboard_table.html', context)


@login_required
@require_http_methods(["GET"])
def evolution_dashboard_data(request):
    """
    API para obtener datos de evoluciones en formato JSON para DataTables
    """
    # Parámetros de DataTables
    draw = int(request.GET.get('draw', 1))
    start = int(request.GET.get('start', 0))
    length = int(request.GET.get('length', 10))
    search_value = request.GET.get('search[value]', '')
    
    # Obtener las atenciones activas
    if request.user.is_superuser or request.user.role == 'admin':
        attentions = HospitalizationAttention.objects.filter(
            is_active=True
        ).select_related('patient', 'clinic', 'veterinarian', 'technician')
    else:
        attentions = HospitalizationAttention.objects.filter(
            Q(veterinarian=request.user) | Q(technician=request.user),
            is_active=True
        ).select_related('patient', 'clinic', 'veterinarian', 'technician')
    
    # Aplicar búsqueda global
    if search_value:
        attentions = attentions.filter(
            Q(patient__name__icontains=search_value) |
            Q(patient__species__icontains=search_value) |
            Q(patient__breed__icontains=search_value) |
            Q(veterinarian__first_name__icontains=search_value) |
            Q(veterinarian__last_name__icontains=search_value) |
            Q(clinic__name__icontains=search_value)
        )
    
    # Contar total de registros
    total_records = attentions.count()
    
    # Aplicar paginación
    attentions = attentions.order_by('-start_date')[start:start + length]
    
    # Preparar datos para DataTables
    data = []
    for attention in attentions:
        # Calcular duración
        if attention.end_date:
            duration = (attention.end_date - attention.start_date).days
            duration_text = f"{duration} días"
        else:
            duration = (datetime.now().date() - attention.start_date).days
            duration_text = f"{duration} días (en curso)"
        
        # Obtener propietario principal
        primary_owner = attention.patient.get_primary_owner()
        owner_name = f"{primary_owner.first_name} {primary_owner.last_name}" if primary_owner else "Sin propietario"
        
        # Estado con badge (basado en is_active y end_date)
        if attention.is_active and not attention.end_date:
            status_badge = '<span class="badge bg-success">Activa</span>'
        elif not attention.is_active:
            status_badge = '<span class="badge bg-danger">Cancelada</span>'
        elif attention.end_date:
            status_badge = '<span class="badge bg-primary">Completada</span>'
        else:
            status_badge = '<span class="badge bg-secondary">Desconocido</span>'
        
        # Botones de acción
        from django.urls import reverse
        evolution_url = reverse('daily_care:evolution_sheet', kwargs={'attention_id': attention.id})
        actions = f'''
            <div class="btn-group" role="group">
                <a href="{evolution_url}" 
                   class="btn btn-sm btn-primary" title="Ver Evolución">
                    <i class="fas fa-eye"></i>
                </a>
                <a href="{evolution_url}" 
                   class="btn btn-sm btn-success" title="Editar">
                    <i class="fas fa-edit"></i>
                </a>
            </div>
        '''
        
        data.append([
            f'<div class="d-flex align-items-center">'
            f'<div class="avatar-sm me-2">'
            f'<div class="avatar-title bg-primary rounded-circle">{attention.patient.name[0].upper()}</div>'
            f'</div>'
            f'<div>'
            f'<h6 class="mb-0">{attention.patient.name}</h6>'
            f'<small class="text-muted">{attention.patient.species} - {attention.patient.breed}</small>'
            f'</div>'
            f'</div>',
            owner_name,
            f'<div>'
            f'<div class="fw-medium">{attention.veterinarian.first_name} {attention.veterinarian.last_name}</div>'
            f'<small class="text-muted">{attention.clinic.name}</small>'
            f'</div>',
            f'<div>'
            f'<div class="fw-medium">{attention.start_date.strftime("%d/%m/%Y")}</div>'
            f'<small class="text-muted">{duration_text}</small>'
            f'</div>',
            status_badge,
            actions
        ])
    
    return JsonResponse({
        'draw': draw,
        'recordsTotal': total_records,
        'recordsFiltered': total_records,
        'data': data
    })

