from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from accounts.models import User

from accounts.decorators import role_required
from clients_pets.models import Pet
from .models import (
    Attention, VitalSignTemplate, MedicalHistory, TreatmentPlan, FileAttachment,
    VitalSignParameter, VitalSignCategory, VitalSignReading, VitalSignTemplateNew,
    VitalSignTemplateParameter
)
from .forms import AttentionForm, VitalSignTemplateForm, MedicalHistoryForm, TreatmentPlanForm, FileAttachmentForm


@login_required
@role_required(["admin", "veterinarian", "technical"])
def clinical_dashboard(request):
    context = {
        "title": "Dashboard Clínico"
    }
    return render(request, "clinical_records/dashboard.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical", "receptionist"])
def attentions_list(request):
    attentions = Attention.objects.all().order_by("-date_time")

    # Filtros
    pet_id = request.GET.get("pet")
    attention_type = request.GET.get("attention_type")
    status = request.GET.get("status")
    veterinarian_id = request.GET.get("veterinarian")

    if pet_id:
        attentions = attentions.filter(pet__id=pet_id)
    if attention_type:
        attentions = attentions.filter(attention_type=attention_type)
    if status:
        attentions = attentions.filter(status=status)
    if veterinarian_id:
        attentions = attentions.filter(veterinarian__id=veterinarian_id)

    context = {
        "title": "Listado de Atenciones",
        "attentions": attentions,
        "attention_types": Attention.ATTENTION_TYPE_CHOICES,
        "status_choices": Attention.STATUS_CHOICES,
        "veterinarians": User.objects.filter(role="veterinarian"),
    }
    return render(request, "clinical_records/attentions_list.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def attention_create(request, pet_id=None):
    from django.shortcuts import render, redirect, get_object_or_404
    import logging
    
    logger = logging.getLogger(__name__)
    logger.info(f"=== ATTENTION_CREATE INICIADO ===")
    logger.info(f"Método: {request.method}")
    logger.info(f"Pet ID: {pet_id}")
    logger.info(f"Usuario: {request.user}")
    
    pet = None
    if pet_id:
        pet = get_object_or_404(Pet, pk=pet_id)
        logger.info(f"Mascota encontrada: {pet.name} (ID: {pet.id})")

    if request.method == "POST":
        logger.info("=== PROCESANDO POST ===")
        logger.info(f"POST data: {dict(request.POST)}")
        
        form = AttentionForm(request.POST)
        logger.info(f"Formulario creado")
        
        if form.is_valid():
            logger.info("=== FORMULARIO VÁLIDO ===")
            logger.info(f"Datos limpios: {form.cleaned_data}")
            
            try:
                attention = form.save(commit=False)
                logger.info(f"Atención creada (sin guardar): {attention}")
                
                # Solo asignar veterinario si no se seleccionó uno en el formulario
                if not attention.veterinarian:
                    attention.veterinarian = request.user
                    logger.info(f"Veterinario asignado: {request.user}")
                
                attention.save()
                logger.info(f"=== ATENCIÓN GUARDADA EXITOSAMENTE ===")
                logger.info(f"ID de atención: {attention.id}")
                
                messages.success(request, "Atención registrada exitosamente.")
                return redirect("clinical_records:attention_detail", pk=attention.pk)
                
            except Exception as e:
                logger.error(f"=== ERROR AL GUARDAR ATENCIÓN ===")
                logger.error(f"Error: {str(e)}")
                logger.error(f"Tipo de error: {type(e)}")
                messages.error(request, f"Error al guardar la atención: {str(e)}")
        else:
            logger.error("=== FORMULARIO INVÁLIDO ===")
            logger.error(f"Errores del formulario: {form.errors}")
            logger.error(f"Errores no de campo: {form.non_field_errors()}")
            for field, errors in form.errors.items():
                logger.error(f"Campo '{field}': {errors}")
    else:
        logger.info("=== MÉTODO GET - MOSTRANDO FORMULARIO ===")
        initial_data = {
            "date_time": timezone.now().replace(second=0, microsecond=0),
            "status": "pending"
        }
        # Si viene pet_id, preseleccionar la mascota
        if pet:
            initial_data["pet"] = pet.id
            logger.info(f"Mascota preseleccionada: {pet.id}")
            
        form = AttentionForm(initial=initial_data)
        logger.info(f"Formulario inicial creado con datos: {initial_data}")

    context = {
        "title": "Registrar Nueva Atención",
        "form": form,
        "pet": pet
    }
    return render(request, "clinical_records/attention_form.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def attention_detail(request, pk):
    attention = get_object_or_404(Attention, pk=pk)
    
    # Obtener signos vitales registrados para esta atención
    vital_signs = attention.vital_sign_readings.all().order_by('parameter__name')
    
    context = {
        "title": "Detalle de Atención",
        "attention": attention,
        "vital_signs": vital_signs
    }
    return render(request, "clinical_records/attention_detail.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def attention_update(request, pk):
    attention = get_object_or_404(Attention, pk=pk)
    if request.method == "POST":
        form = AttentionForm(request.POST, instance=attention)
        if form.is_valid():
            form.save()
            messages.success(request, "Atención actualizada exitosamente.")
            return redirect("clinical_records:attention_detail", pk=attention.pk)
    else:
        form = AttentionForm(instance=attention)

    context = {
        "title": "Editar Atención",
        "form": form,
        "attention": attention
    }
    return render(request, "clinical_records/attention_form.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def medical_history_create(request, pet_id):
    pet = get_object_or_404(Pet, pk=pet_id)
    if request.method == "POST":
        form = MedicalHistoryForm(request.POST)
        if form.is_valid():
            medical_history = form.save(commit=False)
            medical_history.pet = pet
            medical_history.save()
            messages.success(request, "Historial médico creado exitosamente.")
            return redirect("clients_pets:pet_detail", pk=pet.pk)
    else:
        form = MedicalHistoryForm()

    context = {
        "title": f"Crear Historial Médico para {pet.name}",
        "form": form,
        "pet": pet
    }
    return render(request, "clinical_records/medical_history_form.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def medical_history_update(request, pet_id):
    pet = get_object_or_404(Pet, pk=pet_id)
    medical_history, created = MedicalHistory.objects.get_or_create(pet=pet)
    
    if request.method == "POST":
        form = MedicalHistoryForm(request.POST, instance=medical_history)
        if form.is_valid():
            form.save()
            messages.success(request, "Historial médico actualizado exitosamente.")
            return redirect("clients_pets:pet_detail", pk=pet.pk)
    else:
        form = MedicalHistoryForm(instance=medical_history)

    context = {
        "title": f"Editar Historial Médico de {pet.name}",
        "form": form,
        "pet": pet,
        "medical_history": medical_history
    }
    return render(request, "clinical_records/medical_history_edit.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def file_attachment_create(request, attention_id):
    attention = get_object_or_404(Attention, pk=attention_id)
    if request.method == "POST":
        form = FileAttachmentForm(request.POST, request.FILES)
        if form.is_valid():
            file_attachment = form.save(commit=False)
            file_attachment.attention = attention
            file_attachment.uploaded_by = request.user
            file_attachment.save()
            messages.success(request, "Archivo adjuntado exitosamente.")
            return redirect("clinical_records:attention_detail", pk=attention.pk)
    else:
        form = FileAttachmentForm()

    context = {
        "title": f"Adjuntar Archivo a Atención {attention.pk}",
        "form": form,
        "attention": attention
    }
    return render(request, "clinical_records/file_attachment_form.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def vital_signs_template_create(request):
    if request.method == "POST":
        form = VitalSignTemplateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Plantilla de signos vitales creada exitosamente.")
            return redirect("clinical_records:vital_signs_templates_list")
    else:
        form = VitalSignTemplateForm()

    context = {
        "title": "Crear Plantilla de Signos Vitales",
        "form": form
    }
    return render(request, "clinical_records/vital_signs_template_form.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def vital_signs_templates_list(request):
    templates = VitalSignTemplate.objects.all().order_by("species", "-created_at")
    context = {
        "title": "Plantillas de Signos Vitales",
        "templates": templates
    }
    return render(request, "clinical_records/vital_signs_templates_list.html", context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def get_vital_signs_template(request, species):
    template = get_object_or_404(VitalSignTemplate, species=species, is_active=True)
    return JsonResponse(template.fields_config)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def treatment_plan_create(request, attention_id):
    attention = get_object_or_404(Attention, pk=attention_id)
    if request.method == "POST":
        form = TreatmentPlanForm(request.POST)
        if form.is_valid():
            treatment_plan = form.save(commit=False)
            treatment_plan.attention = attention
            treatment_plan.save()
            messages.success(request, "Plan de tratamiento creado exitosamente.")
            return redirect("clinical_records:attention_detail", pk=attention.pk)
    else:
        form = TreatmentPlanForm()
    context = {
        "title": f"Crear Plan de Tratamiento para Atención {attention.pk}",
        "form": form,
        "attention": attention
    }
    return render(request, "clinical_records/treatment_plan_form.html", context)



# ===== VISTAS PARA SIGNOS VITALES DINÁMICOS =====

from .models import VitalSignParameter, VitalSignCategory, VitalSignReading, VitalSignTemplateNew
from .forms_vital_signs import (
    VitalSignParameterForm, DynamicVitalSignsForm, VitalSignCategoryForm,
    VitalSignTemplateForm
)


@login_required
@role_required(["admin", "veterinarian"])
def vital_signs_parameters_list(request):
    """Lista de parámetros de signos vitales"""
    parameters = VitalSignParameter.objects.all().order_by('order', 'name')
    
    # Filtros
    species = request.GET.get('species')
    parameter_type = request.GET.get('parameter_type')
    is_active = request.GET.get('is_active')
    
    if species:
        parameters = parameters.filter(species=species)
    if parameter_type:
        parameters = parameters.filter(parameter_type=parameter_type)
    if is_active:
        parameters = parameters.filter(is_active=is_active == 'true')
    
    context = {
        'title': 'Parámetros de Signos Vitales',
        'parameters': parameters,
        'species_choices': VitalSignParameter.SPECIES_CHOICES,
        'type_choices': VitalSignParameter.PARAMETER_TYPE_CHOICES,
    }
    return render(request, 'clinical_records/vital_signs_parameters_list.html', context)


@login_required
@role_required(["admin", "veterinarian"])
def vital_signs_parameter_create(request):
    """Crear nuevo parámetro de signo vital"""
    if request.method == 'POST':
        form = VitalSignParameterForm(request.POST)
        if form.is_valid():
            parameter = form.save(commit=False)
            parameter.created_by = request.user
            parameter.save()
            messages.success(request, f'Parámetro "{parameter.name}" creado exitosamente.')
            return redirect('clinical_records:vital_signs_parameters_list')
    else:
        form = VitalSignParameterForm()
    
    context = {
        'title': 'Crear Parámetro de Signo Vital',
        'form': form,
        'action': 'Crear'
    }
    return render(request, 'clinical_records/vital_signs_parameter_form.html', context)


@login_required
@role_required(["admin", "veterinarian"])
def vital_signs_parameter_edit(request, parameter_id):
    """Editar parámetro de signo vital"""
    parameter = get_object_or_404(VitalSignParameter, id=parameter_id)
    
    if request.method == 'POST':
        form = VitalSignParameterForm(request.POST, instance=parameter)
        if form.is_valid():
            form.save()
            messages.success(request, f'Parámetro "{parameter.name}" actualizado exitosamente.')
            return redirect('clinical_records:vital_signs_parameters_list')
    else:
        form = VitalSignParameterForm(instance=parameter)
    
    context = {
        'title': 'Editar Parámetro de Signo Vital',
        'form': form,
        'parameter': parameter,
        'action': 'Editar'
    }
    return render(request, 'clinical_records/vital_signs_parameter_form.html', context)


@login_required
@role_required(["admin", "veterinarian"])
def vital_signs_parameter_delete(request, parameter_id):
    """Eliminar parámetro de signo vital"""
    parameter = get_object_or_404(VitalSignParameter, id=parameter_id)
    
    if request.method == 'POST':
        parameter_name = parameter.name
        parameter.delete()
        messages.success(request, f'Parámetro "{parameter_name}" eliminado exitosamente.')
        return redirect('clinical_records:vital_signs_parameters_list')
    
    context = {
        'title': 'Eliminar Parámetro',
        'parameter': parameter
    }
    return render(request, 'clinical_records/vital_signs_parameter_delete.html', context)


@login_required
@role_required(["admin", "veterinarian"])
def vital_signs_categories_list(request):
    """Lista de categorías de signos vitales"""
    categories = VitalSignCategory.objects.all().order_by('order', 'name')
    
    context = {
        'title': 'Categorías de Signos Vitales',
        'categories': categories
    }
    return render(request, 'clinical_records/vital_signs_categories_list.html', context)


@login_required
@role_required(["admin", "veterinarian"])
def vital_signs_category_create(request):
    """Crear nueva categoría de signos vitales"""
    if request.method == 'POST':
        form = VitalSignCategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Categoría "{category.name}" creada exitosamente.')
            return redirect('clinical_records:vital_signs_categories_list')
    else:
        form = VitalSignCategoryForm()
    
    context = {
        'title': 'Crear Categoría de Signos Vitales',
        'form': form,
        'action': 'Crear'
    }
    return render(request, 'clinical_records/vital_signs_category_form.html', context)


@login_required
@role_required(["admin", "veterinarian", "technical"])
def attention_vital_signs(request, attention_id):
    """Vista para registrar signos vitales de una atención"""
    attention = get_object_or_404(Attention, id=attention_id)
    
    # Verificar permisos
    if request.user.role not in ['admin', 'veterinarian'] and attention.veterinarian != request.user:
        messages.error(request, 'No tienes permisos para editar esta atención.')
        return redirect('clinical_records:attention_detail', pk=attention.id)
    
    if request.method == 'POST':
        form = DynamicVitalSignsForm(attention, request.POST)
        if form.is_valid():
            saved_readings = form.save(request.user)
            messages.success(request, f'Se guardaron {len(saved_readings)} signos vitales exitosamente.')
            return redirect('clinical_records:attention_detail', pk=attention.id)
    else:
        form = DynamicVitalSignsForm(attention)
    
    context = {
        'title': f'Signos Vitales - {attention.pet.name}',
        'attention': attention,
        'form': form,
        'categories': form.categories if hasattr(form, 'categories') else {}
    }
    return render(request, 'clinical_records/attention_vital_signs.html', context)


@login_required
@role_required(["admin", "veterinarian"])
def vital_signs_templates_list(request):
    """Lista de plantillas de signos vitales"""
    templates = VitalSignTemplateNew.objects.all().order_by('name')
    
    # Filtros
    species = request.GET.get('species')
    is_active = request.GET.get('is_active')
    
    if species:
        templates = templates.filter(species=species)
    if is_active:
        templates = templates.filter(is_active=is_active == 'true')
    
    context = {
        'title': 'Plantillas de Signos Vitales',
        'templates': templates,
        'species_choices': VitalSignParameter.SPECIES_CHOICES,
    }
    return render(request, 'clinical_records/vital_signs_templates_list.html', context)


@login_required
@role_required(["admin", "veterinarian"])
def vital_signs_template_create(request):
    """Crear nueva plantilla de signos vitales"""
    if request.method == 'POST':
        form = VitalSignTemplateForm(request.POST)
        if form.is_valid():
            template = form.save(commit=False)
            template.created_by = request.user
            template.save()
            
            # Guardar parámetros seleccionados
            parameters = form.cleaned_data['parameters']
            for i, parameter in enumerate(parameters):
                VitalSignTemplateParameter.objects.create(
                    template=template,
                    parameter=parameter,
                    order_in_template=i
                )
            
            messages.success(request, f'Plantilla "{template.name}" creada exitosamente.')
            return redirect('clinical_records:vital_signs_templates_list')
    else:
        form = VitalSignTemplateForm()
    
    context = {
        'title': 'Crear Plantilla de Signos Vitales',
        'form': form,
        'action': 'Crear'
    }
    return render(request, 'clinical_records/vital_signs_template_form.html', context)


@login_required
@role_required(["admin", "veterinarian", "technical", "receptionist"])
def attention_vital_signs_view(request, attention_id):
    """Vista de solo lectura de signos vitales de una atención"""
    attention = get_object_or_404(Attention, id=attention_id)
    
    # Obtener signos vitales agrupados por categoría
    vital_signs_by_category = attention.get_vital_signs_by_category()
    vital_signs_summary = attention.get_vital_signs_summary()
    
    context = {
        'title': f'Signos Vitales - {attention.pet.name}',
        'attention': attention,
        'vital_signs_by_category': vital_signs_by_category,
        'vital_signs_summary': vital_signs_summary,
        'can_edit': request.user.role in ['admin', 'veterinarian'] or attention.veterinarian == request.user
    }
    return render(request, 'clinical_records/attention_vital_signs_view.html', context)


@login_required
@role_required(["admin", "veterinarian"])
@require_POST
def vital_signs_parameter_toggle_active(request, parameter_id):
    """Activar/desactivar parámetro de signo vital via AJAX"""
    parameter = get_object_or_404(VitalSignParameter, id=parameter_id)
    parameter.is_active = not parameter.is_active
    parameter.save()
    
    return JsonResponse({
        'success': True,
        'is_active': parameter.is_active,
        'message': f'Parámetro {"activado" if parameter.is_active else "desactivado"} exitosamente.'
    })


@login_required
@role_required(["admin", "veterinarian"])
def get_parameters_by_species(request):
    """API para obtener parámetros por especie"""
    species = request.GET.get('species', 'all')
    
    parameters = VitalSignParameter.objects.filter(
        Q(species=species) | Q(species='all'),
        is_active=True
    ).order_by('order', 'name')
    
    parameters_data = []
    for param in parameters:
        parameters_data.append({
            'id': param.id,
            'name': param.name,
            'type': param.parameter_type,
            'unit': param.get_display_unit(),
            'required': param.is_required,
            'options': param.options if param.parameter_type == 'select' else [],
            'min_value': param.min_value,
            'max_value': param.max_value,
            'normal_min': param.normal_min,
            'normal_max': param.normal_max,
            'decimal_places': param.decimal_places
        })
    
    return JsonResponse({
        'success': True,
        'parameters': parameters_data
    })


@login_required
@role_required(["admin", "veterinarian", "technical"])
def attention_vital_signs_history(request, attention_id):
    """Historial de cambios en signos vitales de una atención"""
    attention = get_object_or_404(Attention, id=attention_id)
    
    # Obtener todas las lecturas con historial de cambios
    readings = VitalSignReading.objects.filter(
        attention=attention
    ).select_related('parameter', 'recorded_by').order_by('-recorded_at')
    
    context = {
        'title': f'Historial de Signos Vitales - {attention.pet.name}',
        'attention': attention,
        'readings': readings
    }
    return render(request, 'clinical_records/attention_vital_signs_history.html', context)

