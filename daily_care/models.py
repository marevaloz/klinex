from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from datetime import datetime, timedelta

# Importar modelos adicionales
from .models_alerts import Alert, AlertPreference, AlertLog
from .models_reports import Report, ReportSchedule


class TaskType(models.Model):
    """
    Tipos de tareas para el control diario (Medicamentos, Alimentación, Tratamiento, Observación)
    """
    name = models.CharField(
        max_length=100,
        verbose_name="Nombre",
        help_text="Nombre del tipo de tarea (ej: Medicamento, Alimentación)"
    )
    icon = models.CharField(
        max_length=50,
        verbose_name="Icono",
        help_text="Clase de icono Bootstrap (ej: bi-capsule)",
        default="bi-check-circle"
    )
    color_validator = RegexValidator(
        regex=r'^#[0-9A-Fa-f]{6}$',
        message='El color debe estar en formato hexadecimal (#RRGGBB)'
    )
    color = models.CharField(
        max_length=7,
        validators=[color_validator],
        verbose_name="Color",
        help_text="Color hexadecimal para identificar el tipo de tarea",
        default="#007bff"
    )
    description = models.TextField(
        blank=True,
        verbose_name="Descripción",
        help_text="Descripción detallada del tipo de tarea"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Activo",
        help_text="Indica si el tipo de tarea está disponible para uso"
    )
    order = models.PositiveIntegerField(
        default=0,
        verbose_name="Orden",
        help_text="Orden de visualización en la interfaz"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Tipo de Tarea"
        verbose_name_plural = "Tipos de Tareas"
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class TaskTemplate(models.Model):
    """
    Plantillas predefinidas para crear tareas rápidamente
    """
    FREQUENCY_CHOICES = [
        ('once', 'Una vez'),
        ('daily', 'Diario'),
        ('weekly', 'Semanal'),
        ('monthly', 'Mensual'),
        ('custom', 'Personalizado'),
    ]

    name = models.CharField(
        max_length=200,
        verbose_name="Nombre de la plantilla"
    )
    task_type = models.ForeignKey(
        TaskType,
        on_delete=models.CASCADE,
        verbose_name="Tipo de tarea"
    )
    description = models.TextField(
        verbose_name="Descripción",
        help_text="Descripción de la tarea que se creará"
    )
    instructions = models.TextField(
        blank=True,
        verbose_name="Instrucciones",
        help_text="Instrucciones detalladas para ejecutar la tarea"
    )
    default_frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        default='once',
        verbose_name="Frecuencia por defecto"
    )
    estimated_duration = models.PositiveIntegerField(
        default=15,
        verbose_name="Duración estimada (minutos)",
        help_text="Tiempo estimado para completar la tarea"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Activo"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name="Creado por"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Plantilla de Tarea"
        verbose_name_plural = "Plantillas de Tareas"
        ordering = ['task_type', 'name']

    def __str__(self):
        return f"{self.name} ({self.task_type.name})"


class DailyTask(models.Model):
    """
    Tareas diarias programadas para las mascotas
    """
    FREQUENCY_CHOICES = [
        ('once', 'Una vez'),
        ('daily', 'Diario'),
        ('weekly', 'Semanal'),
        ('monthly', 'Mensual'),
        ('custom', 'Personalizado'),
    ]
    
    STATUS_CHOICES = [
        ('planned', 'Planificado'),
        ('in_progress', 'En progreso'),
        ('completed', 'Completado'),
        ('delayed', 'Atrasado'),
        ('cancelled', 'Cancelado'),
        ('rescheduled', 'Reprogramado'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('normal', 'Normal'),
        ('high', 'Alta'),
        ('critical', 'Crítica'),
    ]

    # Relaciones principales
    pet = models.ForeignKey(
        'clients_pets.Pet',
        on_delete=models.CASCADE,
        verbose_name="Mascota",
        related_name='daily_tasks'
    )
    attention = models.ForeignKey(
        'clinical_records.Attention',
        on_delete=models.CASCADE,
        verbose_name="Atención médica",
        related_name='daily_tasks',
        null=True,
        blank=True
    )
    task_type = models.ForeignKey(
        TaskType,
        on_delete=models.CASCADE,
        verbose_name="Tipo de tarea"
    )
    template = models.ForeignKey(
        TaskTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Plantilla utilizada"
    )

    # Usuarios responsables
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='assigned_daily_tasks',
        verbose_name="Asignado por"
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='responsible_daily_tasks',
        verbose_name="Asignado a"
    )
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='completed_daily_tasks',
        verbose_name="Completado por"
    )

    # Información de la tarea
    title = models.CharField(
        max_length=200,
        verbose_name="Título"
    )
    description = models.TextField(
        verbose_name="Descripción"
    )
    instructions = models.TextField(
        blank=True,
        verbose_name="Instrucciones",
        help_text="Instrucciones específicas para esta tarea"
    )
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default='normal',
        verbose_name="Prioridad"
    )

    # Programación temporal
    scheduled_date = models.DateField(
        verbose_name="Fecha programada"
    )
    scheduled_time = models.TimeField(
        verbose_name="Hora programada"
    )
    estimated_duration = models.PositiveIntegerField(
        default=15,
        verbose_name="Duración estimada (minutos)"
    )
    frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        default='once',
        verbose_name="Frecuencia"
    )
    repeat_until = models.DateField(
        null=True,
        blank=True,
        verbose_name="Repetir hasta",
        help_text="Fecha límite para tareas recurrentes"
    )

    # Estado y ejecución
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='planned',
        verbose_name="Estado"
    )
    started_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Iniciado en"
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Completado en"
    )
    completion_notes = models.TextField(
        blank=True,
        verbose_name="Notas de completación",
        help_text="Observaciones al completar la tarea"
    )

    # Alertas y notificaciones
    alert_before_minutes = models.PositiveIntegerField(
        default=30,
        verbose_name="Alertar antes (minutos)",
        help_text="Minutos antes de la hora programada para enviar alerta"
    )
    is_critical = models.BooleanField(
        default=False,
        verbose_name="Tarea crítica",
        help_text="Marca si la tarea requiere atención especial"
    )

    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Tarea Diaria"
        verbose_name_plural = "Tareas Diarias"
        ordering = ['scheduled_date', 'scheduled_time', 'priority']
        indexes = [
            models.Index(fields=['scheduled_date', 'status']),
            models.Index(fields=['pet', 'scheduled_date']),
            models.Index(fields=['assigned_to', 'status']),
        ]

    def __str__(self):
        return f"{self.title} - {self.pet.name} ({self.scheduled_date} {self.scheduled_time})"

    @property
    def is_overdue(self):
        """Verifica si la tarea está vencida"""
        if self.status in ['completed', 'cancelled']:
            return False
        
        scheduled_datetime = timezone.make_aware(
            datetime.combine(self.scheduled_date, self.scheduled_time)
        )
        return timezone.now() > scheduled_datetime

    @property
    def is_due_soon(self):
        """Verifica si la tarea vence pronto (dentro del tiempo de alerta)"""
        if self.status in ['completed', 'cancelled']:
            return False
        
        scheduled_datetime = timezone.make_aware(
            datetime.combine(self.scheduled_date, self.scheduled_time)
        )
        alert_time = scheduled_datetime - timedelta(minutes=self.alert_before_minutes)
        return timezone.now() >= alert_time and timezone.now() < scheduled_datetime

    @property
    def delay_minutes(self):
        """Calcula los minutos de retraso si la tarea está completada tarde"""
        if not self.completed_at:
            return None
        
        scheduled_datetime = timezone.make_aware(
            datetime.combine(self.scheduled_date, self.scheduled_time)
        )
        
        if self.completed_at > scheduled_datetime:
            return int((self.completed_at - scheduled_datetime).total_seconds() / 60)
        return 0

    def mark_as_completed(self, user, notes=""):
        """Marca la tarea como completada"""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.completed_by = user
        if notes:
            self.completion_notes = notes
        self.save()

    def mark_as_started(self, user):
        """Marca la tarea como iniciada"""
        self.status = 'in_progress'
        self.started_at = timezone.now()
        if not self.assigned_to:
            self.assigned_to = user
        self.save()

    def reschedule(self, new_date, new_time, user):
        """Reprograma la tarea"""
        self.scheduled_date = new_date
        self.scheduled_time = new_time
        self.status = 'rescheduled'
        self.updated_at = timezone.now()
        self.save()

        # Crear registro de reprogramación
        TaskStatusHistory.objects.create(
            task=self,
            previous_status='planned',
            new_status='rescheduled',
            changed_by=user,
            notes=f"Reprogramado de {self.scheduled_date} {self.scheduled_time} a {new_date} {new_time}"
        )


class TaskStatusHistory(models.Model):
    """
    Historial de cambios de estado de las tareas
    """
    task = models.ForeignKey(
        DailyTask,
        on_delete=models.CASCADE,
        related_name='status_history',
        verbose_name="Tarea"
    )
    previous_status = models.CharField(
        max_length=20,
        choices=DailyTask.STATUS_CHOICES,
        verbose_name="Estado anterior"
    )
    new_status = models.CharField(
        max_length=20,
        choices=DailyTask.STATUS_CHOICES,
        verbose_name="Nuevo estado"
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name="Cambiado por"
    )
    notes = models.TextField(
        blank=True,
        verbose_name="Notas",
        help_text="Razón del cambio de estado"
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Historial de Estado"
        verbose_name_plural = "Historiales de Estado"
        ordering = ['-changed_at']

    def __str__(self):
        return f"{self.task.title}: {self.previous_status} → {self.new_status}"


class TaskAlert(models.Model):
    """
    Alertas y notificaciones para las tareas
    """
    ALERT_TYPES = [
        ('upcoming', 'Próxima a vencer'),
        ('overdue', 'Vencida'),
        ('completed', 'Completada'),
        ('cancelled', 'Cancelada'),
        ('critical', 'Crítica'),
    ]

    task = models.ForeignKey(
        DailyTask,
        on_delete=models.CASCADE,
        related_name='alerts',
        verbose_name="Tarea"
    )
    alert_type = models.CharField(
        max_length=20,
        choices=ALERT_TYPES,
        verbose_name="Tipo de alerta"
    )
    message = models.TextField(
        verbose_name="Mensaje"
    )
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name="Usuario objetivo",
        help_text="Usuario que debe recibir la alerta"
    )
    is_read = models.BooleanField(
        default=False,
        verbose_name="Leída"
    )
    is_dismissed = models.BooleanField(
        default=False,
        verbose_name="Descartada"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Leída en"
    )

    class Meta:
        verbose_name = "Alerta de Tarea"
        verbose_name_plural = "Alertas de Tareas"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['target_user', 'is_read']),
            models.Index(fields=['alert_type', 'created_at']),
        ]

    def __str__(self):
        return f"Alerta {self.alert_type} para {self.target_user.username}: {self.task.title}"

    def mark_as_read(self):
        """Marca la alerta como leída"""
        self.is_read = True
        self.read_at = timezone.now()
        self.save()

    def dismiss(self):
        """Descarta la alerta"""
        self.is_dismissed = True
        self.save()


class TaskExecution(models.Model):
    """
    Registro de ejecución de tareas para seguimiento detallado
    """
    RESULT_CHOICES = [
        ('completed', 'Completado'),
        ('partial', 'Parcialmente completado'),
        ('failed', 'Falló'),
        ('cancelled', 'Cancelado'),
        ('rescheduled', 'Reprogramado'),
    ]

    task = models.ForeignKey(
        DailyTask,
        on_delete=models.CASCADE,
        related_name='executions',
        verbose_name="Tarea"
    )
    executed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name="Ejecutado por"
    )
    executed_at = models.DateTimeField(
        verbose_name="Ejecutado en"
    )
    result = models.CharField(
        max_length=20,
        choices=RESULT_CHOICES,
        default='completed',
        verbose_name="Resultado"
    )
    notes = models.TextField(
        blank=True,
        verbose_name="Notas de ejecución",
        help_text="Observaciones sobre la ejecución de la tarea"
    )
    actual_duration = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Duración real (minutos)",
        help_text="Tiempo real que tomó completar la tarea"
    )
    
    # Campos para medicamentos/tratamientos
    medication_administered = models.TextField(
        blank=True,
        verbose_name="Medicamento administrado",
        help_text="Detalles del medicamento o tratamiento aplicado"
    )
    dosage = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Dosis",
        help_text="Dosis administrada"
    )
    administration_route = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Vía de administración",
        help_text="Oral, intravenosa, intramuscular, etc."
    )
    
    # Campos para observaciones clínicas
    vital_signs_notes = models.TextField(
        blank=True,
        verbose_name="Notas de signos vitales",
        help_text="Observaciones sobre signos vitales durante la ejecución"
    )
    behavioral_notes = models.TextField(
        blank=True,
        verbose_name="Notas de comportamiento",
        help_text="Observaciones sobre el comportamiento del animal"
    )
    
    # Campos para seguimiento
    next_action_required = models.BooleanField(
        default=False,
        verbose_name="Requiere acción de seguimiento"
    )
    next_action_notes = models.TextField(
        blank=True,
        verbose_name="Notas para próxima acción",
        help_text="Instrucciones para el siguiente paso del tratamiento"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Ejecución de Tarea"
        verbose_name_plural = "Ejecuciones de Tareas"
        ordering = ['-executed_at']

    def __str__(self):
        return f"Ejecución de {self.task.title} por {self.executed_by.get_full_name()}"

    @property
    def delay_minutes(self):
        """Calcula los minutos de retraso respecto a la hora programada"""
        if not self.task.scheduled_date or not self.task.scheduled_time:
            return None
        
        scheduled_datetime = timezone.make_aware(
            datetime.combine(self.task.scheduled_date, self.task.scheduled_time)
        )
        
        if self.executed_at > scheduled_datetime:
            return int((self.executed_at - scheduled_datetime).total_seconds() / 60)
        return 0

    @property
    def was_on_time(self):
        """Verifica si la tarea se ejecutó a tiempo (dentro de 15 minutos)"""
        delay = self.delay_minutes
        return delay is not None and delay <= 15


class DailyCareSettings(models.Model):
    """
    Configuraciones globales para el módulo de control diario
    """
    # Configuraciones de alertas
    default_alert_minutes = models.PositiveIntegerField(
        default=30,
        verbose_name="Minutos de alerta por defecto"
    )
    critical_task_alert_minutes = models.PositiveIntegerField(
        default=60,
        verbose_name="Minutos de alerta para tareas críticas"
    )
    
    # Configuraciones de horarios
    work_start_time = models.TimeField(
        default='08:00',
        verbose_name="Hora de inicio de jornada"
    )
    work_end_time = models.TimeField(
        default='18:00',
        verbose_name="Hora de fin de jornada"
    )
    
    # Configuraciones de notificaciones
    enable_email_notifications = models.BooleanField(
        default=True,
        verbose_name="Habilitar notificaciones por email"
    )
    enable_dashboard_alerts = models.BooleanField(
        default=True,
        verbose_name="Habilitar alertas en dashboard"
    )
    
    # Configuraciones de reportes
    auto_generate_daily_reports = models.BooleanField(
        default=False,
        verbose_name="Generar reportes diarios automáticamente"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Configuración de Control Diario"
        verbose_name_plural = "Configuraciones de Control Diario"

    def __str__(self):
        return "Configuraciones de Control Diario"

    @classmethod
    def get_settings(cls):
        """Obtiene o crea la configuración única del sistema"""
        settings, created = cls.objects.get_or_create(pk=1)
        return settings



from .models_evolution import Clinic, HospitalizationAttention, IntrahospitalEvolutionSheet, HourlyEvent


