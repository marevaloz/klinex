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
import qrcode
from io import BytesIO
import base64

from .models import Attention
from .models_prescription import MedicalPrescription, PrescriptionItem, PrescriptionValidation
from .forms_prescription import (
    MedicalPrescriptionForm, 
    PrescriptionItemFormSet, 
    PrescriptionSearchForm,
    PrescriptionValidationForm
)


@login_required
@require_http_methods(["GET", "POST"])
def create_prescription(request, attention_id):
    """
    Crear nueva receta médica para una atención
    """
    attention = get_object_or_404(Attention, id=attention_id)
    
    # Verificar permisos
    if not (attention.veterinarian == request.user or request.user.is_superuser):
        messages.error(request, "No tienes permisos para crear recetas para esta atención.")
        return redirect('clinical_records:attention_detail', attention_id=attention_id)
    
    if request.method == 'POST':
        form = MedicalPrescriptionForm(request.POST)
        formset = PrescriptionItemFormSet(request.POST)
        
        if form.is_valid() and formset.is_valid():
            # Crear la receta
            prescription = form.save(commit=False)
            prescription.attention = attention
            prescription.prescribed_by = request.user
            prescription.save()
            
            # Guardar los items
            formset.instance = prescription
            formset.save()
            
            messages.success(request, f"Receta {prescription.prescription_number} creada exitosamente.")
            return redirect('clinical_records:prescription_detail', prescription_id=prescription.id)
        else:
            messages.error(request, "Por favor corrige los errores en el formulario.")
    else:
        form = MedicalPrescriptionForm()
        formset = PrescriptionItemFormSet()
    
    context = {
        'form': form,
        'formset': formset,
        'attention': attention,
        'pet': attention.pet,
        'owner': attention.pet.get_primary_owner(),
    }
    
    return render(request, 'clinical_records/prescription_create.html', context)


@login_required
@require_http_methods(["GET"])
def prescription_detail(request, prescription_id):
    """
    Ver detalle de una receta médica
    """
    prescription = get_object_or_404(MedicalPrescription, id=prescription_id)
    
    # Verificar permisos
    if not (prescription.prescribed_by == request.user or 
            prescription.attention.veterinarian == request.user or 
            request.user.is_superuser):
        messages.error(request, "No tienes permisos para ver esta receta.")
        return redirect('clinical_records:prescription_list')
    
    # Generar código QR
    qr_data = prescription.get_qr_data()
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    # Convertir QR a imagen base64
    qr_img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    qr_img.save(buffer, format='PNG')
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    context = {
        'prescription': prescription,
        'attention': prescription.attention,
        'pet': prescription.attention.pet,
        'owner': prescription.attention.pet.get_primary_owner(),
        'qr_code': qr_base64,
        'qr_data': qr_data,
    }
    
    return render(request, 'clinical_records/prescription_detail.html', context)


@login_required
@require_http_methods(["GET"])
def prescription_list(request):
    """
    Listado de recetas médicas con filtros
    """
    form = PrescriptionSearchForm(request.GET)
    
    # Filtrar por permisos del usuario
    if request.user.is_superuser:
        prescriptions = MedicalPrescription.objects.all()
    else:
        prescriptions = MedicalPrescription.objects.filter(
            Q(prescribed_by=request.user) | Q(attention__veterinarian=request.user)
        )
    
    # Aplicar filtros
    if form.is_valid():
        search_field = form.cleaned_data.get('search_field')
        search_value = form.cleaned_data.get('search_value')
        date_from = form.cleaned_data.get('date_from')
        date_to = form.cleaned_data.get('date_to')
        status = form.cleaned_data.get('status')
        veterinarian = form.cleaned_data.get('veterinarian')
        
        if search_field and search_value:
            if search_field == 'prescription_number':
                prescriptions = prescriptions.filter(prescription_number__icontains=search_value)
            elif search_field == 'pet_name':
                prescriptions = prescriptions.filter(attention__pet__name__icontains=search_value)
            elif search_field == 'owner_name':
                prescriptions = prescriptions.filter(
                    Q(attention__pet__owners__first_name__icontains=search_value) |
                    Q(attention__pet__owners__last_name__icontains=search_value)
                )
            elif search_field == 'medication':
                prescriptions = prescriptions.filter(
                    prescription_items__medication_name__icontains=search_value
                ).distinct()
        
        if date_from:
            prescriptions = prescriptions.filter(prescription_date__date__gte=date_from)
        
        if date_to:
            prescriptions = prescriptions.filter(prescription_date__date__lte=date_to)
        
        if status:
            prescriptions = prescriptions.filter(status=status)
        
        if veterinarian:
            prescriptions = prescriptions.filter(prescribed_by=veterinarian)
    
    # Ordenar y paginar
    prescriptions = prescriptions.select_related(
        'attention__pet',
        'prescribed_by'
    ).prefetch_related(
        'attention__pet__owners',
        'prescription_items'
    ).order_by('-prescription_date')
    
    paginator = Paginator(prescriptions, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Estadísticas
    stats = _get_prescription_stats(prescriptions)
    
    context = {
        'form': form,
        'page_obj': page_obj,
        'prescriptions': page_obj,
        'stats': stats,
    }
    
    return render(request, 'clinical_records/prescription_list.html', context)


@login_required
@require_http_methods(["GET"])
def prescription_print(request, prescription_id):
    """
    Vista de impresión de receta médica
    """
    prescription = get_object_or_404(MedicalPrescription, id=prescription_id)
    
    # Verificar permisos
    if not (prescription.prescribed_by == request.user or 
            prescription.attention.veterinarian == request.user or 
            request.user.is_superuser):
        messages.error(request, "No tienes permisos para imprimir esta receta.")
        return redirect('clinical_records:prescription_list')
    
    # Generar código QR
    qr_data = prescription.get_qr_data()
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=8,
        border=2,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    # Convertir QR a imagen base64
    qr_img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    qr_img.save(buffer, format='PNG')
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    context = {
        'prescription': prescription,
        'attention': prescription.attention,
        'pet': prescription.attention.pet,
        'owner': prescription.attention.pet.get_primary_owner(),
        'qr_code': qr_base64,
        'generated_date': timezone.now(),
    }
    
    return render(request, 'clinical_records/prescription_print.html', context)


@login_required
@require_http_methods(["GET"])
def pet_prescriptions(request, pet_id):
    """
    Listado de recetas de una mascota específica
    """
    from clients_pets.models import Pet
    pet = get_object_or_404(Pet, id=pet_id)
    
    # Verificar permisos (propietario o veterinario)
    if not (request.user.is_superuser or 
            pet.owners.filter(id=request.user.id).exists() or
            request.user.role in ['veterinarian', 'technician']):
        messages.error(request, "No tienes permisos para ver las recetas de esta mascota.")
        return redirect('clients_pets:pet_detail', pet_id=pet_id)
    
    prescriptions = MedicalPrescription.objects.filter(
        attention__pet=pet
    ).select_related(
        'attention',
        'prescribed_by'
    ).prefetch_related(
        'prescription_items'
    ).order_by('-prescription_date')
    
    # Paginación
    paginator = Paginator(prescriptions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'pet': pet,
        'page_obj': page_obj,
        'prescriptions': page_obj,
        'total_prescriptions': prescriptions.count(),
    }
    
    return render(request, 'clinical_records/pet_prescriptions.html', context)


@login_required
@require_http_methods(["GET", "POST"])
def validate_prescription(request):
    """
    Validar receta médica por código QR
    """
    form = PrescriptionValidationForm()
    validation_result = None
    
    if request.method == 'POST':
        form = PrescriptionValidationForm(request.POST)
        
        if form.is_valid():
            qr_data = form.cleaned_data.get('qr_data')
            prescription_number = form.cleaned_data.get('prescription_number')
            
            try:
                if qr_data:
                    # Validar por datos QR
                    qr_json = json.loads(qr_data)
                    prescription_number = qr_json.get('prescription_number')
                    validation_hash = qr_json.get('hash')
                    
                    prescription = MedicalPrescription.objects.get(
                        prescription_number=prescription_number
                    )
                    
                    # Verificar hash
                    if prescription.validation_hash == validation_hash:
                        validation_result = {
                            'is_valid': True,
                            'prescription': prescription,
                            'qr_data': qr_json
                        }
                    else:
                        validation_result = {
                            'is_valid': False,
                            'error': 'Hash de validación no coincide. Posible falsificación.'
                        }
                
                elif prescription_number:
                    # Validar solo por número
                    prescription = MedicalPrescription.objects.get(
                        prescription_number=prescription_number
                    )
                    validation_result = {
                        'is_valid': True,
                        'prescription': prescription,
                        'warning': 'Validación solo por número. Se recomienda usar código QR.'
                    }
                
                # Registrar validación
                if validation_result and validation_result.get('prescription'):
                    PrescriptionValidation.objects.create(
                        prescription=validation_result['prescription'],
                        ip_address=request.META.get('REMOTE_ADDR', ''),
                        user_agent=request.META.get('HTTP_USER_AGENT', ''),
                        is_valid=validation_result['is_valid'],
                        validation_notes=validation_result.get('error', '')
                    )
                
            except MedicalPrescription.DoesNotExist:
                validation_result = {
                    'is_valid': False,
                    'error': 'Receta no encontrada en el sistema.'
                }
            except json.JSONDecodeError:
                validation_result = {
                    'is_valid': False,
                    'error': 'Formato de código QR inválido.'
                }
            except Exception as e:
                validation_result = {
                    'is_valid': False,
                    'error': f'Error en la validación: {str(e)}'
                }
    
    context = {
        'form': form,
        'validation_result': validation_result,
    }
    
    return render(request, 'clinical_records/prescription_validate.html', context)


@login_required
@require_http_methods(["POST"])
def update_prescription_status(request, prescription_id):
    """
    Actualizar estado de una receta médica
    """
    prescription = get_object_or_404(MedicalPrescription, id=prescription_id)
    
    # Verificar permisos
    if not (prescription.prescribed_by == request.user or request.user.is_superuser):
        return JsonResponse({'success': False, 'error': 'Sin permisos'})
    
    try:
        new_status = request.POST.get('status')
        if new_status in dict(MedicalPrescription.STATUS_CHOICES):
            prescription.status = new_status
            prescription.save()
            
            return JsonResponse({
                'success': True,
                'message': f'Estado actualizado a {prescription.get_status_display()}'
            })
        else:
            return JsonResponse({'success': False, 'error': 'Estado inválido'})
    
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


# Funciones auxiliares

def _get_prescription_stats(prescriptions_queryset):
    """
    Obtener estadísticas de recetas
    """
    total = prescriptions_queryset.count()
    active = prescriptions_queryset.filter(status='ACTIVE').count()
    dispensed = prescriptions_queryset.filter(status='DISPENSED').count()
    expired = prescriptions_queryset.filter(status='EXPIRED').count()
    
    # Recetas del mes actual
    current_month = timezone.now().replace(day=1)
    this_month = prescriptions_queryset.filter(
        prescription_date__gte=current_month
    ).count()
    
    return {
        'total': total,
        'active': active,
        'dispensed': dispensed,
        'expired': expired,
        'this_month': this_month,
    }

