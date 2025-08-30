from django import forms
from django.core.exceptions import ValidationError
from .models_discharge import PatientDischarge, DischargeDocument
from .models import Attention
from daily_care.models_evolution import HospitalizationAttention


class PatientDischargeForm(forms.ModelForm):
    """
    Formulario para el alta del paciente
    """
    
    class Meta:
        model = PatientDischarge
        fields = [
            'discharge_type',
            'discharge_observations',
            'hospitalization_attention'
        ]
        widgets = {
            'discharge_type': forms.Select(attrs={
                'class': 'form-select select2-enabled',
                'required': True
            }),
            'discharge_observations': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Ingrese observaciones sobre el motivo del alta médica (opcional)...',
                'maxlength': 1000
            }),
            'hospitalization_attention': forms.Select(attrs={
                'class': 'form-select select2-enabled'
            })
        }
        labels = {
            'discharge_type': 'Tipo de Alta *',
            'discharge_observations': 'Observaciones del Alta',
            'hospitalization_attention': 'Atención Hospitalaria Relacionada'
        }
        help_texts = {
            'discharge_type': 'Seleccione el tipo de alta médica',
            'discharge_observations': 'Motivo del alta médica (opcional)',
            'hospitalization_attention': 'Si el paciente tuvo atención hospitalaria, selecciónela aquí'
        }
    
    def __init__(self, *args, **kwargs):
        self.attention = kwargs.pop('attention', None)
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Configurar queryset para atención hospitalaria relacionada
        if self.attention:
            # Buscar atenciones hospitalarias para la misma mascota
            self.fields['hospitalization_attention'].queryset = HospitalizationAttention.objects.filter(
                patient=self.attention.pet,
                is_active=True
            ).order_by('-start_date')
            
            # Si no hay atenciones hospitalarias, ocultar el campo
            if not self.fields['hospitalization_attention'].queryset.exists():
                self.fields['hospitalization_attention'].widget = forms.HiddenInput()
        
        # Personalizar opciones de tipo de alta con descripciones
        self.fields['discharge_type'].choices = [
            ('', '--- Seleccione el tipo de alta ---'),
            ('NORMAL', 'Alta Normal - Paciente recuperado satisfactoriamente'),
            ('WITHDRAWAL', 'Alta por Retiro - Paciente retirado por el propietario'),
            ('DEATH', 'Alta por Fallecimiento - Paciente falleció durante la atención'),
        ]
    
    def clean_discharge_type(self):
        """
        Validar tipo de alta
        """
        discharge_type = self.cleaned_data.get('discharge_type')
        
        if not discharge_type:
            raise ValidationError("Debe seleccionar un tipo de alta.")
        
        return discharge_type
    
    def clean_discharge_observations(self):
        """
        Validar observaciones del alta
        """
        observations = self.cleaned_data.get('discharge_observations', '').strip()
        discharge_type = self.cleaned_data.get('discharge_type')
        
        # Para alta por fallecimiento, las observaciones son recomendadas
        if discharge_type == 'DEATH' and not observations:
            raise ValidationError(
                "Para alta por fallecimiento se recomienda incluir observaciones sobre las causas."
            )
        
        # Para alta por retiro, las observaciones son recomendadas
        if discharge_type == 'WITHDRAWAL' and not observations:
            raise ValidationError(
                "Para alta por retiro se recomienda incluir observaciones sobre los motivos."
            )
        
        return observations
    
    def clean(self):
        """
        Validación general del formulario
        """
        cleaned_data = super().clean()
        
        # Verificar que la atención no tenga ya un alta
        if self.attention and hasattr(self.attention, 'discharge'):
            raise ValidationError(
                "Esta atención ya tiene un alta registrada. No se puede dar de alta nuevamente."
            )
        
        return cleaned_data
    
    def save(self, commit=True):
        """
        Guardar el alta del paciente
        """
        discharge = super().save(commit=False)
        
        # Asignar atención y usuario
        if self.attention:
            discharge.attention = self.attention
        
        if self.user:
            discharge.discharged_by = self.user
        
        if commit:
            discharge.save()
        
        return discharge


class DischargeDocumentForm(forms.ModelForm):
    """
    Formulario para documentos de alta
    """
    
    class Meta:
        model = DischargeDocument
        fields = ['document_type', 'file_path']
        widgets = {
            'document_type': forms.Select(attrs={
                'class': 'form-select select2-enabled'
            }),
            'file_path': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.doc,.docx,.jpg,.jpeg,.png'
            })
        }
        labels = {
            'document_type': 'Tipo de Documento',
            'file_path': 'Archivo'
        }
    
    def __init__(self, *args, **kwargs):
        self.discharge = kwargs.pop('discharge', None)
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
    
    def save(self, commit=True):
        """
        Guardar documento de alta
        """
        document = super().save(commit=False)
        
        if self.discharge:
            document.discharge = self.discharge
        
        if self.user:
            document.created_by = self.user
        
        if commit:
            document.save()
        
        return document


class DischargeSearchForm(forms.Form):
    """
    Formulario para búsqueda de altas
    """
    
    SEARCH_FIELDS = [
        ('', '--- Buscar por ---'),
        ('pet_name', 'Nombre de la Mascota'),
        ('owner_name', 'Nombre del Propietario'),
        ('discharge_type', 'Tipo de Alta'),
        ('veterinarian', 'Veterinario'),
    ]
    
    search_field = forms.ChoiceField(
        choices=SEARCH_FIELDS,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select select2-enabled'
        }),
        label='Buscar por'
    )
    
    search_value = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese el valor a buscar...'
        }),
        label='Valor'
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='Fecha desde'
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        label='Fecha hasta'
    )
    
    discharge_type_filter = forms.ChoiceField(
        choices=[('', 'Todos los tipos')] + PatientDischarge.DISCHARGE_TYPES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select select2-enabled'
        }),
        label='Tipo de Alta'
    )

