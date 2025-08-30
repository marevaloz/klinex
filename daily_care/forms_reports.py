from django import forms
from django.contrib.auth import get_user_model
from datetime import date, timedelta

from .models_reports import Report, ReportSchedule
from .models import TaskType
from clients_pets.models import Pet

User = get_user_model()


class ReportForm(forms.ModelForm):
    """
    Formulario para crear reportes
    """
    
    class Meta:
        model = Report
        fields = [
            'title', 'report_type', 'description', 'date_from', 'date_to',
            'filter_pets', 'filter_veterinarians', 'filter_task_types',
            'format', 'include_charts', 'include_details'
        ]
        
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Título del reporte'
            }),
            'report_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción opcional del reporte'
            }),
            'date_from': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'date_to': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'filter_pets': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'size': '5'
            }),
            'filter_veterinarians': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'size': '5'
            }),
            'filter_task_types': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'size': '5'
            }),
            'format': forms.Select(attrs={
                'class': 'form-select'
            }),
            'include_charts': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'include_details': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        
        labels = {
            'title': 'Título',
            'report_type': 'Tipo de reporte',
            'description': 'Descripción',
            'date_from': 'Fecha desde',
            'date_to': 'Fecha hasta',
            'filter_pets': 'Filtrar por mascotas',
            'filter_veterinarians': 'Filtrar por veterinarios',
            'filter_task_types': 'Filtrar por tipos de tarea',
            'format': 'Formato de salida',
            'include_charts': 'Incluir gráficos',
            'include_details': 'Incluir detalles',
        }
        
        help_texts = {
            'filter_pets': 'Mantén presionado Ctrl para seleccionar múltiples opciones',
            'filter_veterinarians': 'Mantén presionado Ctrl para seleccionar múltiples opciones',
            'filter_task_types': 'Mantén presionado Ctrl para seleccionar múltiples opciones',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Configurar querysets
        self.fields['filter_pets'].queryset = Pet.objects.filter(is_active=True).order_by('name')
        self.fields['filter_veterinarians'].queryset = User.objects.filter(
            is_active=True,
            role__in=['veterinarian', 'admin']
        ).order_by('first_name', 'last_name')
        self.fields['filter_task_types'].queryset = TaskType.objects.filter(is_active=True).order_by('order', 'name')
        
        # Hacer campos opcionales
        self.fields['filter_pets'].required = False
        self.fields['filter_veterinarians'].required = False
        self.fields['filter_task_types'].required = False
        self.fields['description'].required = False
        
        # Valores por defecto
        if not self.instance.pk:
            today = date.today()
            self.fields['date_to'].initial = today
            self.fields['date_from'].initial = today - timedelta(days=30)

    def clean(self):
        cleaned_data = super().clean()
        date_from = cleaned_data.get('date_from')
        date_to = cleaned_data.get('date_to')
        
        if date_from and date_to:
            if date_from > date_to:
                raise forms.ValidationError('La fecha de inicio no puede ser posterior a la fecha de fin.')
            
            # Validar que el rango no sea demasiado amplio
            if (date_to - date_from).days > 365:
                raise forms.ValidationError('El rango de fechas no puede ser mayor a un año.')
        
        return cleaned_data


class ReportFilterForm(forms.Form):
    """
    Formulario para filtrar lista de reportes
    """
    report_type = forms.ChoiceField(
        label='Tipo de reporte',
        choices=[('', 'Todos los tipos')] + Report.REPORT_TYPES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False
    )
    
    status = forms.ChoiceField(
        label='Estado',
        choices=[('', 'Todos los estados')] + Report.STATUS_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False
    )
    
    date_from = forms.DateField(
        label='Creado desde',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        required=False
    )
    
    date_to = forms.DateField(
        label='Creado hasta',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        }),
        required=False
    )
    
    created_by = forms.ModelChoiceField(
        label='Creado por',
        queryset=User.objects.none(),
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False,
        empty_label='Todos los usuarios'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Configurar queryset para usuarios
        self.fields['created_by'].queryset = User.objects.filter(
            is_active=True,
            role__in=['admin', 'veterinarian']
        ).order_by('first_name', 'last_name')


class QuickReportForm(forms.Form):
    """
    Formulario para reportes rápidos
    """
    QUICK_REPORT_TYPES = [
        ('daily_summary', 'Resumen diario'),
        ('task_performance', 'Rendimiento de tareas'),
        ('delay_analysis', 'Análisis de retrasos'),
        ('veterinarian_workload', 'Carga de trabajo'),
    ]
    
    PERIOD_CHOICES = [
        (1, 'Último día'),
        (7, 'Última semana'),
        (30, 'Último mes'),
        (90, 'Últimos 3 meses'),
    ]
    
    report_type = forms.ChoiceField(
        label='Tipo de reporte',
        choices=QUICK_REPORT_TYPES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    period = forms.ChoiceField(
        label='Período',
        choices=PERIOD_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        initial=7
    )
    
    include_charts = forms.BooleanField(
        label='Incluir gráficos',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        required=False,
        initial=True
    )


class ReportScheduleForm(forms.ModelForm):
    """
    Formulario para programar reportes automáticos
    """
    
    class Meta:
        model = ReportSchedule
        fields = [
            'name', 'report_type', 'frequency', 'recipients', 'is_active'
        ]
        
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la programación'
            }),
            'report_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'frequency': forms.Select(attrs={
                'class': 'form-select'
            }),
            'recipients': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'size': '5'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        
        labels = {
            'name': 'Nombre',
            'report_type': 'Tipo de reporte',
            'frequency': 'Frecuencia',
            'recipients': 'Destinatarios',
            'is_active': 'Activo',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Configurar queryset para destinatarios
        self.fields['recipients'].queryset = User.objects.filter(
            is_active=True,
            role__in=['admin', 'veterinarian']
        ).order_by('first_name', 'last_name')


class CustomReportForm(forms.Form):
    """
    Formulario para reportes personalizados con métricas específicas
    """
    METRIC_CHOICES = [
        ('completion_rate', 'Tasa de completación'),
        ('average_delay', 'Retraso promedio'),
        ('task_count', 'Cantidad de tareas'),
        ('workload_distribution', 'Distribución de carga'),
        ('efficiency_score', 'Puntuación de eficiencia'),
    ]
    
    GROUPING_CHOICES = [
        ('day', 'Por día'),
        ('week', 'Por semana'),
        ('month', 'Por mes'),
        ('veterinarian', 'Por veterinario'),
        ('task_type', 'Por tipo de tarea'),
        ('pet', 'Por mascota'),
    ]
    
    title = forms.CharField(
        label='Título del reporte',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Título personalizado'
        })
    )
    
    metrics = forms.MultipleChoiceField(
        label='Métricas a incluir',
        choices=METRIC_CHOICES,
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'form-check-input'
        })
    )
    
    grouping = forms.ChoiceField(
        label='Agrupar por',
        choices=GROUPING_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    date_from = forms.DateField(
        label='Fecha desde',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    date_to = forms.DateField(
        label='Fecha hasta',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    filter_pets = forms.ModelMultipleChoiceField(
        label='Filtrar por mascotas',
        queryset=Pet.objects.none(),
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select',
            'size': '5'
        }),
        required=False
    )
    
    filter_veterinarians = forms.ModelMultipleChoiceField(
        label='Filtrar por veterinarios',
        queryset=User.objects.none(),
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select',
            'size': '5'
        }),
        required=False
    )
    
    include_charts = forms.BooleanField(
        label='Incluir gráficos',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        required=False,
        initial=True
    )
    
    include_summary = forms.BooleanField(
        label='Incluir resumen ejecutivo',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        required=False,
        initial=True
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Configurar querysets
        self.fields['filter_pets'].queryset = Pet.objects.filter(is_active=True).order_by('name')
        self.fields['filter_veterinarians'].queryset = User.objects.filter(
            is_active=True,
            role__in=['veterinarian', 'admin']
        ).order_by('first_name', 'last_name')
        
        # Valores por defecto
        today = date.today()
        self.fields['date_to'].initial = today
        self.fields['date_from'].initial = today - timedelta(days=30)

    def clean(self):
        cleaned_data = super().clean()
        date_from = cleaned_data.get('date_from')
        date_to = cleaned_data.get('date_to')
        metrics = cleaned_data.get('metrics')
        
        if date_from and date_to and date_from > date_to:
            raise forms.ValidationError('La fecha de inicio no puede ser posterior a la fecha de fin.')
        
        if not metrics:
            raise forms.ValidationError('Debe seleccionar al menos una métrica.')
        
        return cleaned_data


class ReportExportForm(forms.Form):
    """
    Formulario para exportar reportes
    """
    EXPORT_FORMATS = [
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
        ('csv', 'CSV'),
        ('json', 'JSON'),
    ]
    
    format = forms.ChoiceField(
        label='Formato de exportación',
        choices=EXPORT_FORMATS,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    include_raw_data = forms.BooleanField(
        label='Incluir datos sin procesar',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        required=False,
        help_text='Incluir los datos originales además del reporte procesado'
    )
    
    include_charts = forms.BooleanField(
        label='Incluir gráficos (solo PDF)',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        required=False,
        initial=True
    )
    
    email_recipients = forms.CharField(
        label='Enviar por email a',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'email1@ejemplo.com, email2@ejemplo.com'
        }),
        required=False,
        help_text='Direcciones de email separadas por comas (opcional)'
    )

    def clean_email_recipients(self):
        emails = self.cleaned_data.get('email_recipients', '')
        if emails:
            email_list = [email.strip() for email in emails.split(',')]
            from django.core.validators import validate_email
            from django.core.exceptions import ValidationError as DjangoValidationError
            
            for email in email_list:
                try:
                    validate_email(email)
                except DjangoValidationError:
                    raise forms.ValidationError(f'Email inválido: {email}')
            
            return email_list
        return []

