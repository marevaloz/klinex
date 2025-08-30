from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from .models import Owner, Pet, PetOwnership, CustomFieldDefinition
import re

class OwnerForm(forms.ModelForm):
    """
    Formulario para crear y editar dueños
    """
    class Meta:
        model = Owner
        fields = [
            'rut_passport', 'first_name', 'last_name', 'email',
            'phone_primary', 'phone_secondary', 'address', 'commune',
            'emergency_contact_name', 'emergency_contact_phone', 'notes'
        ]
        widgets = {
            'rut_passport': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '12.345.678-9 o Pasaporte',
                'maxlength': 20
            }),
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombres'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Apellidos'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'correo@ejemplo.com'
            }),
            'phone_primary': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+56912345678'
            }),
            'phone_secondary': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+56987654321'
            }),
            'address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dirección completa'
            }),
            'commune': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Comuna'
            }),
            'emergency_contact_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del contacto de emergencia'
            }),
            'emergency_contact_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+56912345678'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas adicionales sobre el cliente...'
            }),
        }
        labels = {
            'rut_passport': 'RUT o Pasaporte',
            'first_name': 'Nombres',
            'last_name': 'Apellidos',
            'email': 'Email',
            'phone_primary': 'Teléfono Principal',
            'phone_secondary': 'Teléfono Secundario',
            'address': 'Dirección',
            'commune': 'Comuna',
            'emergency_contact_name': 'Contacto de Emergencia',
            'emergency_contact_phone': 'Teléfono de Emergencia',
            'notes': 'Notas',
        }
    
    def clean_rut_passport(self):
        rut_passport = self.cleaned_data.get('rut_passport')
        if rut_passport:
            # Verificar si ya existe otro dueño con el mismo RUT/Pasaporte
            existing_owner = Owner.objects.filter(
                rut_passport=rut_passport,
                is_active=True
            ).exclude(pk=self.instance.pk if self.instance else None).first()
            
            if existing_owner:
                raise ValidationError('Ya existe un cliente con este RUT/Pasaporte.')
        
        return rut_passport
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Verificar si ya existe otro dueño con el mismo email
            existing_owner = Owner.objects.filter(
                email=email,
                is_active=True
            ).exclude(pk=self.instance.pk if self.instance else None).first()
            
            if existing_owner:
                raise ValidationError('Ya existe un cliente con este email.')
        
        return email

class PetForm(forms.ModelForm):
    """
    Formulario para crear y editar mascotas
    """
    primary_owner = forms.ModelChoiceField(
        queryset=Owner.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Dueño Principal',
        help_text='Selecciona el dueño principal de la mascota'
    )
    
    class Meta:
        model = Pet
        fields = [
            'name', 'species', 'breed', 'color', 'date_of_birth', 'approx_age_years', 'approx_age_months',
            'gender', 'weight', 'distinctive_marks', 'chip_number', 'national_code',
            'photo', 'is_sterilized', 'sterilization_date', 'notes'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la mascota'
            }),
            'species': forms.Select(attrs={'class': 'form-control'}),
            'breed': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Raza de la mascota'
            }),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Color principal'
            }),
            'date_of_birth': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'approx_age_years': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Años',
                'min': '0',
                'max': '30'
            }),
            'approx_age_months': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Meses',
                'min': '0',
                'max': '11'
            }),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'weight': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Peso en kg',
                'step': '0.1',
                'min': '0'
            }),
            'distinctive_marks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Señales distintivas, cicatrices, marcas especiales...'
            }),
            'chip_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de microchip'
            }),
            'national_code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Código nacional de identificación'
            }),
            'photo': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
            'is_sterilized': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'sterilization_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas adicionales sobre la mascota...'
            }),
        }
        labels = {
            'name': 'Nombre',
            'species': 'Especie',
            'breed': 'Raza',
            'color': 'Color',
            'date_of_birth': 'Fecha de Nacimiento',
            'approx_age_years': 'Edad Aproximada (años)',
            'approx_age_months': 'Edad Aproximada (meses)',
            'gender': 'Sexo',
            'weight': 'Peso (kg)',
            'distinctive_marks': 'Señales Distintivas',
            'chip_number': 'Número de Chip',
            'national_code': 'Código Nacional',
            'photo': 'Foto',
            'is_sterilized': 'Esterilizado/Castrado',
            'sterilization_date': 'Fecha de Esterilización',
            'notes': 'Notas',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Si estamos editando una mascota existente, establecer el dueño principal
        if self.instance and self.instance.pk:
            primary_owner = self.instance.get_primary_owner()
            if primary_owner:
                self.fields['primary_owner'].initial = primary_owner
    
    def clean_chip_number(self):
        chip_number = self.cleaned_data.get('chip_number')
        if chip_number:
            # Verificar si ya existe otra mascota con el mismo chip
            existing_pet = Pet.objects.filter(
                chip_number=chip_number,
                is_active=True
            ).exclude(pk=self.instance.pk if self.instance else None).first()
            
            if existing_pet:
                raise ValidationError('Ya existe una mascota con este número de chip.')
        
        return chip_number
    
    def clean(self):
        cleaned_data = super().clean()
        date_of_birth = cleaned_data.get('date_of_birth')
        approx_age_years = cleaned_data.get('approx_age_years')
        approx_age_months = cleaned_data.get('approx_age_months')
        
        # Validar que se proporcione fecha de nacimiento O edad aproximada
        if not date_of_birth and not approx_age_years and not approx_age_months:
            raise ValidationError('Debe proporcionar la fecha de nacimiento o la edad aproximada.')
        
        if date_of_birth and (approx_age_years or approx_age_months):
            raise ValidationError('Proporcione solo la fecha de nacimiento O la edad aproximada, no ambas.')
        
        return cleaned_data

class PetOwnershipForm(forms.ModelForm):
    """
    Formulario para gestionar la relación entre mascotas y dueños
    """
    class Meta:
        model = PetOwnership
        fields = ['owner', 'relationship', 'is_primary', 'notes']
        widgets = {
            'owner': forms.Select(attrs={'class': 'form-control'}),
            'relationship': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Propietario, Cuidador, Familiar'
            }),
            'is_primary': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Notas sobre la relación...'
            }),
        }
        labels = {
            'owner': 'Dueño',
            'relationship': 'Tipo de Relación',
            'is_primary': 'Dueño Principal',
            'notes': 'Notas',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['owner'].queryset = Owner.objects.filter(is_active=True)

class OwnerSearchForm(forms.Form):
    """
    Formulario para búsqueda de dueños
    """
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Buscar por nombre, RUT, email o teléfono...',
            'autocomplete': 'off'
        }),
        label='Buscar Cliente'
    )

class PetSearchForm(forms.Form):
    """
    Formulario para búsqueda de mascotas
    """
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Buscar por nombre, raza, chip o dueño...',
            'autocomplete': 'off'
        }),
        label='Buscar Mascota'
    )
    
    species = forms.ChoiceField(
        choices=[('', 'Todas las especies')] + Pet.SPECIES_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Especie'
    )

class CustomFieldForm(forms.ModelForm):
    """
    Formulario para gestionar campos personalizados
    """
    class Meta:
        model = CustomFieldDefinition
        fields = ['name', 'field_type', 'model_name', 'is_required', 'default_value', 'options', 'is_active', 'order']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del campo'
            }),
            'field_type': forms.Select(attrs={'class': 'form-control'}),
            'model_name': forms.Select(attrs={'class': 'form-control'}),
            'is_required': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'default_value': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Valor por defecto'
            }),
            'options': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Para campos de selección, una opción por línea'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
        }
        labels = {
            'name': 'Nombre del Campo',
            'field_type': 'Tipo de Campo',
            'model_name': 'Modelo',
            'is_required': 'Campo Obligatorio',
            'default_value': 'Valor por Defecto',
            'options': 'Opciones',
            'is_active': 'Activo',
            'order': 'Orden',
        }
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if name:
            # Convertir a formato válido para campo de base de datos
            name = re.sub(r'[^a-zA-Z0-9_]', '_', name.lower())
            
            # Verificar que no exista otro campo con el mismo nombre
            existing_field = CustomFieldDefinition.objects.filter(
                name=name
            ).exclude(pk=self.instance.pk if self.instance else None).first()
            
            if existing_field:
                raise ValidationError('Ya existe un campo con este nombre.')
        
        return name

