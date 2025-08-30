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
            ).order_by('category__order', 'order', 'name')
            
            # Agrupar por categorías
            for parameter in parameters:
                category_name = parameter.category.name if parameter.category else 'General'
                
                if category_name not in self.categories:
                    self.categories[category_name] = {
                        'category': parameter.category,
                        'parameters': []
                    }
                
                self.categories[category_name]['parameters'].append(parameter)
                
                # Crear campo dinámico
                field_name = f'parameter_{parameter.id}'
                notes_field_name = f'notes_{parameter.id}'
                
                # Crear campo según el tipo
                if parameter.parameter_type == 'numeric':
                    widget_attrs = {
                        'class': 'form-control',
                        'placeholder': f'Valor en {parameter.get_display_unit()}' if parameter.unit else 'Valor'
                    }
                    
                    if parameter.normal_min:
                        widget_attrs['min'] = str(parameter.normal_min)
                    if parameter.normal_max:
                        widget_attrs['max'] = str(parameter.normal_max)
                    
                    if parameter.decimal_places and parameter.decimal_places > 0:
                        widget_attrs['step'] = '0.' + '0' * (parameter.decimal_places - 1) + '1'
                        self.fields[field_name] = forms.DecimalField(
                            label=parameter.name,
                            required=parameter.is_required,
                            max_digits=10,
                            decimal_places=parameter.decimal_places,
                            widget=forms.NumberInput(attrs=widget_attrs)
                        )
                    else:
                        self.fields[field_name] = forms.IntegerField(
                            label=parameter.name,
                            required=parameter.is_required,
                            widget=forms.NumberInput(attrs=widget_attrs)
                        )
                        
                elif parameter.parameter_type == 'selection':
                    choices = [('', '---------')]
                    if parameter.selection_options:
                        for option in parameter.selection_options.split(','):
                            option = option.strip()
                            choices.append((option, option))
                    
                    self.fields[field_name] = forms.ChoiceField(
                        label=parameter.name,
                        choices=choices,
                        required=parameter.is_required,
                        widget=forms.Select(attrs={'class': 'form-control'})
                    )
                    
                elif parameter.parameter_type == 'text':
                    self.fields[field_name] = forms.CharField(
                        label=parameter.name,
                        required=parameter.is_required,
                        widget=forms.TextInput(attrs={
                            'class': 'form-control',
                            'placeholder': f'Ingrese {parameter.name.lower()}'
                        })
                    )
                
                # Campo de notas para cada parámetro
                self.fields[notes_field_name] = forms.CharField(
                    required=False,
                    widget=forms.Textarea(attrs={
                        'class': 'form-control',
                        'rows': 2,
                        'placeholder': 'Observaciones adicionales'
                    })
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

