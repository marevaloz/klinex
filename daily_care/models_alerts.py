from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import datetime, timedelta


class Alert(models.Model):
    """
    Modelo para gestionar alertas del sistema
    """
    ALERT_TYPES = [
        ('task_due', 'Tarea por vencer'),
        ('task_overdue', 'Tarea vencida'),
        ('task_critical', 'Tarea crítica'),
        ('schedule_conflict', 'Conflicto de horario'),
        ('workload_high', 'Carga de trabajo alta'),
        ('pet_attention', 'Atención especial requerida'),
        ('medication_reminder', 'Recordatorio de medicación'),
        ('system_notification', 'Notificación del sistema'),
    ]
    
    PRIORITY_LEVELS = [
        ('low', 'Baja'),
        ('normal', 'Normal'),
        ('high', 'Alta'),
        ('critical', 'Crítica'),
    ]
    
    # Información básica
    alert_type = models.CharField(
        max_length=20,
        choices=ALERT_TYPES,
        verbose_name="Tipo de alerta"
    )
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_LEVELS,
        default='normal',
        verbose_name="Prioridad"
    )
    title = models.CharField(
        max_length=200,
        verbose_name="Título"
    )
    message = models.TextField(
        verbose_name="Mensaje"
    )
    
    # Usuarios objetivo
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_alerts',
        verbose_name="Usuario objetivo",
        null=True,
        blank=True
    )
    target_role = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Rol objetivo",
        help_text="Si se especifica, la alerta se enviará a todos los usuarios con este rol"
    )
    
    # Relaciones opcionales
    related_task = models.ForeignKey(
        'DailyTask',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='daily_care_alerts',
        verbose_name="Tarea relacionada"
    )
    related_pet = models.ForeignKey(
        'clients_pets.Pet',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='daily_care_alerts',
        verbose_name="Mascota relacionada"
    )
    
    # Estado y tiempo
    is_read = models.BooleanField(
        default=False,
        verbose_name="Leída"
    )
    is_dismissed = models.BooleanField(
        default=False,
        verbose_name="Descartada"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Activa"
    )
    
    # Configuración de tiempo
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Creada en"
    )
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Leída en"
    )
    dismissed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Descartada en"
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Expira en",
        help_text="La alerta se ocultará automáticamente después de esta fecha"
    )
    
    # Configuración de repetición
    is_recurring = models.BooleanField(
        default=False,
        verbose_name="Recurrente"
    )
    recurrence_interval = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Intervalo de recurrencia (minutos)"
    )
    last_sent = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Último envío"
    )
    
    # Metadatos adicionales
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Metadatos adicionales"
    )
    
    class Meta:
        verbose_name = "Alerta"
        verbose_name_plural = "Alertas"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['target_user', 'is_read', 'is_active']),
            models.Index(fields=['alert_type', 'priority']),
            models.Index(fields=['created_at']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"{self.get_alert_type_display()}: {self.title}"
    
    def mark_as_read(self, user=None):
        """Marcar la alerta como leída"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    def dismiss(self, user=None):
        """Descartar la alerta"""
        if not self.is_dismissed:
            self.is_dismissed = True
            self.dismissed_at = timezone.now()
            self.save(update_fields=['is_dismissed', 'dismissed_at'])
    
    def is_expired(self):
        """Verificar si la alerta ha expirado"""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False
    
    def should_send_recurring(self):
        """Verificar si debe enviarse una alerta recurrente"""
        if not self.is_recurring or not self.recurrence_interval:
            return False
        
        if not self.last_sent:
            return True
        
        next_send = self.last_sent + timedelta(minutes=self.recurrence_interval)
        return timezone.now() >= next_send
    
    @classmethod
    def create_task_due_alert(cls, task, minutes_before=30):
        """Crear alerta para tarea que vence pronto"""
        return cls.objects.create(
            alert_type='task_due',
            priority='normal' if not task.is_critical else 'high',
            title=f"Tarea por vencer: {task.title}",
            message=f"La tarea '{task.title}' para {task.pet.name} vence en {minutes_before} minutos.",
            target_user=task.assigned_to,
            related_task=task,
            related_pet=task.pet,
            expires_at=timezone.now() + timedelta(hours=2),
            metadata={
                'minutes_before': minutes_before,
                'scheduled_time': task.scheduled_time.strftime('%H:%M'),
                'pet_name': task.pet.name,
            }
        )
    
    @classmethod
    def create_task_overdue_alert(cls, task):
        """Crear alerta para tarea vencida"""
        delay_minutes = int((timezone.now() - timezone.make_aware(
            datetime.combine(task.scheduled_date, task.scheduled_time)
        )).total_seconds() / 60)
        
        return cls.objects.create(
            alert_type='task_overdue',
            priority='high' if not task.is_critical else 'critical',
            title=f"Tarea vencida: {task.title}",
            message=f"La tarea '{task.title}' para {task.pet.name} está vencida por {delay_minutes} minutos.",
            target_user=task.assigned_to,
            related_task=task,
            related_pet=task.pet,
            is_recurring=True,
            recurrence_interval=60,  # Recordar cada hora
            metadata={
                'delay_minutes': delay_minutes,
                'scheduled_time': task.scheduled_time.strftime('%H:%M'),
                'pet_name': task.pet.name,
            }
        )
    
    @classmethod
    def create_workload_alert(cls, user, task_count, date):
        """Crear alerta por alta carga de trabajo"""
        return cls.objects.create(
            alert_type='workload_high',
            priority='normal',
            title=f"Carga de trabajo alta",
            message=f"Tienes {task_count} tareas programadas para {date.strftime('%d/%m/%Y')}.",
            target_user=user,
            expires_at=timezone.now() + timedelta(days=1),
            metadata={
                'task_count': task_count,
                'date': date.isoformat(),
            }
        )


class AlertPreference(models.Model):
    """
    Preferencias de alertas por usuario
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='alert_preferences',
        verbose_name="Usuario"
    )
    
    # Configuración por tipo de alerta
    task_due_enabled = models.BooleanField(
        default=True,
        verbose_name="Alertas de tareas por vencer"
    )
    task_due_minutes = models.PositiveIntegerField(
        default=30,
        verbose_name="Minutos antes para alerta de vencimiento"
    )
    
    task_overdue_enabled = models.BooleanField(
        default=True,
        verbose_name="Alertas de tareas vencidas"
    )
    
    workload_alerts_enabled = models.BooleanField(
        default=True,
        verbose_name="Alertas de carga de trabajo"
    )
    workload_threshold = models.PositiveIntegerField(
        default=10,
        verbose_name="Umbral de tareas para alerta de carga"
    )
    
    critical_task_alerts = models.BooleanField(
        default=True,
        verbose_name="Alertas especiales para tareas críticas"
    )
    
    # Configuración de notificaciones
    email_notifications = models.BooleanField(
        default=False,
        verbose_name="Notificaciones por email"
    )
    
    browser_notifications = models.BooleanField(
        default=True,
        verbose_name="Notificaciones en navegador"
    )
    
    # Horarios de notificación
    notification_start_time = models.TimeField(
        default='08:00',
        verbose_name="Hora de inicio de notificaciones"
    )
    notification_end_time = models.TimeField(
        default='20:00',
        verbose_name="Hora de fin de notificaciones"
    )
    
    # Días de la semana (1=Lunes, 7=Domingo)
    notification_days = models.CharField(
        max_length=20,
        default='1,2,3,4,5,6,7',
        verbose_name="Días de notificación",
        help_text="Días de la semana separados por comas (1=Lunes, 7=Domingo)"
    )
    
    class Meta:
        verbose_name = "Preferencia de alerta"
        verbose_name_plural = "Preferencias de alertas"
    
    def __str__(self):
        return f"Preferencias de {self.user.get_full_name()}"
    
    def is_notification_time(self):
        """Verificar si es hora de enviar notificaciones"""
        now = timezone.now()
        current_time = now.time()
        current_weekday = str(now.weekday() + 1)  # Django usa 0-6, necesitamos 1-7
        
        # Verificar día de la semana
        if current_weekday not in self.notification_days.split(','):
            return False
        
        # Verificar hora
        return self.notification_start_time <= current_time <= self.notification_end_time


class AlertLog(models.Model):
    """
    Log de alertas enviadas para auditoría
    """
    alert = models.ForeignKey(
        Alert,
        on_delete=models.CASCADE,
        related_name='logs',
        verbose_name="Alerta"
    )
    
    action = models.CharField(
        max_length=20,
        choices=[
            ('created', 'Creada'),
            ('sent', 'Enviada'),
            ('read', 'Leída'),
            ('dismissed', 'Descartada'),
            ('expired', 'Expirada'),
        ],
        verbose_name="Acción"
    )
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Usuario"
    )
    
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha y hora"
    )
    
    details = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Detalles adicionales"
    )
    
    class Meta:
        verbose_name = "Log de alerta"
        verbose_name_plural = "Logs de alertas"
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.alert.title} - {self.get_action_display()}"

