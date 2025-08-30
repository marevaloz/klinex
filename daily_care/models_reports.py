from django.db import models
from django.conf import settings
from django.utils import timezone
from django.db.models import Avg, Count, Sum, Q
from datetime import datetime, timedelta
import json


class Report(models.Model):
    """
    Modelo para gestionar informes generados
    """
    REPORT_TYPES = [
        ('daily_summary', 'Resumen diario'),
        ('weekly_summary', 'Resumen semanal'),
        ('monthly_summary', 'Resumen mensual'),
        ('task_performance', 'Rendimiento de tareas'),
        ('veterinarian_workload', 'Carga de trabajo veterinarios'),
        ('pet_care_history', 'Historial de cuidados por mascota'),
        ('delay_analysis', 'Análisis de retrasos'),
        ('efficiency_report', 'Reporte de eficiencia'),
        ('custom', 'Personalizado'),
    ]
    
    FORMATS = [
        ('html', 'HTML'),
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
        ('json', 'JSON'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('generating', 'Generando'),
        ('completed', 'Completado'),
        ('failed', 'Fallido'),
    ]
    
    # Información básica
    title = models.CharField(
        max_length=200,
        verbose_name="Título"
    )
    report_type = models.CharField(
        max_length=30,
        choices=REPORT_TYPES,
        verbose_name="Tipo de reporte"
    )
    description = models.TextField(
        blank=True,
        verbose_name="Descripción"
    )
    
    # Usuario y permisos
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_reports',
        verbose_name="Creado por"
    )
    
    # Parámetros del reporte
    date_from = models.DateField(
        verbose_name="Fecha desde"
    )
    date_to = models.DateField(
        verbose_name="Fecha hasta"
    )
    
    # Filtros opcionales
    filter_pets = models.ManyToManyField(
        'clients_pets.Pet',
        blank=True,
        verbose_name="Filtrar por mascotas"
    )
    filter_veterinarians = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='filtered_reports',
        verbose_name="Filtrar por veterinarios"
    )
    filter_task_types = models.ManyToManyField(
        'TaskType',
        blank=True,
        verbose_name="Filtrar por tipos de tarea"
    )
    
    # Configuración
    format = models.CharField(
        max_length=10,
        choices=FORMATS,
        default='html',
        verbose_name="Formato"
    )
    include_charts = models.BooleanField(
        default=True,
        verbose_name="Incluir gráficos"
    )
    include_details = models.BooleanField(
        default=True,
        verbose_name="Incluir detalles"
    )
    
    # Estado y archivos
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="Estado"
    )
    file_path = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="Ruta del archivo"
    )
    file_size = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Tamaño del archivo (bytes)"
    )
    
    # Datos del reporte (JSON)
    data = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Datos del reporte"
    )
    
    # Metadatos
    generation_time = models.FloatField(
        null=True,
        blank=True,
        verbose_name="Tiempo de generación (segundos)"
    )
    error_message = models.TextField(
        blank=True,
        verbose_name="Mensaje de error"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Creado en"
    )
    generated_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Generado en"
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Expira en"
    )
    
    class Meta:
        verbose_name = "Reporte"
        verbose_name_plural = "Reportes"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['created_by', 'status']),
            models.Index(fields=['report_type', 'date_from', 'date_to']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.get_report_type_display()})"
    
    def generate_data(self):
        """Generar los datos del reporte según el tipo"""
        start_time = timezone.now()
        
        try:
            if self.report_type == 'daily_summary':
                self.data = self._generate_daily_summary()
            elif self.report_type == 'weekly_summary':
                self.data = self._generate_weekly_summary()
            elif self.report_type == 'monthly_summary':
                self.data = self._generate_monthly_summary()
            elif self.report_type == 'task_performance':
                self.data = self._generate_task_performance()
            elif self.report_type == 'veterinarian_workload':
                self.data = self._generate_veterinarian_workload()
            elif self.report_type == 'pet_care_history':
                self.data = self._generate_pet_care_history()
            elif self.report_type == 'delay_analysis':
                self.data = self._generate_delay_analysis()
            elif self.report_type == 'efficiency_report':
                self.data = self._generate_efficiency_report()
            
            self.status = 'completed'
            self.generated_at = timezone.now()
            self.generation_time = (timezone.now() - start_time).total_seconds()
            
        except Exception as e:
            self.status = 'failed'
            self.error_message = str(e)
        
        self.save()
    
    def _generate_daily_summary(self):
        """Generar resumen diario"""
        from .models import DailyTask
        
        data = {}
        current_date = self.date_from
        
        while current_date <= self.date_to:
            tasks = DailyTask.objects.filter(scheduled_date=current_date)
            
            # Aplicar filtros
            if self.filter_pets.exists():
                tasks = tasks.filter(pet__in=self.filter_pets.all())
            if self.filter_veterinarians.exists():
                tasks = tasks.filter(assigned_to__in=self.filter_veterinarians.all())
            if self.filter_task_types.exists():
                tasks = tasks.filter(task_type__in=self.filter_task_types.all())
            
            day_data = {
                'date': current_date.isoformat(),
                'total_tasks': tasks.count(),
                'completed_tasks': tasks.filter(status='completed').count(),
                'pending_tasks': tasks.filter(status='planned').count(),
                'in_progress_tasks': tasks.filter(status='in_progress').count(),
                'cancelled_tasks': tasks.filter(status='cancelled').count(),
                'overdue_tasks': tasks.filter(
                    status__in=['planned', 'in_progress'],
                    scheduled_date__lt=timezone.now().date()
                ).count(),
                'critical_tasks': tasks.filter(is_critical=True).count(),
                'completion_rate': 0,
                'average_delay': 0,
                'tasks_by_type': {},
                'tasks_by_veterinarian': {},
            }
            
            # Calcular tasa de completación
            if day_data['total_tasks'] > 0:
                day_data['completion_rate'] = round(
                    (day_data['completed_tasks'] / day_data['total_tasks']) * 100, 2
                )
            
            # Calcular retraso promedio
            completed_tasks = tasks.filter(status='completed', completed_at__isnull=False)
            if completed_tasks.exists():
                delays = []
                for task in completed_tasks:
                    scheduled_datetime = timezone.make_aware(
                        datetime.combine(task.scheduled_date, task.scheduled_time)
                    )
                    if task.completed_at > scheduled_datetime:
                        delay = (task.completed_at - scheduled_datetime).total_seconds() / 60
                        delays.append(delay)
                
                if delays:
                    day_data['average_delay'] = round(sum(delays) / len(delays), 2)
            
            # Tareas por tipo
            task_types = tasks.values('task_type__name').annotate(count=Count('id'))
            for item in task_types:
                day_data['tasks_by_type'][item['task_type__name']] = item['count']
            
            # Tareas por veterinario
            vets = tasks.filter(assigned_to__isnull=False).values(
                'assigned_to__first_name', 'assigned_to__last_name'
            ).annotate(count=Count('id'))
            for item in vets:
                vet_name = f"{item['assigned_to__first_name']} {item['assigned_to__last_name']}"
                day_data['tasks_by_veterinarian'][vet_name] = item['count']
            
            data[current_date.isoformat()] = day_data
            current_date += timedelta(days=1)
        
        return data
    
    def _generate_task_performance(self):
        """Generar análisis de rendimiento de tareas"""
        from .models import DailyTask
        
        tasks = DailyTask.objects.filter(
            scheduled_date__gte=self.date_from,
            scheduled_date__lte=self.date_to
        )
        
        # Aplicar filtros
        if self.filter_pets.exists():
            tasks = tasks.filter(pet__in=self.filter_pets.all())
        if self.filter_veterinarians.exists():
            tasks = tasks.filter(assigned_to__in=self.filter_veterinarians.all())
        if self.filter_task_types.exists():
            tasks = tasks.filter(task_type__in=self.filter_task_types.all())
        
        data = {
            'summary': {
                'total_tasks': tasks.count(),
                'completed_tasks': tasks.filter(status='completed').count(),
                'completion_rate': 0,
                'average_completion_time': 0,
                'on_time_completion_rate': 0,
            },
            'by_task_type': {},
            'by_veterinarian': {},
            'by_priority': {},
            'time_analysis': {
                'peak_hours': {},
                'completion_times': {},
            }
        }
        
        # Calcular métricas generales
        total = data['summary']['total_tasks']
        completed = data['summary']['completed_tasks']
        
        if total > 0:
            data['summary']['completion_rate'] = round((completed / total) * 100, 2)
        
        # Análisis por tipo de tarea
        task_types = tasks.values('task_type__name').annotate(
            total=Count('id'),
            completed=Count('id', filter=Q(status='completed')),
            avg_duration=Avg('estimated_duration')
        )
        
        for item in task_types:
            type_name = item['task_type__name']
            completion_rate = 0
            if item['total'] > 0:
                completion_rate = round((item['completed'] / item['total']) * 100, 2)
            
            data['by_task_type'][type_name] = {
                'total_tasks': item['total'],
                'completed_tasks': item['completed'],
                'completion_rate': completion_rate,
                'average_duration': round(item['avg_duration'] or 0, 2),
            }
        
        # Análisis por veterinario
        vets = tasks.filter(assigned_to__isnull=False).values(
            'assigned_to__first_name', 'assigned_to__last_name'
        ).annotate(
            total=Count('id'),
            completed=Count('id', filter=Q(status='completed'))
        )
        
        for item in vets:
            vet_name = f"{item['assigned_to__first_name']} {item['assigned_to__last_name']}"
            completion_rate = 0
            if item['total'] > 0:
                completion_rate = round((item['completed'] / item['total']) * 100, 2)
            
            data['by_veterinarian'][vet_name] = {
                'total_tasks': item['total'],
                'completed_tasks': item['completed'],
                'completion_rate': completion_rate,
            }
        
        return data
    
    def _generate_delay_analysis(self):
        """Generar análisis de retrasos"""
        from .models import DailyTask
        
        completed_tasks = DailyTask.objects.filter(
            scheduled_date__gte=self.date_from,
            scheduled_date__lte=self.date_to,
            status='completed',
            completed_at__isnull=False
        )
        
        # Aplicar filtros
        if self.filter_pets.exists():
            completed_tasks = completed_tasks.filter(pet__in=self.filter_pets.all())
        if self.filter_veterinarians.exists():
            completed_tasks = completed_tasks.filter(assigned_to__in=self.filter_veterinarians.all())
        if self.filter_task_types.exists():
            completed_tasks = completed_tasks.filter(task_type__in=self.filter_task_types.all())
        
        data = {
            'summary': {
                'total_completed': completed_tasks.count(),
                'on_time': 0,
                'delayed': 0,
                'early': 0,
                'average_delay': 0,
                'max_delay': 0,
                'on_time_percentage': 0,
            },
            'delay_distribution': {
                '0-15_min': 0,
                '15-30_min': 0,
                '30-60_min': 0,
                '60-120_min': 0,
                'over_120_min': 0,
            },
            'by_task_type': {},
            'by_veterinarian': {},
            'by_hour': {},
        }
        
        delays = []
        delay_by_type = {}
        delay_by_vet = {}
        delay_by_hour = {}
        
        for task in completed_tasks:
            scheduled_datetime = timezone.make_aware(
                datetime.combine(task.scheduled_date, task.scheduled_time)
            )
            
            delay_minutes = (task.completed_at - scheduled_datetime).total_seconds() / 60
            delays.append(delay_minutes)
            
            # Clasificar retraso
            if delay_minutes <= 0:
                data['summary']['early'] += 1
            elif delay_minutes <= 15:
                data['summary']['on_time'] += 1
                data['delay_distribution']['0-15_min'] += 1
            else:
                data['summary']['delayed'] += 1
                if delay_minutes <= 30:
                    data['delay_distribution']['15-30_min'] += 1
                elif delay_minutes <= 60:
                    data['delay_distribution']['30-60_min'] += 1
                elif delay_minutes <= 120:
                    data['delay_distribution']['60-120_min'] += 1
                else:
                    data['delay_distribution']['over_120_min'] += 1
            
            # Por tipo de tarea
            task_type = task.task_type.name
            if task_type not in delay_by_type:
                delay_by_type[task_type] = []
            delay_by_type[task_type].append(delay_minutes)
            
            # Por veterinario
            if task.assigned_to:
                vet_name = task.assigned_to.get_full_name()
                if vet_name not in delay_by_vet:
                    delay_by_vet[vet_name] = []
                delay_by_vet[vet_name].append(delay_minutes)
            
            # Por hora
            hour = task.scheduled_time.hour
            if hour not in delay_by_hour:
                delay_by_hour[hour] = []
            delay_by_hour[hour].append(delay_minutes)
        
        # Calcular estadísticas generales
        if delays:
            data['summary']['average_delay'] = round(sum(delays) / len(delays), 2)
            data['summary']['max_delay'] = round(max(delays), 2)
        
        total = data['summary']['total_completed']
        if total > 0:
            data['summary']['on_time_percentage'] = round(
                ((data['summary']['on_time'] + data['summary']['early']) / total) * 100, 2
            )
        
        # Estadísticas por tipo de tarea
        for task_type, type_delays in delay_by_type.items():
            data['by_task_type'][task_type] = {
                'count': len(type_delays),
                'average_delay': round(sum(type_delays) / len(type_delays), 2),
                'max_delay': round(max(type_delays), 2),
                'on_time_count': len([d for d in type_delays if d <= 15]),
            }
        
        # Estadísticas por veterinario
        for vet_name, vet_delays in delay_by_vet.items():
            data['by_veterinarian'][vet_name] = {
                'count': len(vet_delays),
                'average_delay': round(sum(vet_delays) / len(vet_delays), 2),
                'max_delay': round(max(vet_delays), 2),
                'on_time_count': len([d for d in vet_delays if d <= 15]),
            }
        
        # Estadísticas por hora
        for hour, hour_delays in delay_by_hour.items():
            data['by_hour'][f"{hour:02d}:00"] = {
                'count': len(hour_delays),
                'average_delay': round(sum(hour_delays) / len(hour_delays), 2),
            }
        
        return data
    
    def _generate_weekly_summary(self):
        """Generar resumen semanal"""
        # Implementación similar a daily_summary pero agrupando por semanas
        pass
    
    def _generate_monthly_summary(self):
        """Generar resumen mensual"""
        # Implementación similar a daily_summary pero agrupando por meses
        pass
    
    def _generate_veterinarian_workload(self):
        """Generar análisis de carga de trabajo de veterinarios"""
        # Implementación para analizar la distribución de trabajo entre veterinarios
        pass
    
    def _generate_pet_care_history(self):
        """Generar historial de cuidados por mascota"""
        # Implementación para mostrar el historial completo de cuidados de mascotas
        pass
    
    def _generate_efficiency_report(self):
        """Generar reporte de eficiencia"""
        # Implementación para analizar la eficiencia del equipo y procesos
        pass


class ReportSchedule(models.Model):
    """
    Programación automática de reportes
    """
    FREQUENCIES = [
        ('daily', 'Diario'),
        ('weekly', 'Semanal'),
        ('monthly', 'Mensual'),
        ('quarterly', 'Trimestral'),
    ]
    
    name = models.CharField(
        max_length=200,
        verbose_name="Nombre"
    )
    report_type = models.CharField(
        max_length=30,
        choices=Report.REPORT_TYPES,
        verbose_name="Tipo de reporte"
    )
    frequency = models.CharField(
        max_length=20,
        choices=FREQUENCIES,
        verbose_name="Frecuencia"
    )
    
    # Configuración
    is_active = models.BooleanField(
        default=True,
        verbose_name="Activo"
    )
    recipients = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name="Destinatarios"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Creado en"
    )
    last_run = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Última ejecución"
    )
    next_run = models.DateTimeField(
        verbose_name="Próxima ejecución"
    )
    
    class Meta:
        verbose_name = "Programación de reporte"
        verbose_name_plural = "Programaciones de reportes"
    
    def __str__(self):
        return f"{self.name} ({self.get_frequency_display()})"

