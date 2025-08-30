from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from datetime import date, time
import re

User = get_user_model()


class VeterinarianForm(forms.ModelForm):
    """
    Formulario para crear y editar veterinarios
    """
    password = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Contraseña temporal'
        }),
        required=False,
        help_text='Dejar en blanco para mantener la contraseña actual (solo en edición)'
    )
    
    confirm_password = forms.CharField(
        label='Confirmar contraseña',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirmar contraseña'
        }),
        required=False
    )
    
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'email', 'phone', 'role',
            'license_number', 'specialties', 'hire_date', 'salary',
            'work_start_time', 'work_end_time', 'work_days', 'notes', 'is_active'
        ]
        
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre',
                'required': True
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Apellido',
                'required': True
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'correo@ejemplo.com',
                'required': True
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+56 9 1234 5678'
            }),
            'role': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'license_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de licencia profesional'
            }),
            'specialties': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Especialidades separadas por comas (ej: Cirugía, Dermatología, Cardiología)'
            }),
            'hire_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'salary': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': '0.00'
            }),
            'work_start_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'work_end_time': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'work_days': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '1,2,3,4,5 (Lunes a Viernes)'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas adicionales sobre el empleado'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        
        labels = {
            'first_name': 'Nombre',
            'last_name': 'Apellido',
            'email': 'Correo electrónico',
            'phone': 'Teléfono',
            'role': 'Rol',
            'license_number': 'Número de licencia',
            'specialties': 'Especialidades',
            'hire_date': 'Fecha de contratación',
            'salary': 'Salario',
            'work_start_time': 'Hora de inicio',
            'work_end_time': 'Hora de fin',
            'work_days': 'Días de trabajo',
            'notes': 'Notas',
            'is_active': 'Activo',
        }

    def __init__(self, *args, **kwargs):
        self.is_edit = kwargs.pop('is_edit', False)
        super().__init__(*args, **kwargs)
        
        # Filtrar roles disponibles
        self.fields['role'].choices = [
            ('admin', 'Administrador'),
            ('veterinarian', 'Veterinario'),
            ('technician', 'Técnico'),
            ('receptionist', 'Recepcionista'),
        ]
        
        # Si es edición, hacer la contraseña opcional
        if self.is_edit:
            self.fields['password'].help_text = 'Dejar en blanco para mantener la contraseña actual'
            self.fields['confirm_password'].help_text = 'Solo requerido si se cambia la contraseña'
        else:
            self.fields['password'].required = True
            self.fields['confirm_password'].required = True

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Verificar que el email no esté en uso por otro usuario
            existing_user = User.objects.filter(email=email)
            if self.instance.pk:
                existing_user = existing_user.exclude(pk=self.instance.pk)
            
            if existing_user.exists():
                raise ValidationError('Ya existe un usuario con este correo electrónico.')
        
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            # Validar formato de teléfono chileno básico
            phone_pattern = r'^(\+56\s?)?[0-9\s\-]{8,12}$'
            if not re.match(phone_pattern, phone):
                raise ValidationError('Formato de teléfono inválido. Use formato: +56 9 1234 5678')
        
        return phone

    def clean_license_number(self):
        license_number = self.cleaned_data.get('license_number')
        role = self.cleaned_data.get('role')
        
        # Requerir licencia para veterinarios
        if role == 'veterinarian' and not license_number:
            raise ValidationError('El número de licencia es requerido para veterinarios.')
        
        # Verificar que la licencia no esté en uso por otro usuario
        if license_number:
            existing_user = User.objects.filter(license_number=license_number)
            if self.instance.pk:
                existing_user = existing_user.exclude(pk=self.instance.pk)
            
            if existing_user.exists():
                raise ValidationError('Ya existe un usuario con este número de licencia.')
        
        return license_number

    def clean_work_days(self):
        work_days = self.cleaned_data.get('work_days')
        if work_days:
            # Validar formato de días de trabajo (números del 1-7 separados por comas)
            days_pattern = r'^[1-7](,[1-7])*$'
            if not re.match(days_pattern, work_days):
                raise ValidationError('Formato inválido. Use números del 1-7 separados por comas (ej: 1,2,3,4,5)')
            
            # Verificar que no haya días duplicados
            days_list = work_days.split(',')
            if len(days_list) != len(set(days_list)):
                raise ValidationError('No puede haber días duplicados.')
        
        return work_days

    def clean_hire_date(self):
        hire_date = self.cleaned_data.get('hire_date')
        if hire_date and hire_date > date.today():
            raise ValidationError('La fecha de contratación no puede ser futura.')
        
        return hire_date

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        work_start_time = cleaned_data.get('work_start_time')
        work_end_time = cleaned_data.get('work_end_time')
        
        # Validar contraseñas
        if password or confirm_password:
            if password != confirm_password:
                raise ValidationError('Las contraseñas no coinciden.')
            
            if len(password) < 6:
                raise ValidationError('La contraseña debe tener al menos 6 caracteres.')
        
        # Validar horario de trabajo
        if work_start_time and work_end_time:
            if work_start_time >= work_end_time:
                raise ValidationError('La hora de inicio debe ser anterior a la hora de fin.')
        
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        
        # Si es un nuevo usuario, configurar username y contraseña
        if not self.instance.pk:
            user.username = user.email
            if self.cleaned_data.get('password'):
                user.set_password(self.cleaned_data['password'])
        else:
            # Si es edición y se proporcionó nueva contraseña
            if self.cleaned_data.get('password'):
                user.set_password(self.cleaned_data['password'])
        
        if commit:
            user.save()
        
        return user


class VeterinarianSearchForm(forms.Form):
    """
    Formulario para buscar y filtrar veterinarios
    """
    search = forms.CharField(
        label='Buscar',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Buscar por nombre, email o licencia...'
        }),
        required=False
    )
    
    role = forms.ChoiceField(
        label='Rol',
        choices=[('', 'Todos los roles')] + [
            ('admin', 'Administrador'),
            ('veterinarian', 'Veterinario'),
            ('technician', 'Técnico'),
            ('receptionist', 'Recepcionista'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False
    )
    
    status = forms.ChoiceField(
        label='Estado',
        choices=[
            ('', 'Todos'),
            ('active', 'Activos'),
            ('inactive', 'Inactivos'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        }),
        required=False
    )
    
    specialty = forms.CharField(
        label='Especialidad',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Filtrar por especialidad'
        }),
        required=False
    )


class VeterinarianScheduleForm(forms.Form):
    """
    Formulario para configurar horarios de trabajo de veterinarios
    """
    DAYS_CHOICES = [
        ('1', 'Lunes'),
        ('2', 'Martes'),
        ('3', 'Miércoles'),
        ('4', 'Jueves'),
        ('5', 'Viernes'),
        ('6', 'Sábado'),
        ('7', 'Domingo'),
    ]
    
    work_days = forms.MultipleChoiceField(
        label='Días de trabajo',
        choices=DAYS_CHOICES,
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'form-check-input'
        }),
        required=False
    )
    
    work_start_time = forms.TimeField(
        label='Hora de inicio',
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time'
        }),
        required=False
    )
    
    work_end_time = forms.TimeField(
        label='Hora de fin',
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time'
        }),
        required=False
    )
    
    break_start_time = forms.TimeField(
        label='Inicio de descanso',
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time'
        }),
        required=False,
        help_text='Opcional: Hora de inicio del descanso/almuerzo'
    )
    
    break_end_time = forms.TimeField(
        label='Fin de descanso',
        widget=forms.TimeInput(attrs={
            'class': 'form-control',
            'type': 'time'
        }),
        required=False,
        help_text='Opcional: Hora de fin del descanso/almuerzo'
    )

    def clean(self):
        cleaned_data = super().clean()
        work_start = cleaned_data.get('work_start_time')
        work_end = cleaned_data.get('work_end_time')
        break_start = cleaned_data.get('break_start_time')
        break_end = cleaned_data.get('break_end_time')
        
        # Validar horario de trabajo
        if work_start and work_end:
            if work_start >= work_end:
                raise ValidationError('La hora de inicio debe ser anterior a la hora de fin.')
        
        # Validar horario de descanso
        if break_start and break_end:
            if break_start >= break_end:
                raise ValidationError('La hora de inicio del descanso debe ser anterior a la hora de fin.')
            
            # Verificar que el descanso esté dentro del horario de trabajo
            if work_start and work_end:
                if break_start < work_start or break_end > work_end:
                    raise ValidationError('El horario de descanso debe estar dentro del horario de trabajo.')
        
        return cleaned_data


class BulkVeterinarianActionForm(forms.Form):
    """
    Formulario para acciones en lote sobre veterinarios
    """
    ACTION_CHOICES = [
        ('activate', 'Activar'),
        ('deactivate', 'Desactivar'),
        ('delete', 'Eliminar'),
        ('export', 'Exportar'),
    ]
    
    action = forms.ChoiceField(
        label='Acción',
        choices=ACTION_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    selected_users = forms.CharField(
        widget=forms.HiddenInput(),
        required=True
    )
    
    confirm = forms.BooleanField(
        label='Confirmo que deseo realizar esta acción',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        required=True
    )

    def clean_selected_users(self):
        selected_users = self.cleaned_data.get('selected_users')
        if selected_users:
            try:
                user_ids = [int(id) for id in selected_users.split(',')]
                if not user_ids:
                    raise ValidationError('Debe seleccionar al menos un usuario.')
                return user_ids
            except ValueError:
                raise ValidationError('IDs de usuario inválidos.')
        
        raise ValidationError('Debe seleccionar al menos un usuario.')

