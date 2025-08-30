from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator
from clients_pets.models import Pet, Owner

class Appointment(models.Model):
    """
    Modelo para citas en la agenda
    """
    STATUS_CHOICES = [
        ('scheduled', 'Agendada'),
        ('confirmed', 'Confirmada'),
        ('in_progress', 'En Progreso'),
        ('completed', 'Completada'),
        ('cancelled', 'Cancelada'),
        ('no_show', 'No Asistió'),
        ('rescheduled', 'Reagendada'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('normal', 'Normal'),
        ('high', 'Alta'),
        ('urgent', 'Urgente'),
    ]
    
    appointment_number = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Número de Cita'
    )
    
    pet = models.ForeignKey(
        Pet,
        on_delete=models.CASCADE,
        related_name='appointments',
        verbose_name='Mascota'
    )
    
    owner = models.ForeignKey(
        Owner,
        on_delete=models.CASCADE,
        related_name='appointments',
        verbose_name='Dueño'
    )
    
    veterinarian = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='appointments_as_vet',
        limit_choices_to={'role__in': ['veterinarian', 'admin']},
        verbose_name='Veterinario'
    )
    
    start_time = models.DateTimeField(
        verbose_name='Fecha y Hora de Inicio'
    )
    
    end_time = models.DateTimeField(
        verbose_name='Fecha y Hora de Fin'
    )
    
    duration_minutes = models.PositiveIntegerField(
        default=30,
        validators=[MinValueValidator(15)],
        verbose_name='Duración (minutos)'
    )
    
    reason = models.CharField(
        max_length=200,
        verbose_name='Motivo de la Cita'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='scheduled',
        verbose_name='Estado'
    )
    
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='normal',
        verbose_name='Prioridad'
    )
    
    is_scheduled = models.BooleanField(
        default=True,
        verbose_name='Es Agendada',
        help_text='False para atenciones ambulatorias o de urgencia'
    )
    
    # Información de contacto
    contact_phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Teléfono de Contacto'
    )
    
    contact_email = models.EmailField(
        blank=True,
        null=True,
        verbose_name='Email de Contacto'
    )
    
    # Recordatorios
    reminder_sent = models.BooleanField(
        default=False,
        verbose_name='Recordatorio Enviado'
    )
    
    reminder_sent_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Recordatorio Enviado el'
    )
    
    # Notas adicionales
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas'
    )
    
    # Información de cancelación/reagendamiento
    cancellation_reason = models.TextField(
        blank=True,
        null=True,
        verbose_name='Motivo de Cancelación'
    )
    
    rescheduled_from = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rescheduled_to',
        verbose_name='Reagendada desde'
    )
    
    # Auditoría
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_appointments',
        verbose_name='Creado por'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Cita'
        verbose_name_plural = 'Citas'
        ordering = ['start_time']
    
    def __str__(self):
        return f"{self.pet.name} - {self.start_time.strftime('%d/%m/%Y %H:%M')} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        if not self.appointment_number:
            # Generar número de cita automático
            last_appointment = Appointment.objects.order_by('-id').first()
            if last_appointment:
                last_number = int(last_appointment.appointment_number.split('-')[-1])
                self.appointment_number = f"CITA-{last_number + 1:06d}"
            else:
                self.appointment_number = "CITA-000001"
        
        # Calcular end_time basado en duration_minutes
        if self.start_time and self.duration_minutes:
            self.end_time = self.start_time + timezone.timedelta(minutes=self.duration_minutes)
        
        super().save(*args, **kwargs)
    
    def is_past_due(self):
        """
        Verifica si la cita ya pasó
        """
        return self.start_time < timezone.now()
    
    def can_be_cancelled(self):
        """
        Verifica si la cita puede ser cancelada
        """
        return self.status in ['scheduled', 'confirmed'] and not self.is_past_due()
    
    def get_duration_display(self):
        """
        Retorna la duración en formato legible
        """
        hours = self.duration_minutes // 60
        minutes = self.duration_minutes % 60
        
        if hours > 0:
            return f"{hours}h {minutes}m" if minutes > 0 else f"{hours}h"
        return f"{minutes}m"


class AppointmentType(models.Model):
    """
    Tipos de citas predefinidos
    """
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Nombre'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    default_duration = models.PositiveIntegerField(
        default=30,
        validators=[MinValueValidator(15)],
        verbose_name='Duración por Defecto (minutos)'
    )
    
    color = models.CharField(
        max_length=7,
        default='#007bff',
        verbose_name='Color',
        help_text='Color en formato hexadecimal para mostrar en el calendario'
    )
    
    requires_preparation = models.BooleanField(
        default=False,
        verbose_name='Requiere Preparación'
    )
    
    preparation_instructions = models.TextField(
        blank=True,
        null=True,
        verbose_name='Instrucciones de Preparación'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Tipo de Cita'
        verbose_name_plural = 'Tipos de Citas'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class VeterinarianSchedule(models.Model):
    """
    Horarios de trabajo de los veterinarios
    """
    WEEKDAY_CHOICES = [
        (0, 'Lunes'),
        (1, 'Martes'),
        (2, 'Miércoles'),
        (3, 'Jueves'),
        (4, 'Viernes'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]
    
    veterinarian = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='schedules',
        limit_choices_to={'role__in': ['veterinarian', 'admin']},
        verbose_name='Veterinario'
    )
    
    weekday = models.IntegerField(
        choices=WEEKDAY_CHOICES,
        verbose_name='Día de la Semana'
    )
    
    start_time = models.TimeField(
        verbose_name='Hora de Inicio'
    )
    
    end_time = models.TimeField(
        verbose_name='Hora de Fin'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Horario de Veterinario'
        verbose_name_plural = 'Horarios de Veterinarios'
        unique_together = ['veterinarian', 'weekday']
        ordering = ['veterinarian', 'weekday', 'start_time']
    
    def __str__(self):
        return f"{self.veterinarian.get_full_name()} - {self.get_weekday_display()} {self.start_time}-{self.end_time}"


class Alert(models.Model):
    """
    Alertas programadas por mascota
    """
    FREQUENCY_CHOICES = [
        ('once', 'Una vez'),
        ('hourly', 'Cada hora'),
        ('daily', 'Diario'),
        ('weekly', 'Semanal'),
        ('monthly', 'Mensual'),
        ('yearly', 'Anual'),
    ]
    
    ALERT_TYPE_CHOICES = [
        ('medication', 'Medicación'),
        ('vaccination', 'Vacunación'),
        ('checkup', 'Revisión'),
        ('treatment', 'Tratamiento'),
        ('feeding', 'Alimentación'),
        ('exercise', 'Ejercicio'),
        ('custom', 'Personalizada'),
    ]
    
    pet = models.ForeignKey(
        Pet,
        on_delete=models.CASCADE,
        related_name='alerts',
        verbose_name='Mascota'
    )
    
    alert_type = models.CharField(
        max_length=20,
        choices=ALERT_TYPE_CHOICES,
        verbose_name='Tipo de Alerta'
    )
    
    title = models.CharField(
        max_length=200,
        verbose_name='Título'
    )
    
    message = models.TextField(
        verbose_name='Mensaje'
    )
    
    alert_time = models.DateTimeField(
        verbose_name='Fecha y Hora de Alerta'
    )
    
    frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        default='once',
        verbose_name='Frecuencia'
    )
    
    # Para alertas recurrentes
    end_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Fecha de Fin',
        help_text='Para alertas recurrentes'
    )
    
    # Estado de la alerta
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    
    is_sent = models.BooleanField(
        default=False,
        verbose_name='Enviada'
    )
    
    sent_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Enviada el'
    )
    
    # Información adicional
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas'
    )
    
    # Auditoría
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='Creado por'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Alerta'
        verbose_name_plural = 'Alertas'
        ordering = ['alert_time']
    
    def __str__(self):
        return f"{self.pet.name} - {self.title} ({self.alert_time.strftime('%d/%m/%Y %H:%M')})"
    
    def is_due(self):
        """
        Verifica si la alerta debe ser enviada
        """
        return self.alert_time <= timezone.now() and not self.is_sent and self.is_active
    
    def mark_as_sent(self):
        """
        Marca la alerta como enviada
        """
        self.is_sent = True
        self.sent_at = timezone.now()
        self.save(update_fields=['is_sent', 'sent_at'])
        
        # Si es recurrente, crear la siguiente alerta
        if self.frequency != 'once' and (not self.end_date or self.alert_time < self.end_date):
            self.create_next_alert()
    
    def create_next_alert(self):
        """
        Crea la siguiente alerta para alertas recurrentes
        """
        next_time = self.alert_time
        
        if self.frequency == 'hourly':
            next_time += timezone.timedelta(hours=1)
        elif self.frequency == 'daily':
            next_time += timezone.timedelta(days=1)
        elif self.frequency == 'weekly':
            next_time += timezone.timedelta(weeks=1)
        elif self.frequency == 'monthly':
            next_time += timezone.timedelta(days=30)
        elif self.frequency == 'yearly':
            next_time += timezone.timedelta(days=365)
        
        if not self.end_date or next_time <= self.end_date:
            Alert.objects.create(
                pet=self.pet,
                alert_type=self.alert_type,
                title=self.title,
                message=self.message,
                alert_time=next_time,
                frequency=self.frequency,
                end_date=self.end_date,
                notes=self.notes,
                created_by=self.created_by
            )


class BlockedTime(models.Model):
    """
    Bloques de tiempo no disponibles para citas
    """
    veterinarian = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blocked_times',
        limit_choices_to={'role__in': ['veterinarian', 'admin']},
        verbose_name='Veterinario'
    )
    
    start_time = models.DateTimeField(
        verbose_name='Fecha y Hora de Inicio'
    )
    
    end_time = models.DateTimeField(
        verbose_name='Fecha y Hora de Fin'
    )
    
    reason = models.CharField(
        max_length=200,
        verbose_name='Motivo'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    is_recurring = models.BooleanField(
        default=False,
        verbose_name='Recurrente'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Tiempo Bloqueado'
        verbose_name_plural = 'Tiempos Bloqueados'
        ordering = ['start_time']
    
    def __str__(self):
        return f"{self.veterinarian.get_full_name()} - {self.reason} ({self.start_time.strftime('%d/%m/%Y %H:%M')})"

