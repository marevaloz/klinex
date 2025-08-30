from django import forms
from django.db.models import Q
from .models import VitalSignParameter, VitalSignCategory, VitalSignReading

class DynamicVitalSignsForm(forms.Form):
    def __init__(self, attention=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.attention = attention
        self.categories = {}
        
        if attention and attention.pet:
            # Obtener parámetros para la especie de la mascota
            species = attention.pet.species
            parameters = VitalSignParameter.objects.filter(
                Q(species=species) | Q(species='all'),
                is_active=True
            ).order_by('order', 'name')
            
            # Agrupar por categorías
            for parameter in parameters:
                # Obtener categorías del parámetro
                param_categories = parameter.categories.all()
                
                if param_categories.exists():
                    for cat_rel in param_categories:
                        category = cat_rel.category
                        category_name = category.name
                        
                        if category_name not in self.categories:
                            self.categories[category_name] = {
                                'category': category,
                                'parameters': []
                            }
                        
                        self.categories[category_name]['parameters'].append(parameter)
                else:
                    # Si no tiene categoría, ponerlo en "General"
                    if 'General' not in self.categories:
                        self.categories['General'] = {
                            'category': None,
                            'parameters': []
                        }
                    self.categories['General']['parameters'].append(parameter)
                
                # Crear campo dinámico
                field_name = f'parameter_{parameter.id}'
                notes_field_name = f'notes_{parameter.id}'
                
                # Crear campo según el tipo
                if parameter.parameter_type == 'numeric':
                    # Construir placeholder con unidad y rango
                    unit_text = parameter.unit if parameter.unit else ''
                    range_text = ''
                    if parameter.normal_min and parameter.normal_max:
                        range_text = f' (Normal: {parameter.normal_min}-{parameter.normal_max})'
                    
                    widget_attrs = {
                        'class': 'form-control',
                        'placeholder': f'Valor{f" en {unit_text}" if unit_text else ""}{range_text}'
                    }
                    
                    if parameter.normal_min:
                        widget_attrs['min'] = str(parameter.normal_min)
                    if parameter.normal_max:
                        widget_attrs['max'] = str(parameter.normal_max)
                    
                    if parameter.decimal_places and parameter.decimal_places > 0:
                        widget_attrs['step'] = '0.' + '0' * (parameter.decimal_places - 1) + '1'
                        field = forms.DecimalField(
                            label=parameter.name,
                            required=parameter.is_required,
                            max_digits=10,
                            decimal_places=parameter.decimal_places,
                            widget=forms.NumberInput(attrs=widget_attrs),
                            error_messages={
                                'required': f'El campo {parameter.name} es obligatorio.',
                                'invalid': f'Ingrese un valor numérico válido para {parameter.name}.',
                                'min_value': f'El valor de {parameter.name} debe ser mayor o igual a {parameter.normal_min}.',
                                'max_value': f'El valor de {parameter.name} debe ser menor o igual a {parameter.normal_max}.'
                            }
                        )
                    else:
                        field = forms.IntegerField(
                            label=parameter.name,
                            required=parameter.is_required,
                            widget=forms.NumberInput(attrs=widget_attrs),
                            error_messages={
                                'required': f'El campo {parameter.name} es obligatorio.',
                                'invalid': f'Ingrese un número entero válido para {parameter.name}.',
                                'min_value': f'El valor de {parameter.name} debe ser mayor o igual a {parameter.normal_min}.',
                                'max_value': f'El valor de {parameter.name} debe ser menor o igual a {parameter.normal_max}.'
                            }
                        )
                    
                    # Agregar validaciones de rango
                    if parameter.normal_min:
                        field.min_value = parameter.normal_min
                    if parameter.normal_max:
                        field.max_value = parameter.normal_max
                        
                    self.fields[field_name] = field
                        
                elif parameter.parameter_type == 'select':
                    choices = [('', '---------')]
                    if parameter.options:
                        # Manejar tanto listas como strings
                        if isinstance(parameter.options, list):
                            for option in parameter.options:
                                choices.append((option, option))
                        else:
                            for option in parameter.options.split(','):
                                option = option.strip()
                                choices.append((option, option))
                    
                    self.fields[field_name] = forms.ChoiceField(
                        label=parameter.name,
                        choices=choices,
                        required=parameter.is_required,
                        widget=forms.Select(attrs={'class': 'form-control'}),
                        error_messages={
                            'required': f'Debe seleccionar una opción para {parameter.name}.',
                            'invalid_choice': f'Seleccione una opción válida para {parameter.name}.'
                        }
                    )
                    
                elif parameter.parameter_type == 'text':
                    self.fields[field_name] = forms.CharField(
                        label=parameter.name,
                        required=parameter.is_required,
                        max_length=200,
                        widget=forms.TextInput(attrs={
                            'class': 'form-control',
                            'placeholder': f'Ingrese {parameter.name.lower()}',
                            'maxlength': '200'
                        }),
                        error_messages={
                            'required': f'El campo {parameter.name} es obligatorio.',
                            'max_length': f'El valor de {parameter.name} no puede exceder 200 caracteres.'
                        }
                    )
                
                # Campo de notas para cada parámetro
                self.fields[notes_field_name] = forms.CharField(
                    label=f'Observación - {parameter.name}',
                    required=False,
                    max_length=500,
                    widget=forms.Textarea(attrs={
                        'class': 'form-control',
                        'rows': 3,
                        'placeholder': f'Observaciones adicionales sobre {parameter.name.lower()}',
                        'maxlength': '500'
                    }),
                    error_messages={
                        'max_length': f'Las observaciones para {parameter.name} no pueden exceder 500 caracteres.'
                    }
                )
    
    def save(self, user):
        """Guardar las lecturas de signos vitales"""
        saved_readings = []
        
        if not self.attention:
            return saved_readings
        
        for field_name, value in self.cleaned_data.items():
            if field_name.startswith('parameter_') and value:
                parameter_id = field_name.replace('parameter_', '')
                notes_field = f'notes_{parameter_id}'
                notes = self.cleaned_data.get(notes_field, '')
                
                try:
                    parameter = VitalSignParameter.objects.get(id=parameter_id)
                    
                    # Crear o actualizar lectura
                    reading, created = VitalSignReading.objects.update_or_create(
                        attention=self.attention,
                        parameter=parameter,
                        defaults={
                            'value': str(value),
                            'notes': notes,
                            'recorded_by': user
                        }
                    )
                    saved_readings.append(reading)
                    
                except VitalSignParameter.DoesNotExist:
                    continue
        
        return saved_readings


class VitalSignParameterForm(forms.Form):
    name = forms.CharField(max_length=100)
    unit = forms.CharField(max_length=20, required=False)
    
class VitalSignCategoryForm(forms.Form):
    name = forms.CharField(max_length=100)
    order = forms.IntegerField()

class VitalSignTemplateForm(forms.Form):
    name = forms.CharField(max_length=100)
    
class VitalSignReadingForm(forms.Form):
    value = forms.CharField(max_length=100)
