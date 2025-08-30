from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from datetime import datetime, date, timedelta
import json

from .models_evolution import (
    Clinic, HospitalizationAttention, IntrahospitalEvolutionSheet, HourlyEvent
)
from clients_pets.models import Pet
from accounts.models import User


@login_required
@require_http_methods(["GET"])
def evolution_dashboard(request):
    """
    Vista principal del módulo de Ficha de Evolución Intrahospitalaria
    """
    # Obtener las atenciones activas
    if request.user.is_superuser or request.user.role == 'admin':
        # Los administradores pueden ver todas las atenciones
        user_attentions = HospitalizationAttention.objects.filter(
            is_active=True
        ).select_related('patient', 'clinic', 'veterinarian', 'technician').order_by('-start_date')
    else:
        # Los usuarios normales solo ven sus atenciones asignadas
        user_attentions = HospitalizationAttention.objects.filter(
            Q(veterinarian=request.user) | Q(technician=request.user),
            is_active=True
        ).select_related('patient', 'clinic', 'veterinarian', 'technician').order_by('-start_date')
    
    # Obtener todas las clínicas para el modal de nueva atención
    clinics = Clinic.objects.all()
    
    # Obtener veterinarios y técnicos para el modal
    veterinarians = User.objects.filter(role='veterinarian', is_active=True)
    technicians = User.objects.filter(role='technician', is_active=True)
    
    # Obtener mascotas para el modal
    pets = Pet.objects.all()
    
    context = {
        'user_attentions': user_attentions,
        'clinics': clinics,
        'veterinarians': veterinarians,
        'technicians': technicians,
        'pets': pets,
    }
    
    return render(request, 'daily_care/evolution_dashboard.html', context)


@login_required
@require_http_methods(["GET"])
def evolution_sheet(request, attention_id=None):
    """
    Vista de la ficha de evolución intrahospitalaria para una atención específica
    """
    # Si no se proporciona attention_id, intentar obtenerlo de los parámetros GET
    if not attention_id:
        attention_id = request.GET.get('attention_id')
        if not attention_id:
            messages.error(request, "No se especificó una atención válida.")
            return redirect('daily_care:evolution_dashboard')
    
    # Verificar si es una atención clínica que necesita ser convertida
    clinical_attention_id = request.GET.get('attention_id')
    pet_id = request.GET.get('pet_id')
    veterinarian_id = request.GET.get('veterinarian_id')
    
    if clinical_attention_id and pet_id and veterinarian_id:
        # Importar modelos de atención clínica
        from clinical_records.models import Attention
        from clients_pets.models import Pet
        
        try:
            clinical_attention = Attention.objects.get(pk=clinical_attention_id)
            pet = Pet.objects.get(pk=pet_id)
            veterinarian = User.objects.get(pk=veterinarian_id)
            
            # Buscar o crear atención hospitalaria equivalente
            hospitalization_attention, created = HospitalizationAttention.objects.get_or_create(
                patient=pet,
                veterinarian=veterinarian,
                start_date=clinical_attention.date_time.date(),
                defaults={
                    'clinic': Clinic.objects.first(),  # Usar primera clínica disponible
                    'technician': veterinarian,  # Usar mismo veterinario como técnico por defecto
                    'is_active': True
                }
            )
            
            if created:
                messages.success(request, f"Se creó una nueva atención hospitalaria para {pet.name}")
            
            attention_id = hospitalization_attention.id
            
        except (Attention.DoesNotExist, Pet.DoesNotExist, User.DoesNotExist) as e:
            messages.error(request, f"Error al procesar la atención: {str(e)}")
            return redirect('daily_care:evolution_dashboard')
    
    attention = get_object_or_404(HospitalizationAttention, id=attention_id)
    
    # Verificar que el usuario tenga acceso a esta atención
    if not (attention.veterinarian == request.user or attention.technician == request.user or request.user.is_superuser):
        messages.error(request, "No tienes permisos para acceder a esta atención.")
        return redirect('daily_care:evolution_dashboard')
    
    # Obtener la fecha actual o la fecha especificada
    sheet_date = request.GET.get('date')
    if sheet_date:
        try:
            sheet_date = datetime.strptime(sheet_date, '%Y-%m-%d').date()
        except ValueError:
            sheet_date = date.today()
    else:
        # Si no se especifica fecha, buscar si ya existe una ficha para esta atención
        existing_sheet = IntrahospitalEvolutionSheet.objects.filter(attention=attention).first()
        if existing_sheet:
            sheet_date = existing_sheet.date
        else:
            sheet_date = date.today()
    
    # Obtener o crear la ficha de evolución para la fecha
    evolution_sheet, created = IntrahospitalEvolutionSheet.objects.get_or_create(
        attention=attention,
        date=sheet_date
    )
    
    # Obtener todos los eventos de la ficha agrupados por hora
    hourly_events = {}
    events = HourlyEvent.objects.filter(evolution_sheet=evolution_sheet).order_by('hour', 'execution_date_time')
    
    for event in events:
        if event.hour not in hourly_events:
            hourly_events[event.hour] = {
                'F': [],  # Fármacos/Procedimientos
                'P': [],  # Parámetros
                'N': []   # Notas Importantes
            }
        hourly_events[event.hour][event.event_type].append(event)
    
    # Crear estructura para las 24 horas
    hours_data = []
    for hour in range(24):
        hour_events = hourly_events.get(hour, {'F': [], 'P': [], 'N': []})
        hours_data.append({
            'hour': hour,
            'events': hour_events
        })
    
    # Buscar atención médica relacionada
    medical_attention = None
    medical_attention_duration = 0
    vital_signs_count = 0
    
    try:
        from clinical_records.models import Attention
        # Buscar atención médica por mascota y fecha cercana
        medical_attention = Attention.objects.filter(
            pet=attention.patient,
            created_at__date__lte=attention.start_date.date(),
            created_at__date__gte=attention.start_date.date() - timezone.timedelta(days=7)
        ).order_by('-created_at').first()
        
        if medical_attention:
            # Calcular duración de la atención médica
            if medical_attention.created_at:
                duration = timezone.now() - medical_attention.created_at
                medical_attention_duration = duration.days
            
            # Contar signos vitales
            vital_signs_count = medical_attention.vital_sign_readings.count()
    except ImportError:
        pass
    
    context = {
        'attention': attention,
        'evolution_sheet': evolution_sheet,
        'sheet_date': sheet_date,
        'hours_data': hours_data,
        'can_edit': attention.veterinarian == request.user or request.user.is_superuser,
        'can_register': attention.technician == request.user or request.user.is_superuser,
        'medical_attention': medical_attention,
        'medical_attention_duration': medical_attention_duration,
        'vital_signs_count': vital_signs_count,
    }
    
    return render(request, 'daily_care/evolution_sheet.html', context)


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def create_attention(request):
    """
    API para crear una nueva atención hospitalaria
    """
    try:
        data = json.loads(request.body)
        
        # Validar datos requeridos
        required_fields = ['patient_id', 'clinic_id', 'veterinarian_id', 'technician_id']
        for field in required_fields:
            if field not in data or not data[field]:
                return JsonResponse({'success': False, 'error': f'Campo requerido: {field}'})
        
        # Obtener los objetos relacionados
        patient = get_object_or_404(Pet, id=data['patient_id'])
        clinic = get_object_or_404(Clinic, id=data['clinic_id'])
        veterinarian = get_object_or_404(User, id=data['veterinarian_id'], role='veterinarian')
        technician = get_object_or_404(User, id=data['technician_id'], role='technician')
        
        # Crear la nueva atención
        attention = HospitalizationAttention.objects.create(
            patient=patient,
            clinic=clinic,
            veterinarian=veterinarian,
            technician=technician
        )
        
        return JsonResponse({
            'success': True,
            'attention_id': attention.id,
            'message': f'Atención creada exitosamente para {patient.name}'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Datos JSON inválidos'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def create_hourly_event(request, attention_id, hour):
    """
    API para crear un evento por hora
    """
    try:
        attention = get_object_or_404(HospitalizationAttention, id=attention_id)
        
        # Verificar permisos
        if not (attention.veterinarian == request.user or attention.technician == request.user or request.user.is_superuser):
            return JsonResponse({'success': False, 'error': 'Sin permisos para esta atención'})
        
        data = json.loads(request.body)
        
        # Validar datos requeridos
        if 'event_type' not in data or 'execution_date_time' not in data:
            return JsonResponse({'success': False, 'error': 'Campos requeridos: event_type, execution_date_time'})
        
        # Obtener la fecha de la ficha
        sheet_date = data.get('sheet_date', date.today().isoformat())
        if isinstance(sheet_date, str):
            sheet_date = datetime.strptime(sheet_date, '%Y-%m-%d').date()
        
        # Obtener o crear la ficha de evolución
        evolution_sheet, created = IntrahospitalEvolutionSheet.objects.get_or_create(
            attention=attention,
            date=sheet_date
        )
        
        # Parsear la fecha y hora de ejecución
        execution_datetime = datetime.fromisoformat(data['execution_date_time'].replace('Z', '+00:00'))
        
        # Crear el evento
        event_data = {
            'evolution_sheet': evolution_sheet,
            'hour': int(hour),
            'event_type': data['event_type'],
            'execution_date_time': execution_datetime,
            'notes': data.get('notes', ''),
            'assigned_by': request.user,
            'assigned_to': attention.technician if data['event_type'] in ['F', 'P'] else None,
        }
        
        # Agregar campos específicos según el tipo de evento
        if data['event_type'] == 'F':  # Fármaco/Procedimiento
            event_data.update({
                'drug_procedure_name': data.get('drug_procedure_name', ''),
                'dose': data.get('dose', ''),
                'ml': data.get('ml', ''),
                'via': data.get('via', ''),
                'rhythm': data.get('rhythm', ''),
                'days': data.get('days', ''),
            })
        elif data['event_type'] == 'P':  # Parámetro
            event_data.update({
                'parameter_name': data.get('parameter_name', ''),
                'value': data.get('value', ''),
            })
        
        # Si es un técnico registrando, marcar como registrado por él
        if request.user.role == 'technician':
            event_data['technician_registered'] = request.user
        
        event = HourlyEvent.objects.create(**event_data)
        
        return JsonResponse({
            'success': True,
            'event_id': event.id,
            'message': 'Evento creado exitosamente'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Datos JSON inválidos'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["GET"])
def get_hourly_events(request, attention_id, hour):
    """
    API para obtener los eventos de una hora específica
    """
    try:
        attention = get_object_or_404(HospitalizationAttention, id=attention_id)
        
        # Verificar permisos
        if not (attention.veterinarian == request.user or attention.technician == request.user or request.user.is_superuser):
            return JsonResponse({'success': False, 'error': 'Sin permisos para esta atención'})
        
        # Obtener la fecha de la ficha
        sheet_date = request.GET.get('date', date.today().isoformat())
        if isinstance(sheet_date, str):
            sheet_date = datetime.strptime(sheet_date, '%Y-%m-%d').date()
        
        # Obtener la ficha de evolución
        try:
            evolution_sheet = IntrahospitalEvolutionSheet.objects.get(
                attention=attention,
                date=sheet_date
            )
        except IntrahospitalEvolutionSheet.DoesNotExist:
            return JsonResponse({'success': True, 'events': []})
        
        # Obtener los eventos de la hora
        events = HourlyEvent.objects.filter(
            evolution_sheet=evolution_sheet,
            hour=int(hour)
        ).order_by('execution_date_time')
        
        events_data = []
        for event in events:
            event_data = {
                'id': event.id,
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
            
            events_data.append(event_data)
        
        return JsonResponse({'success': True, 'events': events_data})
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@csrf_exempt
@require_http_methods(["PUT"])
def update_hourly_event(request, event_id):
    """
    API para actualizar un evento por hora
    """
    try:
        event = get_object_or_404(HourlyEvent, id=event_id)
        attention = event.evolution_sheet.attention
        
        # Verificar permisos
        if not (attention.veterinarian == request.user or attention.technician == request.user or request.user.is_superuser):
            return JsonResponse({'success': False, 'error': 'Sin permisos para esta atención'})
        
        data = json.loads(request.body)
        
        # Actualizar campos básicos
        if 'notes' in data:
            event.notes = data['notes']
        
        if 'execution_date_time' in data:
            event.execution_date_time = datetime.fromisoformat(data['execution_date_time'].replace('Z', '+00:00'))
        
        # Actualizar campos específicos según el tipo
        if event.event_type == 'F':
            for field in ['drug_procedure_name', 'dose', 'ml', 'via', 'rhythm', 'days']:
                if field in data:
                    setattr(event, field, data[field])
        elif event.event_type == 'P':
            for field in ['parameter_name', 'value']:
                if field in data:
                    setattr(event, field, data[field])
        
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
def delete_hourly_event(request, event_id):
    """
    API para eliminar un evento por hora
    """
    try:
        event = get_object_or_404(HourlyEvent, id=event_id)
        attention = event.evolution_sheet.attention
        
        # Verificar permisos (solo veterinarios pueden eliminar)
        if not (attention.veterinarian == request.user or request.user.is_superuser):
            return JsonResponse({'success': False, 'error': 'Solo el veterinario puede eliminar eventos'})
        
        event.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Evento eliminado exitosamente'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["GET"])
def evolution_sheet_print(request, attention_id):
    """
    Vista para imprimir la ficha de evolución intrahospitalaria
    """
    attention = get_object_or_404(HospitalizationAttention, id=attention_id)
    
    # Verificar permisos
    if not (attention.veterinarian == request.user or attention.technician == request.user or request.user.is_superuser):
        messages.error(request, "No tienes permisos para acceder a esta atención.")
        return redirect('daily_care:evolution_dashboard')
    
    # Obtener la fecha especificada o la actual
    sheet_date = request.GET.get('date')
    if sheet_date:
        try:
            sheet_date = datetime.strptime(sheet_date, '%Y-%m-%d').date()
        except ValueError:
            sheet_date = date.today()
    else:
        sheet_date = date.today()
    
    # Obtener la ficha de evolución
    try:
        evolution_sheet = IntrahospitalEvolutionSheet.objects.get(
            attention=attention,
            date=sheet_date
        )
    except IntrahospitalEvolutionSheet.DoesNotExist:
        evolution_sheet = None
        hourly_events = {}
    else:
        # Obtener todos los eventos agrupados por hora
        hourly_events = {}
        events = HourlyEvent.objects.filter(evolution_sheet=evolution_sheet).order_by('hour', 'execution_date_time')
        
        for event in events:
            if event.hour not in hourly_events:
                hourly_events[event.hour] = {
                    'F': [],  # Fármacos/Procedimientos
                    'P': [],  # Parámetros
                    'N': []   # Notas Importantes
                }
            hourly_events[event.hour][event.event_type].append(event)
    
    # Crear estructura para las 24 horas
    hours_data = []
    for hour in range(24):
        hour_events = hourly_events.get(hour, {'F': [], 'P': [], 'N': []})
        hours_data.append({
            'hour': hour,
            'events': hour_events
        })
    
    context = {
        'attention': attention,
        'evolution_sheet': evolution_sheet,
        'sheet_date': sheet_date,
        'hours_data': hours_data,
    }
    
    return render(request, 'daily_care/evolution_sheet_print.html', context)

