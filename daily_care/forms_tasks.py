from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from datetime import date, time, datetime, timedelta

from .models import DailyTask, TaskType, TaskTemplate, TaskExecution
from clients_pets.models import Pet
from clinical_records.models import Attention

User = get_user_model()


class QuickTaskForm(forms.ModelForm):
    """
    Formulario simplificado para crear tareas rápidamente
    """
    
    class Meta:
        model = DailyTask
        fields = [
            'pet', 'task_type', 'title', 'scheduled_date', 'scheduled_time',
            'assigned_to', 'priority', 'is_critical'
        ]
        
        widgets = {
            'pet': forms.Select(attrs={
                'class': 'form-select form-select-sm',
                'required': True
            }),
            'task_type': forms.Select(attrs={
                'class': 'form-select form-select-sm',
                'required': True
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control form-control-sm',
                'placeholder': 'Título de la tarea',
                'required': True
            }),
            'scheduled_date': forms.DateInput(attrs={
                'class': 'form-control form-control-sm',
                'type': 'date',
                'required': True
            }),
            'scheduled_time': forms.TimeInput(attrs={
                'class': 'form-control form-control-sm',
                'type': 'time',
                'required': True
            }),
            'assigned_to': forms.Select(attrs={
                'class': 'form-select form-select-sm'
            }),
            'priority': forms.Select(attrs={
                'class': 'form-select form-select-sm'
            }),
            'is_critical': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Filtrar mascotas activas
        self.fields['pet'].queryset = Pet.objects.filter(is_active=True).order_by('name')
        
        # Filtrar tipos de tareas activos
        self.fields['task_type'].queryset = TaskType.objects.filter(is_active=True).order_by('order', 'name')
        
        # Filtrar usuarios asignables
        self.fields['assigned_to'].queryset = User.objects.filter(
            is_active=True,
            role__in=['veterinarian', 'technician', 'admin']
        ).order_by('first_name', 'last_name')
        
        self.fields['assigned_to'].required = False
        self.fields['assigned_to'].empty_label = "Sin asignar"
        
        # Configurar fecha mínima
        self.fields['scheduled_date'].widget.attrs['min'] = date.today().strftime('%Y-%m-%d')
        
        # Valores por defecto
        self.fields['scheduled_date'].initial = date.today()
        self.fields['priority'].initial = 'normal'

    def save(self, commit=True):
        task = super().save(commit=False)
        
        # Configurar valores por defecto
        if not task.description:
            task.description = f"Tarea: {task.title}"
        
        if not task.estimated_duration:
            task.estimated_duration = 30  # 30 minutos por defecto
        
        if not task.alert_before_minutes:
            task.alert_before_minutes = 30  # Alertar 30 minutos antes
        
        if commit:
            task.save()
        
        return task


class TaskFromTemplateForm(forms.Form):
    """
    Formulario para crear tareas desde plantillas
    """
    template = forms.ModelChoiceField(
        label='Plantilla',
        queryset=TaskTemplate.objects.none(),
        widget=forms.Select(attrs={
            'class': 'form-select',
            'required': True
        }),
        help_text='Seleccione una plantilla predefinida'
    )
    
    pet = forms.ModelChoiceField(
        label='Mascota',
        queryset=Pet.objects.none(),
        widget=forms.Select(attrs={
            'class': 'form-select',
            'required': True
        })
    )
    
    scheduled_date = forms.DateField(
        label='Fecha programada',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'required': True
        })
    )
    
    scheduled_time = forms.TimeField(
        label='Hora programada',
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time',
            'required': True
        })
    )
    
    assigned_to = forms.ModelChoiceField(
        label='Asignado a',
        queryset=User.objects.none(),
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False,
        empty_label="Sin asignar"
    )
    
    repeat_frequency = forms.ChoiceField(
        label='Frecuencia de repetición',
        choices=[
            ('once', 'Una vez'),
            ('daily', 'Diario'),
            ('weekly', 'Semanal'),
            ('monthly', 'Mensual'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        initial='once'
    )
    
    repeat_until = forms.DateField(
        label='Repetir hasta',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        required=False,
        help_text='Solo para tareas recurrentes'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtrar plantillas activas
        self.fields['template'].queryset = TaskTemplate.objects.filter(is_active=True).order_by('task_type__name', 'name')
        
        # Filtrar mascotas activas
        self.fields['pet'].queryset = Pet.objects.filter(is_active=True).order_by('name')
        
        # Filtrar usuarios asignables
        self.fields['assigned_to'].queryset = User.objects.filter(
            is_active=True,
            role__in=['veterinarian', 'technician', 'admin']
        ).order_by('first_name', 'last_name')
        
        # Configurar fecha mínima
        self.fields['scheduled_date'].widget.attrs['min'] = date.today().strftime('%Y-%m-%d')
        self.fields['repeat_until'].widget.attrs['min'] = date.today().strftime('%Y-%m-%d')
        
        # Valores por defecto
        self.fields['scheduled_date'].initial = date.today()

    def clean(self):
        cleaned_data = super().clean()
        repeat_frequency = cleaned_data.get('repeat_frequency')
        repeat_until = cleaned_data.get('repeat_until')
        scheduled_date = cleaned_data.get('scheduled_date')
        
        # Validar fecha de repetición
        if repeat_frequency != 'once' and not repeat_until:
            raise ValidationError('Debe especificar una fecha límite para tareas recurrentes.')
        
        if repeat_until and scheduled_date and repeat_until < scheduled_date:
            raise ValidationError('La fecha límite no puede ser anterior a la fecha programada.')
        
        return cleaned_data


class TaskExecutionForm(forms.ModelForm):
    """
    Formulario para registrar la ejecución de una tarea
    """
    
    class Meta:
        model = TaskExecution
        fields = [
            'result', 'notes', 'actual_duration', 'medication_administered',
            'dosage', 'administration_route', 'vital_signs_notes',
            'behavioral_notes', 'next_action_required', 'next_action_notes'
        ]
        
        widgets = {
            'result': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Observaciones sobre la ejecución de la tarea...'
            }),
            'actual_duration': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Minutos'
            }),
            'medication_administered': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Detalles del medicamento o tratamiento aplicado'
            }),
            'dosage': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dosis administrada'
            }),
            'administration_route': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Oral, intravenosa, intramuscular, etc.'
            }),
            'vital_signs_notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Observaciones sobre signos vitales'
            }),
            'behavioral_notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Observaciones sobre el comportamiento del animal'
            }),
            'next_action_required': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'next_action_notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Instrucciones para el siguiente paso del tratamiento'
            }),
        }

    def __init__(self, *args, **kwargs):
        self.task = kwargs.pop('task', None)
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Hacer campos opcionales según el tipo de tarea
        if self.task and self.task.task_type:
            task_type_name = self.task.task_type.name.lower()
            
            # Si no es una tarea de medicamento, hacer opcionales los campos de medicación
            if 'medicamento' not in task_type_name and 'medicina' not in task_type_name:
                self.fields['medication_administered'].required = False
                self.fields['dosage'].required = False
                self.fields['administration_route'].required = False

    def save(self, commit=True):
        execution = super().save(commit=False)
        
        if self.task:
            execution.task = self.task
        
        if self.user:
            execution.executed_by = self.user
        
        execution.executed_at = datetime.now()
        
        if commit:
            execution.save()
            
            # Actualizar el estado de la tarea
            if self.task:
                self.task.mark_as_completed(self.user, execution.notes)
        
        return execution


class BulkTaskActionForm(forms.Form):
    """
    Formulario para acciones en lote sobre tareas
    """
    ACTION_CHOICES = [
        ('complete', 'Marcar como completadas'),
        ('cancel', 'Cancelar'),
        ('reschedule', 'Reprogramar'),
        ('reassign', 'Reasignar'),
        ('delete', 'Eliminar'),
    ]
    
    action = forms.ChoiceField(
        label='Acción',
        choices=ACTION_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    selected_tasks = forms.CharField(
        widget=forms.HiddenInput(),
        required=True
    )
    
    # Campos condicionales para diferentes acciones
    new_date = forms.DateField(
        label='Nueva fecha',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        required=False
    )
    
    new_time = forms.TimeField(
        label='Nueva hora',
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time'
        }),
        required=False
    )
    
    new_assigned_to = forms.ModelChoiceField(
        label='Nuevo asignado',
        queryset=User.objects.none(),
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False,
        empty_label="Sin asignar"
    )
    
    notes = forms.CharField(
        label='Notas',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Notas sobre la acción realizada...'
        }),
        required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtrar usuarios asignables
        self.fields['new_assigned_to'].queryset = User.objects.filter(
            is_active=True,
            role__in=['veterinarian', 'technician', 'admin']
        ).order_by('first_name', 'last_name')
        
        # Configurar fecha mínima
        self.fields['new_date'].widget.attrs['min'] = date.today().strftime('%Y-%m-%d')

    def clean_selected_tasks(self):
        selected_tasks = self.cleaned_data.get('selected_tasks')
        if selected_tasks:
            try:
                task_ids = [int(id) for id in selected_tasks.split(',')]
                if not task_ids:
                    raise ValidationError('Debe seleccionar al menos una tarea.')
                return task_ids
            except ValueError:
                raise ValidationError('IDs de tarea inválidos.')
        
        raise ValidationError('Debe seleccionar al menos una tarea.')

    def clean(self):
        cleaned_data = super().clean()
        action = cleaned_data.get('action')
        
        # Validaciones específicas por acción
        if action == 'reschedule':
            if not cleaned_data.get('new_date') or not cleaned_data.get('new_time'):
                raise ValidationError('Debe especificar nueva fecha y hora para reprogramar.')
        
        elif action == 'reassign':
            if not cleaned_data.get('new_assigned_to'):
                raise ValidationError('Debe especificar a quién reasignar las tareas.')
        
        return cleaned_data


class TaskFilterForm(forms.Form):
    """
    Formulario avanzado para filtrar tareas
    """
    search = forms.CharField(
        label='Buscar',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Buscar por título, descripción o mascota...'
        }),
        required=False
    )
    
    pet = forms.ModelChoiceField(
        label='Mascota',
        queryset=Pet.objects.none(),
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False,
        empty_label="Todas las mascotas"
    )
    
    task_type = forms.ModelChoiceField(
        label='Tipo de tarea',
        queryset=TaskType.objects.none(),
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False,
        empty_label="Todos los tipos"
    )
    
    assigned_to = forms.ModelChoiceField(
        label='Asignado a',
        queryset=User.objects.none(),
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False,
        empty_label="Todos los usuarios"
    )
    
    status = forms.ChoiceField(
        label='Estado',
        choices=[('', 'Todos los estados')] + DailyTask.STATUS_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False
    )
    
    priority = forms.ChoiceField(
        label='Prioridad',
        choices=[('', 'Todas las prioridades')] + DailyTask.PRIORITY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False
    )
    
    date_from = forms.DateField(
        label='Desde',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        required=False
    )
    
    date_to = forms.DateField(
        label='Hasta',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        required=False
    )
    
    is_critical = forms.BooleanField(
        label='Solo tareas críticas',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        required=False
    )
    
    is_overdue = forms.BooleanField(
        label='Solo tareas vencidas',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Configurar querysets
        self.fields['pet'].queryset = Pet.objects.filter(is_active=True).order_by('name')
        self.fields['task_type'].queryset = TaskType.objects.filter(is_active=True).order_by('order', 'name')
        self.fields['assigned_to'].queryset = User.objects.filter(
            is_active=True,
            role__in=['veterinarian', 'technician', 'admin']
        ).order_by('first_name', 'last_name')

