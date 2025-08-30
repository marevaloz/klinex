from django import forms
from django.forms import inlineformset_factory
from .models_prescription import MedicalPrescription, PrescriptionItem
from .models import Attention


class MedicalPrescriptionForm(forms.ModelForm):
    """
    Formulario para crear/editar recetas médicas
    """
    
    class Meta:
        model = MedicalPrescription
        fields = [
            'validity_days',
            'general_observations'
        ]
        widgets = {
            'validity_days': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': '365',
                'value': '30'
            }),
            'general_observations': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Observaciones generales sobre la receta médica...'
            }),
        }
        labels = {
            'validity_days': 'Validez de la receta (días)',
            'general_observations': 'Observaciones Generales',
        }


class PrescriptionItemForm(forms.ModelForm):
    """
    Formulario para items individuales de la receta
    """
    
    class Meta:
        model = PrescriptionItem
        fields = [
            'medication_name',
            'concentration',
            'dosage',
            'frequency',
            'duration',
            'quantity',
            'administration_route',
            'special_instructions'
        ]
        widgets = {
            'medication_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Amoxicilina'
            }),
            'concentration': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 500mg, 250mg/5ml'
            }),
            'dosage': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 1 comprimido, 5ml'
            }),
            'frequency': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Cada 8 horas, 2 veces al día'
            }),
            'duration': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 7 días, 2 semanas'
            }),
            'quantity': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 21 comprimidos, 100ml'
            }),
            'administration_route': forms.Select(attrs={
                'class': 'form-control'
            }, choices=[
                ('', 'Seleccionar vía'),
                ('oral', 'Oral'),
                ('topica', 'Tópica'),
                ('subcutanea', 'Subcutánea'),
                ('intramuscular', 'Intramuscular'),
                ('intravenosa', 'Intravenosa'),
                ('oftálmica', 'Oftálmica'),
                ('ótica', 'Ótica'),
                ('rectal', 'Rectal'),
                ('inhalatoria', 'Inhalatoria'),
            ]),
            'special_instructions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Instrucciones especiales para este medicamento...'
            }),
        }
        labels = {
            'medication_name': 'Medicamento',
            'concentration': 'Concentración/Presentación',
            'dosage': 'Dosis',
            'frequency': 'Frecuencia',
            'duration': 'Duración',
            'quantity': 'Cantidad a Dispensar',
            'administration_route': 'Vía de Administración',
            'special_instructions': 'Instrucciones Especiales',
        }


# Formset para manejar múltiples medicamentos en una receta
PrescriptionItemFormSet = inlineformset_factory(
    MedicalPrescription,
    PrescriptionItem,
    form=PrescriptionItemForm,
    extra=1,
    min_num=1,
    validate_min=True,
    can_delete=True
)


class PrescriptionSearchForm(forms.Form):
    """
    Formulario para búsqueda de recetas
    """
    search_field = forms.ChoiceField(
        choices=[
            ('', 'Seleccionar campo'),
            ('prescription_number', 'Número de Receta'),
            ('pet_name', 'Nombre de Mascota'),
            ('owner_name', 'Nombre del Propietario'),
            ('medication', 'Medicamento'),
        ],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control select2'
        }),
        label='Buscar por'
    )
    
    search_value = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Escribir término de búsqueda'
        }),
        label='Valor de búsqueda'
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
    
    status = forms.ChoiceField(
        choices=[('', 'Todos los estados')] + MedicalPrescription.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control select2'
        }),
        label='Estado'
    )
    
    veterinarian = forms.ModelChoiceField(
        queryset=None,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control select2'
        }),
        label='Veterinario',
        empty_label='Todos los veterinarios'
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Cargar veterinarios
        from accounts.models import User
        self.fields['veterinarian'].queryset = User.objects.filter(
            role='veterinarian'
        ).order_by('first_name', 'last_name')


class PrescriptionValidationForm(forms.Form):
    """
    Formulario para validar recetas por QR
    """
    qr_data = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 10,
            'placeholder': 'Pegar aquí los datos del código QR...'
        }),
        label='Datos del Código QR'
    )
    
    prescription_number = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: RX202408001'
        }),
        label='Número de Receta (alternativo)'
    )

