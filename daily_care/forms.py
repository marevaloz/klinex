from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from datetime import date, time, datetime, timedelta

from .models import DailyTask, TaskType, TaskTemplate, DailyCareSettings
from clients_pets.models import Pet
from clinical_records.models import Attention

User = get_user_model()


class DailyTaskForm(forms.ModelForm):
    """
    Formulario para crear y editar tareas diarias
    """
    
    class Meta:
        model = DailyTask
        fields = [
            'pet', 'task_type', 'title', 'description', 'instructions',
            'scheduled_date', 'scheduled_time', 'frequency', 'priority',
            'assigned_to', 'estimated_duration', 'alert_before_minutes',
            'is_critical', 'repeat_until'
        ]
        
        widgets = {
            'pet': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'task_type': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Título de la tarea',
                'required': True
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción detallada de la tarea',
                'required': True
            }),
            'instructions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Instrucciones específicas para ejecutar la tarea'
            }),
            'scheduled_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'required': True
            }),
            'scheduled_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time',
                'required': True
            }),
            'frequency': forms.Select(attrs={
                'class': 'form-select'
            }),
            'priority': forms.Select(attrs={
                'class': 'form-select'
            }),
            'assigned_to': forms.Select(attrs={
                'class': 'form-select'
            }),
            'estimated_duration': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': '480',
                'placeholder': 'Minutos'
            }),
            'alert_before_minutes': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'max': '1440',
                'placeholder': 'Minutos antes'
            }),
            'is_critical': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'repeat_until': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }
        
        labels = {
            'pet': 'Mascota',
            'task_type': 'Tipo de tarea',
            'title': 'Título',
            'description': 'Descripción',
            'instructions': 'Instrucciones',
            'scheduled_date': 'Fecha programada',
            'scheduled_time': 'Hora programada',
            'frequency': 'Frecuencia',
            'priority': 'Prioridad',
            'assigned_to': 'Asignado a',
            'estimated_duration': 'Duración estimada (minutos)',
            'alert_before_minutes': 'Alertar antes (minutos)',
            'is_critical': 'Tarea crítica',
            'repeat_until': 'Repetir hasta',
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        attention = kwargs.pop('attention', None)
        super().__init__(*args, **kwargs)
        
        # Filtrar mascotas activas
        self.fields['pet'].queryset = Pet.objects.filter(is_active=True).select_related('primary_owner')
        
        # Filtrar tipos de tareas activos
        self.fields['task_type'].queryset = TaskType.objects.filter(is_active=True).order_by('order', 'name')
        
        # Filtrar usuarios asignables (técnicos, veterinarios, admin)
        self.fields['assigned_to'].queryset = User.objects.filter(
            is_active=True,
            role__in=['veterinarian', 'technician', 'admin']
        ).order_by('first_name', 'last_name')
        
        # Hacer campo opcional
        self.fields['assigned_to'].required = False
        self.fields['assigned_to'].empty_label = "Sin asignar"
        
        # Si se proporciona una atención, preseleccionar la mascota
        if attention:
            self.fields['pet'].initial = attention.pet
            self.fields['pet'].widget.attrs['readonly'] = True
            # Agregar campo oculto para la atención
            self.fields['attention'] = forms.ModelChoiceField(
                queryset=Attention.objects.all(),
                initial=attention,
                widget=forms.HiddenInput()
            )
        
        # Configurar fecha mínima (hoy)
        self.fields['scheduled_date'].widget.attrs['min'] = date.today().strftime('%Y-%m-%d')
        
        # Si es edición, ajustar algunos campos
        if self.instance.pk:
            # No permitir cambiar la mascota en edición
            self.fields['pet'].widget.attrs['readonly'] = True
            
            # Si la tarea ya está completada, deshabilitar campos críticos
            if self.instance.status == 'completed':
                for field_name in ['scheduled_date', 'scheduled_time', 'frequency']:
                    self.fields[field_name].widget.attrs['readonly'] = True

    def clean_scheduled_date(self):
        scheduled_date = self.cleaned_data.get('scheduled_date')
        
        if scheduled_date and scheduled_date < date.today():
            raise ValidationError('La fecha programada no puede ser anterior a hoy.')
        
        return scheduled_date

    def clean_repeat_until(self):
        repeat_until = self.cleaned_data.get('repeat_until')
        scheduled_date = self.cleaned_data.get('scheduled_date')
        frequency = self.cleaned_data.get('frequency')
        
        if frequency != 'once' and not repeat_until:
            raise ValidationError('Debe especificar una fecha límite para tareas recurrentes.')
        
        if repeat_until and scheduled_date and repeat_until < scheduled_date:
            raise ValidationError('La fecha límite no puede ser anterior a la fecha programada.')
        
        return repeat_until

    def clean(self):
        cleaned_data = super().clean()
        scheduled_date = cleaned_data.get('scheduled_date')
        scheduled_time = cleaned_data.get('scheduled_time')
        pet = cleaned_data.get('pet')
        
        # Validar que no haya conflictos de horario para la misma mascota
        if scheduled_date and scheduled_time and pet:
            scheduled_datetime = datetime.combine(scheduled_date, scheduled_time)
            
            # Buscar tareas en un rango de ±30 minutos
            start_time = scheduled_datetime - timedelta(minutes=30)
            end_time = scheduled_datetime + timedelta(minutes=30)
            
            conflicting_tasks = DailyTask.objects.filter(
                pet=pet,
                scheduled_date=scheduled_date,
                scheduled_time__range=(start_time.time(), end_time.time()),
                status__in=['planned', 'in_progress']
            )
            
            # Excluir la tarea actual si es edición
            if self.instance.pk:
                conflicting_tasks = conflicting_tasks.exclude(pk=self.instance.pk)
            
            if conflicting_tasks.exists():
                raise ValidationError(
                    f'Ya existe una tarea programada para {pet.name} '
                    f'cerca de esta hora ({scheduled_time}). '
                    f'Verifique los horarios para evitar conflictos.'
                )
        
        return cleaned_data


class TaskCompletionForm(forms.Form):
    """
    Formulario para completar una tarea
    """
    completion_notes = forms.CharField(
        label='Notas de completación',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Observaciones sobre la ejecución de la tarea...'
        }),
        required=False,
        help_text='Opcional: Agregue cualquier observación relevante sobre la ejecución de la tarea.'
    )
    
    actual_duration = forms.IntegerField(
        label='Duración real (minutos)',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1',
            'placeholder': 'Minutos'
        }),
        required=False,
        help_text='Opcional: Tiempo real que tomó completar la tarea.'
    )


class TaskRescheduleForm(forms.Form):
    """
    Formulario para reprogramar una tarea
    """
    new_date = forms.DateField(
        label='Nueva fecha',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'required': True
        })
    )
    
    new_time = forms.TimeField(
        label='Nueva hora',
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time',
            'required': True
        })
    )
    
    reason = forms.CharField(
        label='Motivo de la reprogramación',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Explique brevemente el motivo de la reprogramación...'
        }),
        required=True
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Configurar fecha mínima (hoy)
        self.fields['new_date'].widget.attrs['min'] = date.today().strftime('%Y-%m-%d')

    def clean_new_date(self):
        new_date = self.cleaned_data.get('new_date')
        
        if new_date and new_date < date.today():
            raise ValidationError('La nueva fecha no puede ser anterior a hoy.')
        
        return new_date


class TaskTypeForm(forms.ModelForm):
    """
    Formulario para crear y editar tipos de tareas
    """
    
    class Meta:
        model = TaskType
        fields = ['name', 'icon', 'color', 'description', 'order', 'is_active']
        
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del tipo de tarea'
            }),
            'icon': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'bi-capsule (clase de Bootstrap Icons)'
            }),
            'color': forms.TextInput(attrs={
                'class': 'form-control',
                'type': 'color'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción del tipo de tarea'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }


class TaskTemplateForm(forms.ModelForm):
    """
    Formulario para crear y editar plantillas de tareas
    """
    
    class Meta:
        model = TaskTemplate
        fields = [
            'name', 'task_type', 'description', 'instructions',
            'default_frequency', 'estimated_duration', 'is_active'
        ]
        
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la plantilla'
            }),
            'task_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción de la tarea'
            }),
            'instructions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Instrucciones para ejecutar la tarea'
            }),
            'default_frequency': forms.Select(attrs={
                'class': 'form-select'
            }),
            'estimated_duration': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Minutos'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['task_type'].queryset = TaskType.objects.filter(is_active=True).order_by('order', 'name')


class TaskSearchForm(forms.Form):
    """
    Formulario para buscar y filtrar tareas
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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pet'].queryset = Pet.objects.filter(is_active=True).order_by('name')
        self.fields['task_type'].queryset = TaskType.objects.filter(is_active=True).order_by('order', 'name')


class DailyCareSettingsForm(forms.ModelForm):
    """
    Formulario para configuraciones del módulo de control diario
    """
    
    class Meta:
        model = DailyCareSettings
        fields = [
            'default_alert_minutes', 'critical_task_alert_minutes',
            'work_start_time', 'work_end_time',
            'enable_email_notifications', 'enable_dashboard_alerts',
            'auto_generate_daily_reports'
        ]
        
        widgets = {
            'default_alert_minutes': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'critical_task_alert_minutes': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'work_start_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'work_end_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'enable_email_notifications': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'enable_dashboard_alerts': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'auto_generate_daily_reports': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

