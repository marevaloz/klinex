from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
import json

from .models import Attention
from .models_discharge import PatientDischarge, DischargeDocument
from .forms_discharge import PatientDischargeForm, DischargeDocumentForm, DischargeSearchForm
from daily_care.models_evolution import HospitalizationAttention


@login_required
@require_http_methods(["GET", "POST"])
def patient_discharge(request, attention_id):
    """
    Vista para dar de alta a un paciente
    """
    attention = get_object_or_404(Attention, id=attention_id)
    
    # Verificar permisos
    if not (attention.veterinarian == request.user or request.user.is_superuser):
        messages.error(request, "No tienes permisos para dar de alta esta atención.")
        return redirect('clinical_records:attention_detail', pk=attention_id)
    
    # Verificar que la atención no tenga ya un alta
    if hasattr(attention, 'discharge'):
        messages.warning(request, "Esta atención ya tiene un alta registrada.")
        return redirect('clinical_records:discharge_detail', discharge_id=attention.discharge.id)
    
    if request.method == 'POST':
        form = PatientDischargeForm(
            request.POST,
            attention=attention,
            user=request.user
        )
        
        if form.is_valid():
            try:
                discharge = form.save()
                messages.success(
                    request,
                    f"Alta registrada exitosamente para {attention.pet.name}. "
                    f"Tipo: {discharge.get_discharge_type_display()}"
                )
                return redirect('clinical_records:discharge_detail', discharge_id=discharge.id)
            except Exception as e:
                messages.error(request, f"Error al registrar el alta: {str(e)}")
        else:
            messages.error(request, "Por favor corrija los errores en el formulario.")
    else:
        form = PatientDischargeForm(attention=attention, user=request.user)
    
    # Obtener información adicional para el contexto
    context = {
        'attention': attention,
        'form': form,
        'pet': attention.pet,
        'owner': attention.pet.get_primary_owner(),
        'veterinarian': attention.veterinarian,
        'attention_duration': _calculate_attention_duration(attention),
        'vital_signs_count': attention.vital_sign_readings.count(),
        'hospitalization_attention': _get_related_hospitalization(attention),
    }
    
    return render(request, 'clinical_records/patient_discharge.html', context)


@login_required
@require_http_methods(["GET"])
def discharge_detail(request, discharge_id):
    """
    Vista para ver el detalle de un alta
    """
    discharge = get_object_or_404(PatientDischarge, id=discharge_id)
    
    # Verificar permisos básicos
    if not (discharge.attention.veterinarian == request.user or 
            discharge.discharged_by == request.user or 
            request.user.is_superuser):
        messages.error(request, "No tienes permisos para ver este alta.")
        return redirect('clinical_records:attention_list')
    
    context = {
        'discharge': discharge,
        'attention': discharge.attention,
        'pet': discharge.attention.pet,
        'owner': discharge.attention.pet.get_primary_owner(),
        'documents': discharge.documents.all(),
        'can_edit': discharge.discharged_by == request.user or request.user.is_superuser,
    }
    
    return render(request, 'clinical_records/discharge_detail.html', context)


@login_required
@require_http_methods(["GET"])
def discharge_list(request):
    """
    Vista para listar todas las altas
    """
    # Formulario de búsqueda
    search_form = DischargeSearchForm(request.GET)
    
    # Queryset base
    if request.user.is_superuser:
        discharges = PatientDischarge.objects.all()
    else:
        # Los usuarios solo ven las altas que han dado o de atenciones que han atendido
        discharges = PatientDischarge.objects.filter(
            Q(discharged_by=request.user) | Q(attention__veterinarian=request.user)
        )
    
    # Aplicar filtros de búsqueda
    if search_form.is_valid():
        search_field = search_form.cleaned_data.get('search_field')
        search_value = search_form.cleaned_data.get('search_value')
        date_from = search_form.cleaned_data.get('date_from')
        date_to = search_form.cleaned_data.get('date_to')
        discharge_type_filter = search_form.cleaned_data.get('discharge_type_filter')
        
        if search_field and search_value:
            if search_field == 'pet_name':
                discharges = discharges.filter(attention__pet__name__icontains=search_value)
            elif search_field == 'owner_name':
                discharges = discharges.filter(
                    Q(attention__pet__owner__first_name__icontains=search_value) |
                    Q(attention__pet__owner__last_name__icontains=search_value)
                )
            elif search_field == 'veterinarian':
                discharges = discharges.filter(
                    Q(attention__veterinarian__first_name__icontains=search_value) |
                    Q(attention__veterinarian__last_name__icontains=search_value)
                )
        
        if date_from:
            discharges = discharges.filter(discharge_date__date__gte=date_from)
        
        if date_to:
            discharges = discharges.filter(discharge_date__date__lte=date_to)
        
        if discharge_type_filter:
            discharges = discharges.filter(discharge_type=discharge_type_filter)
    
    # Ordenar por fecha de alta descendente
    discharges = discharges.select_related(
        'attention__pet',
        'attention__veterinarian',
        'discharged_by'
    ).order_by('-discharge_date')
    
    # Paginación
    paginator = Paginator(discharges, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Estadísticas
    stats = _get_discharge_stats(discharges)
    
    context = {
        'page_obj': page_obj,
        'search_form': search_form,
        'stats': stats,
        'total_discharges': discharges.count(),
    }
    
    return render(request, 'clinical_records/discharge_list.html', context)


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def upload_discharge_document(request, discharge_id):
    """
    API para subir documentos de alta
    """
    try:
        discharge = get_object_or_404(PatientDischarge, id=discharge_id)
        
        # Verificar permisos
        if not (discharge.discharged_by == request.user or request.user.is_superuser):
            return JsonResponse({'success': False, 'error': 'Sin permisos'})
        
        form = DischargeDocumentForm(
            request.POST,
            request.FILES,
            discharge=discharge,
            user=request.user
        )
        
        if form.is_valid():
            document = form.save()
            return JsonResponse({
                'success': True,
                'document_id': document.id,
                'document_type': document.get_document_type_display(),
                'file_name': document.file_path.name,
                'message': 'Documento subido exitosamente'
            })
        else:
            return JsonResponse({
                'success': False,
                'errors': form.errors
            })
    
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["GET"])
def discharge_summary_pdf(request, discharge_id):
    """
    Generar PDF con resumen de alta
    """
    discharge = get_object_or_404(PatientDischarge, id=discharge_id)
    
    # Verificar permisos
    if not (discharge.attention.veterinarian == request.user or 
            discharge.discharged_by == request.user or 
            request.user.is_superuser):
        messages.error(request, "No tienes permisos para generar este PDF.")
        return redirect('clinical_records:discharge_detail', discharge_id=discharge_id)
    
    # Obtener signos vitales de la atención
    from .models import VitalSignReading
    vital_signs = VitalSignReading.objects.filter(attention=discharge.attention).select_related('parameter')
    
    # Obtener información de hospitalización si existe
    hospitalization_info = None
    hospitalization_events = []
    if discharge.hospitalization_attention:
        from daily_care.models_evolution import HourlyEvent, IntrahospitalEvolutionSheet
        
        # Obtener eventos de hospitalización
        evolution_sheets = IntrahospitalEvolutionSheet.objects.filter(
            attention=discharge.hospitalization_attention
        )
        
        hospitalization_events = HourlyEvent.objects.filter(
            evolution_sheet__in=evolution_sheets
        ).select_related('evolution_sheet').order_by('evolution_sheet__date', 'hour')
        
        # Obtener resumen de medicamentos y procedimientos
        drug_events = hospitalization_events.filter(event_type='F')
        parameter_events = hospitalization_events.filter(event_type='P')
        
        hospitalization_info = {
            'days': (discharge.discharge_date.date() - discharge.hospitalization_attention.start_date.date()).days,
            'evolution': f"Evolución hospitalaria registrada con {hospitalization_events.count()} eventos",
            'total_drugs': drug_events.count(),
            'total_parameters': parameter_events.count(),
            'start_date': discharge.hospitalization_attention.start_date,
            'end_date': discharge.discharge_date
        }
    else:
        # Buscar si existe una hospitalización relacionada por mascota y fecha
        try:
            related_hospitalization = HospitalizationAttention.objects.filter(
                patient=discharge.attention.pet,
                start_date__date__lte=discharge.attention.created_at.date(),
                end_date__isnull=True
            ).first()
            
            if related_hospitalization:
                discharge.hospitalization_attention = related_hospitalization
                discharge.save()
                
                # Repetir la lógica anterior
                evolution_sheets = IntrahospitalEvolutionSheet.objects.filter(
                    attention=related_hospitalization
                )
                
                hospitalization_events = HourlyEvent.objects.filter(
                    evolution_sheet__in=evolution_sheets
                ).select_related('evolution_sheet').order_by('evolution_sheet__date', 'hour')
                
                drug_events = hospitalization_events.filter(event_type='F')
                parameter_events = hospitalization_events.filter(event_type='P')
                
                hospitalization_info = {
                    'days': (discharge.discharge_date.date() - related_hospitalization.start_date.date()).days,
                    'evolution': f"Evolución hospitalaria registrada con {hospitalization_events.count()} eventos",
                    'total_drugs': drug_events.count(),
                    'total_parameters': parameter_events.count(),
                    'start_date': related_hospitalization.start_date,
                    'end_date': discharge.discharge_date
                }
        except:
            pass
    
    # Obtener productos y servicios (placeholder para futura implementación)
    products_services = []
    
    # Renderizar template para PDF
    context = {
        'discharge': discharge,
        'attention': discharge.attention,
        'pet': discharge.attention.pet,
        'owner': discharge.attention.pet.get_primary_owner(),
        'generated_date': timezone.now(),
        'vital_signs': vital_signs,
        'hospitalization_info': hospitalization_info,
        'hospitalization_events': hospitalization_events,
        'products_services': products_services,
        'attention_duration_days': discharge.duration_days,
    }
    
    return render(request, 'clinical_records/discharge_summary_pdf.html', context)


@login_required
@require_http_methods(["GET"])
def discharge_stats_api(request):
    """
    API para estadísticas de altas
    """
    try:
        # Filtrar por permisos del usuario
        if request.user.is_superuser:
            discharges = PatientDischarge.objects.all()
        else:
            discharges = PatientDischarge.objects.filter(
                Q(discharged_by=request.user) | Q(attention__veterinarian=request.user)
            )
        
        # Estadísticas por tipo de alta
        stats_by_type = {}
        for discharge_type, display_name in PatientDischarge.DISCHARGE_TYPES:
            count = discharges.filter(discharge_type=discharge_type).count()
            stats_by_type[discharge_type] = {
                'count': count,
                'display_name': display_name
            }
        
        # Estadísticas por mes (últimos 12 meses)
        monthly_stats = []
        for i in range(12):
            month_start = timezone.now().replace(day=1) - timedelta(days=30*i)
            month_end = month_start.replace(day=28) + timedelta(days=4)
            month_end = month_end - timedelta(days=month_end.day)
            
            count = discharges.filter(
                discharge_date__gte=month_start,
                discharge_date__lte=month_end
            ).count()
            
            monthly_stats.append({
                'month': month_start.strftime('%Y-%m'),
                'month_name': month_start.strftime('%B %Y'),
                'count': count
            })
        
        return JsonResponse({
            'success': True,
            'stats_by_type': stats_by_type,
            'monthly_stats': list(reversed(monthly_stats)),
            'total_discharges': discharges.count()
        })
    
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# Funciones auxiliares

def _calculate_attention_duration(attention):
    """
    Calcular duración de la atención
    """
    if attention.date_time:
        duration = timezone.now() - attention.date_time
        return {
            'days': duration.days,
            'hours': duration.seconds // 3600,
            'total_hours': duration.total_seconds() // 3600
        }
    return {'days': 0, 'hours': 0, 'total_hours': 0}


def _get_related_hospitalization(attention):
    """
    Obtener atención hospitalaria relacionada
    """
    try:
        return HospitalizationAttention.objects.filter(
            patient=attention.pet,
            start_date__date=attention.date_time.date()
        ).first()
    except:
        return None


def _get_discharge_stats(discharges_queryset):
    """
    Obtener estadísticas de altas
    """
    total = discharges_queryset.count()
    
    if total == 0:
        return {
            'total': 0,
            'normal': 0,
            'withdrawal': 0,
            'death': 0,
            'normal_percentage': 0,
            'withdrawal_percentage': 0,
            'death_percentage': 0,
        }
    
    normal_count = discharges_queryset.filter(discharge_type='NORMAL').count()
    withdrawal_count = discharges_queryset.filter(discharge_type='WITHDRAWAL').count()
    death_count = discharges_queryset.filter(discharge_type='DEATH').count()
    
    return {
        'total': total,
        'normal': normal_count,
        'withdrawal': withdrawal_count,
        'death': death_count,
        'normal_percentage': round((normal_count / total) * 100, 1),
        'withdrawal_percentage': round((withdrawal_count / total) * 100, 1),
        'death_percentage': round((death_count / total) * 100, 1),
    }

