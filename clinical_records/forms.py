from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date
import json

from .models import Attention, FileAttachment, VitalSignTemplate, MedicalHistory, TreatmentPlan
from clients_pets.models import Pet
from accounts.models import User


class AttentionForm(forms.ModelForm):
    """
    Formulario para crear y editar atenciones médicas
    """
    
    class Meta:
        model = Attention
        fields = [
            'pet', 'attention_type', 'date_time', 'anamnesis', 'physical_examination',
            'diagnosis', 'treatment', 'notes', 'status',
            'veterinarian', 'next_appointment', 'reason'
        ]
        widgets = {
            'pet': forms.Select(attrs={
                'class': 'form-control select2-enabled select2-pet',
                'required': True
            }),
            'attention_type': forms.Select(attrs={
                'class': 'form-control select2-enabled'
            }),
            'date_time': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'reason': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Motivo de la consulta...'
            }),
            'anamnesis': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Historia clínica y síntomas reportados por el dueño...'
            }),
            'physical_examination': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Examen físico realizado...'
            }),
            'diagnosis': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Diagnóstico médico...'
            }),
            'treatment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Tratamiento prescrito...'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Observaciones adicionales...'
            }),
            'status': forms.Select(attrs={
                'class': 'form-control select2-enabled'
            }),
            'veterinarian': forms.Select(attrs={
                'class': 'form-control select2-enabled select2-veterinarian'
            }),
            'next_appointment': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
        }
        labels = {
            'pet': 'Mascota',
            'attention_type': 'Tipo de Atención',
            'date_time': 'Fecha y Hora',
            'reason': 'Motivo de Consulta',
            'anamnesis': 'Anamnesis',
            'physical_examination': 'Examen Físico',
            'diagnosis': 'Diagnóstico',
            'treatment': 'Tratamiento',
            'notes': 'Notas Adicionales',
            'status': 'Estado',
            'veterinarian': 'Veterinario',
            'next_appointment': 'Próxima Cita',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtrar solo mascotas activas y mostrar con RUT del dueño
        pets = Pet.objects.filter(is_active=True).order_by('name')
        pet_choices = []
        for pet in pets:
            primary_owner = pet.get_primary_owner()
            if primary_owner:
                display_text = f"{pet.name} - {primary_owner.rut_passport} ({primary_owner.first_name} {primary_owner.last_name})"
            else:
                display_text = f"{pet.name} - Sin dueño registrado"
            pet_choices.append((pet.id, display_text))
        
        self.fields['pet'].choices = [('', '---------')] + pet_choices
        
        # Filtrar solo veterinarios activos (corregir role)
        self.fields['veterinarian'].queryset = User.objects.filter(
            role__in=['admin', 'veterinarian'],
            is_active=True
        ).order_by('first_name', 'last_name')
        
        # Hacer algunos campos opcionales en el formulario
        self.fields['veterinarian'].required = False
        self.fields['next_appointment'].required = False
        
        # Establecer fecha por defecto
        if not self.instance.pk:
            self.fields['date_time'].initial = timezone.now()
    
    def clean_date_time(self):
        date_time_value = self.cleaned_data.get('date_time')
        # Permitir cualquier fecha y hora
        return date_time_value


class FileAttachmentForm(forms.ModelForm):
    """
    Formulario para subir archivos adjuntos a atenciones
    """
    
    class Meta:
        model = FileAttachment
        fields = ['file', 'description', 'file_type']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.jpg,.jpeg,.png,.doc,.docx'
            }),
            'description': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Descripción del archivo...'
            }),
            'file_type': forms.Select(attrs={
                'class': 'form-control'
            }),
        }
        labels = {
            'file': 'Archivo',
            'description': 'Descripción',
            'file_type': 'Tipo de Archivo',
        }
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Validar tamaño del archivo (máximo 10MB)
            if file.size > 10 * 1024 * 1024:
                raise ValidationError('El archivo no puede ser mayor a 10MB.')
            
            # Validar extensión
            allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.doc', '.docx']
            file_extension = file.name.lower().split('.')[-1]
            if f'.{file_extension}' not in allowed_extensions:
                raise ValidationError('Tipo de archivo no permitido.')
        
        return file


class VitalSignTemplateForm(forms.ModelForm):
    """
    Formulario para crear plantillas de signos vitales
    """
    
    class Meta:
        model = VitalSignTemplate
        fields = ['name', 'species', 'fields_config', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la plantilla'
            }),
            'species': forms.Select(attrs={
                'class': 'form-control'
            }),
            'fields_config': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 10,
                'placeholder': 'Campos de la plantilla en formato JSON...'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción de la plantilla...'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'name': 'Nombre',
            'species': 'Especie',
            'fields_config': 'Campos de la Plantilla',
            'description': 'Descripción',
            'is_active': 'Activa',
        }
    
    def clean_fields_config(self):
        fields_config = self.cleaned_data.get('fields_config')
        if fields_config:
            try:
                json.loads(fields_config)
            except json.JSONDecodeError:
                raise ValidationError('Los campos de la plantilla deben estar en formato JSON válido.')
        return fields_config


class MedicalHistoryForm(forms.ModelForm):
    """
    Formulario para agregar entradas al historial médico
    """
    
    class Meta:
        model = MedicalHistory
        fields = ['allergies', 'chronic_conditions', 'current_medications', 'vaccination_status', 'surgical_history', 'behavioral_notes', 'diet_restrictions']
        widgets = {
            'allergies': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Alergias conocidas...'
            }),
            'chronic_conditions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Condiciones crónicas...'
            }),
            'current_medications': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Medicamentos actuales...'
            }),
            'vaccination_status': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Estado de vacunación en formato JSON...'
            }),
            'surgical_history': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Historial quirúrgico...'
            }),
            'behavioral_notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas de comportamiento...'
            }),
            'diet_restrictions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Restricciones dietéticas...'
            }),
        }
        labels = {
            'allergies': 'Alergias',
            'chronic_conditions': 'Condiciones Crónicas',
            'current_medications': 'Medicamentos Actuales',
            'vaccination_status': 'Estado de Vacunación',
            'surgical_history': 'Historial Quirúrgico',
            'behavioral_notes': 'Notas de Comportamiento',
            'diet_restrictions': 'Restricciones Dietéticas',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class TreatmentPlanForm(forms.ModelForm):
    """
    Formulario para crear planes de tratamiento
    """
    
    class Meta:
        model = TreatmentPlan
        fields = ['start_date', 'end_date', 'objectives', 'medications', 'procedures', 'follow_up_schedule', 'special_instructions']
        widgets = {
            'start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'objectives': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Objetivos del tratamiento...'
            }),
            'medications': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Medicamentos en formato JSON...'
            }),
            'procedures': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Procedimientos en formato JSON...'
            }),
            'follow_up_schedule': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Cronograma de seguimiento en formato JSON...'
            }),
            'special_instructions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Instrucciones especiales...'
            }),
        }
        labels = {
            'start_date': 'Fecha de Inicio',
            'end_date': 'Fecha de Fin',
            'objectives': 'Objetivos',
            'medications': 'Medicamentos',
            'procedures': 'Procedimientos',
            'follow_up_schedule': 'Cronograma de Seguimiento',
            'special_instructions': 'Instrucciones Especiales',
        }


class AttentionSearchForm(forms.Form):
    """
    Formulario de búsqueda para atenciones médicas
    """
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Buscar por mascota, chip, diagnóstico...'
        }),
        label='Búsqueda'
    )
    
    attention_type = forms.ChoiceField(
        required=False,
        choices=[('', 'Todos los Tipos')] + Attention.ATTENTION_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Tipo de Atención'
    )
    
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'Todos los Estados')] + Attention.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Estado'
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='Fecha Desde'
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='Fecha Hasta'
    )
    
    veterinarian = forms.ModelChoiceField(
        required=False,
        queryset=User.objects.filter(
            role__in=['admin', 'veterinario'],
            is_active=True
        ).order_by('first_name', 'last_name'),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Veterinario',
        empty_label='Todos los Veterinarios'
    )



# Importar formularios de signos vitales dinámicos
from .forms_vital_signs import (
    VitalSignParameterForm, DynamicVitalSignsForm, VitalSignCategoryForm,
    VitalSignTemplateForm, VitalSignReadingForm
)

