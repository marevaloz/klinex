from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from clients_pets.models import Pet

class Attention(models.Model):
    """
    Modelo para representar una atención médica
    """
    ATTENTION_TYPE_CHOICES = [
        ('scheduled', 'Agendada'),
        ('walk_in', 'Ambulatoria'),
        ('emergency', 'Urgencia'),
        ('hospitalization', 'Hospitalización'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('in_progress', 'En Progreso'),
        ('completed', 'Completada'),
        ('cancelled', 'Cancelada'),
    ]
    
    pet = models.ForeignKey(
        Pet,
        on_delete=models.CASCADE,
        related_name='attentions',
        verbose_name='Mascota'
    )
    
    attention_type = models.CharField(
        max_length=20,
        choices=ATTENTION_TYPE_CHOICES,
        verbose_name='Tipo de Atención'
    )
    
    veterinarian = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attentions_as_vet',
        limit_choices_to={'role': 'veterinarian'},
        verbose_name='Veterinario',
        null=True,
        blank=True
    )
    
    technician = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='attentions_as_tech',
        limit_choices_to={'role': 'technician'},
        verbose_name='Técnico'
    )
    
    date_time = models.DateTimeField(
        default=timezone.now,
        verbose_name='Fecha y Hora'
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Estado'
    )
    
    reason = models.CharField(
        max_length=200,
        verbose_name='Motivo de Consulta'
    )
    
    anamnesis = models.TextField(
        blank=True,
        null=True,
        verbose_name='Anamnesis',
        help_text='Historia clínica y síntomas reportados'
    )
    
    physical_examination = models.TextField(
        blank=True,
        null=True,
        verbose_name='Examen Físico'
    )
    
    # Los signos vitales ahora se manejan a través del modelo VitalSignReading
    # que permite configuración dinámica de parámetros
    
    diagnosis = models.TextField(
        blank=True,
        null=True,
        verbose_name='Diagnóstico'
    )
    
    differential_diagnosis = models.TextField(
        blank=True,
        null=True,
        verbose_name='Diagnóstico Diferencial'
    )
    
    treatment = models.TextField(
        blank=True,
        null=True,
        verbose_name='Tratamiento'
    )
    
    recommendations = models.TextField(
        blank=True,
        null=True,
        verbose_name='Recomendaciones'
    )
    
    next_appointment = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Próxima Cita'
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas Adicionales'
    )
    
    total_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Costo Total'
    )
    
    is_paid = models.BooleanField(
        default=False,
        verbose_name='Pagado'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Atención'
        verbose_name_plural = 'Atenciones'
        ordering = ['-date_time']
    
    def __str__(self):
        return f"{self.pet.name} - {self.get_attention_type_display()} ({self.date_time.strftime('%d/%m/%Y %H:%M')})"
    
    def get_duration(self):
        """
        Calcula la duración de la atención si está completada
        """
        if self.status == 'completed' and hasattr(self, 'end_time'):
            duration = self.end_time - self.date_time
            return duration
        return None
    
    def get_vital_signs_by_category(self):
        """
        Retorna los signos vitales agrupados por categoría
        """
        readings = self.vital_sign_readings.select_related('parameter').all()
        categories = {}
        
        for reading in readings:
            # Obtener categorías del parámetro
            param_categories = reading.parameter.categories.all()
            
            if param_categories.exists():
                for cat_rel in param_categories:
                    category = cat_rel.category
                    if category.name not in categories:
                        categories[category.name] = {
                            'category': category,
                            'readings': []
                        }
                    categories[category.name]['readings'].append(reading)
            else:
                # Si no tiene categoría, ponerlo en "General"
                if 'General' not in categories:
                    categories['General'] = {
                        'category': None,
                        'readings': []
                    }
                categories['General']['readings'].append(reading)
        
        return categories
    
    def get_vital_signs_summary(self):
        """
        Retorna un resumen de los signos vitales con alertas
        """
        readings = self.vital_sign_readings.select_related('parameter').all()
        summary = {
            'total': readings.count(),
            'normal': 0,
            'abnormal': 0,
            'unknown': 0,
            'alerts': []
        }
        
        for reading in readings:
            if reading.is_normal is True:
                summary['normal'] += 1
            elif reading.is_normal is False:
                summary['abnormal'] += 1
                summary['alerts'].append({
                    'parameter': reading.parameter.name,
                    'value': reading.get_display_value(),
                    'normal_range': f"{reading.parameter.normal_min}-{reading.parameter.normal_max} {reading.parameter.get_display_unit()}" if reading.parameter.normal_min and reading.parameter.normal_max else None
                })
            else:
                summary['unknown'] += 1
        
        return summary
    
    def has_vital_signs(self):
        """
        Verifica si la atención tiene signos vitales registrados
        """
        return self.vital_sign_readings.exists()
    
    def get_applicable_vital_sign_parameters(self):
        """
        Retorna los parámetros de signos vitales aplicables para la especie de la mascota
        """
        pet_species = getattr(self.pet, 'species', 'canine').lower()
        
        # Mapear especies de mascota a especies de parámetros
        species_mapping = {
            'perro': 'canine',
            'gato': 'feline',
            'ave': 'avian',
            'reptil': 'reptile',
            'canino': 'canine',
            'felino': 'feline'
        }
        
        mapped_species = species_mapping.get(pet_species, pet_species)
        
        # Obtener parámetros aplicables
        return VitalSignParameter.objects.filter(
            models.Q(species=mapped_species) | models.Q(species='all'),
            is_active=True
        ).order_by('order', 'name')


class FileAttachment(models.Model):
    """
    Modelo para gestionar archivos adjuntos a las atenciones
    """
    FILE_TYPE_CHOICES = [
        ('image', 'Imagen'),
        ('document', 'Documento'),
        ('prescription', 'Receta'),
        ('lab_result', 'Resultado de Laboratorio'),
        ('xray', 'Radiografía'),
        ('other', 'Otro'),
    ]
    
    attention = models.ForeignKey(
        Attention,
        on_delete=models.CASCADE,
        related_name='attachments',
        verbose_name='Atención'
    )
    
    file = models.FileField(
        upload_to='clinical_files/%Y/%m/',
        verbose_name='Archivo'
    )
    
    file_type = models.CharField(
        max_length=20,
        choices=FILE_TYPE_CHOICES,
        default='other',
        verbose_name='Tipo de Archivo'
    )
    
    title = models.CharField(
        max_length=200,
        verbose_name='Título'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='Subido por'
    )
    
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Archivo Adjunto'
        verbose_name_plural = 'Archivos Adjuntos'
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.title} - {self.attention}"


class VitalSignTemplate(models.Model):
    """
    Plantilla para definir qué signos vitales e indicadores médicos capturar
    """
    name = models.CharField(
        max_length=100,
        verbose_name='Nombre de la Plantilla'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    # Configuración de campos en JSON
    fields_config = models.JSONField(
        default=dict,
        verbose_name='Configuración de Campos',
        help_text='Definición de campos, tipos, unidades, rangos normales, etc.'
    )
    
    species = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Especie',
        help_text='Especie específica para esta plantilla (opcional)'
    )
    
    is_default = models.BooleanField(
        default=False,
        verbose_name='Plantilla por Defecto'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Plantilla de Signos Vitales'
        verbose_name_plural = 'Plantillas de Signos Vitales'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class MedicalHistory(models.Model):
    """
    Historial médico resumido por mascota
    """
    pet = models.OneToOneField(
        Pet,
        on_delete=models.CASCADE,
        related_name='medical_history',
        verbose_name='Mascota'
    )
    
    allergies = models.TextField(
        blank=True,
        null=True,
        verbose_name='Alergias'
    )
    
    chronic_conditions = models.TextField(
        blank=True,
        null=True,
        verbose_name='Condiciones Crónicas'
    )
    
    current_medications = models.TextField(
        blank=True,
        null=True,
        verbose_name='Medicamentos Actuales'
    )
    
    vaccination_status = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Estado de Vacunación'
    )
    
    surgical_history = models.TextField(
        blank=True,
        null=True,
        verbose_name='Historial Quirúrgico'
    )
    
    behavioral_notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas de Comportamiento'
    )
    
    diet_restrictions = models.TextField(
        blank=True,
        null=True,
        verbose_name='Restricciones Dietéticas'
    )
    
    last_updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Última Actualización por'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Historial Médico'
        verbose_name_plural = 'Historiales Médicos'
    
    def __str__(self):
        return f"Historial médico de {self.pet.name}"
    
    def get_last_attention(self):
        """
        Retorna la última atención de la mascota
        """
        return self.pet.attentions.filter(status='completed').first()
    
    def get_total_attentions(self):
        """
        Retorna el número total de atenciones
        """
        return self.pet.attentions.count()


class TreatmentPlan(models.Model):
    """
    Plan de tratamiento para una atención específica
    """
    attention = models.OneToOneField(
        Attention,
        on_delete=models.CASCADE,
        related_name='treatment_plan',
        verbose_name='Atención'
    )
    
    start_date = models.DateField(
        default=timezone.now,
        verbose_name='Fecha de Inicio'
    )
    
    end_date = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Fin'
    )
    
    objectives = models.TextField(
        verbose_name='Objetivos del Tratamiento'
    )
    
    medications = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Medicamentos',
        help_text='Lista de medicamentos con dosis, frecuencia, duración'
    )
    
    procedures = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Procedimientos',
        help_text='Lista de procedimientos a realizar'
    )
    
    follow_up_schedule = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Cronograma de Seguimiento'
    )
    
    special_instructions = models.TextField(
        blank=True,
        null=True,
        verbose_name='Instrucciones Especiales'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Plan de Tratamiento'
        verbose_name_plural = 'Planes de Tratamiento'
    
    def __str__(self):
        return f"Plan de tratamiento - {self.attention}"



# ===== MODELOS PARA SIGNOS VITALES DINÁMICOS =====

class VitalSignParameter(models.Model):
    """
    Modelo para definir parámetros de signos vitales configurables
    """
    PARAMETER_TYPE_CHOICES = [
        ('numeric', 'Numérico'),
        ('select', 'Selección'),
        ('boolean', 'Sí/No'),
        ('text', 'Texto'),
    ]
    
    UNIT_CHOICES = [
        ('celsius', '°C'),
        ('fahrenheit', '°F'),
        ('kg', 'kg'),
        ('g', 'g'),
        ('cm', 'cm'),
        ('m', 'm'),
        ('bpm', 'BPM'),
        ('rpm', 'RPM'),
        ('mmhg', 'mmHg'),
        ('percent', '%'),
        ('mg_dl', 'mg/dL'),
        ('ml', 'mL'),
        ('none', 'Sin unidad'),
    ]
    
    SPECIES_CHOICES = [
        ('all', 'Todas las especies'),
        ('canine', 'Canino'),
        ('feline', 'Felino'),
        ('avian', 'Ave'),
        ('reptile', 'Reptil'),
        ('exotic', 'Exótico'),
    ]
    
    name = models.CharField(
        max_length=100,
        verbose_name='Nombre del Parámetro'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    parameter_type = models.CharField(
        max_length=20,
        choices=PARAMETER_TYPE_CHOICES,
        verbose_name='Tipo de Parámetro'
    )
    
    unit = models.CharField(
        max_length=20,
        choices=UNIT_CHOICES,
        default='none',
        verbose_name='Unidad'
    )
    
    # Para parámetros numéricos
    min_value = models.FloatField(
        blank=True,
        null=True,
        verbose_name='Valor Mínimo'
    )
    
    max_value = models.FloatField(
        blank=True,
        null=True,
        verbose_name='Valor Máximo'
    )
    
    normal_min = models.FloatField(
        blank=True,
        null=True,
        verbose_name='Rango Normal Mínimo'
    )
    
    normal_max = models.FloatField(
        blank=True,
        null=True,
        verbose_name='Rango Normal Máximo'
    )
    
    decimal_places = models.IntegerField(
        default=1,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
        verbose_name='Decimales'
    )
    
    # Para parámetros de selección
    options = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Opciones',
        help_text='Lista de opciones para parámetros de selección'
    )
    
    # Configuración de aplicabilidad
    species = models.CharField(
        max_length=20,
        choices=SPECIES_CHOICES,
        default='all',
        verbose_name='Especie Aplicable'
    )
    
    is_required = models.BooleanField(
        default=False,
        verbose_name='Obligatorio'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    order = models.IntegerField(
        default=0,
        verbose_name='Orden de Visualización'
    )
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Creado por'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Parámetro de Signo Vital'
        verbose_name_plural = 'Parámetros de Signos Vitales'
        ordering = ['order', 'name']
        unique_together = ['name', 'species']
    
    def __str__(self):
        return f"{self.name} ({self.get_parameter_type_display()})"
    
    def get_display_unit(self):
        """Retorna la unidad para mostrar"""
        if self.unit == 'none':
            return ''
        return self.get_unit_display()
    
    def validate_value(self, value):
        """Valida si un valor es válido para este parámetro"""
        if self.parameter_type == 'numeric':
            try:
                float_value = float(value)
                if self.min_value is not None and float_value < self.min_value:
                    return False, f"Valor debe ser mayor o igual a {self.min_value}"
                if self.max_value is not None and float_value > self.max_value:
                    return False, f"Valor debe ser menor o igual a {self.max_value}"
                return True, None
            except (ValueError, TypeError):
                return False, "Valor debe ser numérico"
        
        elif self.parameter_type == 'select':
            if value not in self.options:
                return False, f"Valor debe ser una de las opciones: {', '.join(self.options)}"
            return True, None
        
        elif self.parameter_type == 'boolean':
            if value not in ['true', 'false', True, False, 'sí', 'no', 'si', 'no']:
                return False, "Valor debe ser Sí o No"
            return True, None
        
        return True, None
    
    def is_value_normal(self, value):
        """Determina si un valor está en el rango normal"""
        if self.parameter_type == 'numeric' and self.normal_min is not None and self.normal_max is not None:
            try:
                float_value = float(value)
                return self.normal_min <= float_value <= self.normal_max
            except (ValueError, TypeError):
                return None
        return None


class VitalSignCategory(models.Model):
    """
    Categorías para agrupar parámetros de signos vitales
    """
    name = models.CharField(
        max_length=100,
        verbose_name='Nombre de la Categoría'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    color = models.CharField(
        max_length=7,
        default='#007bff',
        verbose_name='Color',
        help_text='Color en formato hexadecimal (#RRGGBB)'
    )
    
    icon = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Icono',
        help_text='Clase de icono Bootstrap Icons'
    )
    
    order = models.IntegerField(
        default=0,
        verbose_name='Orden'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Categoría de Signos Vitales'
        verbose_name_plural = 'Categorías de Signos Vitales'
        ordering = ['order', 'name']
    
    def __str__(self):
        return self.name


class VitalSignParameterCategory(models.Model):
    """
    Relación entre parámetros y categorías
    """
    parameter = models.ForeignKey(
        VitalSignParameter,
        on_delete=models.CASCADE,
        related_name='categories'
    )
    
    category = models.ForeignKey(
        VitalSignCategory,
        on_delete=models.CASCADE,
        related_name='parameters'
    )
    
    order_in_category = models.IntegerField(
        default=0,
        verbose_name='Orden en Categoría'
    )
    
    class Meta:
        verbose_name = 'Parámetro en Categoría'
        verbose_name_plural = 'Parámetros en Categorías'
        ordering = ['order_in_category']
        unique_together = ['parameter', 'category']


class VitalSignReading(models.Model):
    """
    Modelo para almacenar las lecturas de signos vitales de una atención
    """
    attention = models.ForeignKey(
        Attention,
        on_delete=models.CASCADE,
        related_name='vital_sign_readings',
        verbose_name='Atención'
    )
    
    parameter = models.ForeignKey(
        VitalSignParameter,
        on_delete=models.CASCADE,
        verbose_name='Parámetro'
    )
    
    # Valor almacenado como texto para flexibilidad
    value = models.TextField(
        verbose_name='Valor'
    )
    
    # Valor numérico para facilitar consultas y análisis
    numeric_value = models.FloatField(
        blank=True,
        null=True,
        verbose_name='Valor Numérico'
    )
    
    is_normal = models.BooleanField(
        blank=True,
        null=True,
        verbose_name='¿Está en rango normal?'
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas'
    )
    
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Registrado por'
    )
    
    recorded_at = models.DateTimeField(
        default=timezone.now,
        verbose_name='Fecha de Registro'
    )
    
    class Meta:
        verbose_name = 'Lectura de Signo Vital'
        verbose_name_plural = 'Lecturas de Signos Vitales'
        ordering = ['-recorded_at']
        unique_together = ['attention', 'parameter']
    
    def __str__(self):
        return f"{self.parameter.name}: {self.value} ({self.attention})"
    
    def save(self, *args, **kwargs):
        # Intentar convertir a valor numérico si es posible
        if self.parameter.parameter_type == 'numeric':
            try:
                self.numeric_value = float(self.value)
                # Verificar si está en rango normal
                self.is_normal = self.parameter.is_value_normal(self.value)
            except (ValueError, TypeError):
                self.numeric_value = None
                self.is_normal = None
        elif self.parameter.parameter_type == 'boolean':
            # Normalizar valores booleanos
            if self.value.lower() in ['true', 'sí', 'si', '1', 'yes']:
                self.value = 'Sí'
            elif self.value.lower() in ['false', 'no', '0']:
                self.value = 'No'
        
        super().save(*args, **kwargs)
    
    def get_display_value(self):
        """Retorna el valor formateado para mostrar"""
        if self.parameter.parameter_type == 'numeric' and self.numeric_value is not None:
            if self.parameter.decimal_places == 0:
                formatted_value = f"{int(self.numeric_value)}"
            else:
                formatted_value = f"{self.numeric_value:.{self.parameter.decimal_places}f}"
            
            unit = self.parameter.get_display_unit()
            if unit:
                return f"{formatted_value} {unit}"
            return formatted_value
        
        return self.value
    
    def get_status_class(self):
        """Retorna la clase CSS según el estado del valor"""
        if self.is_normal is True:
            return 'text-success'
        elif self.is_normal is False:
            return 'text-danger'
        return 'text-muted'


class VitalSignTemplateNew(models.Model):
    """
    Plantilla que define qué parámetros usar para diferentes especies o situaciones
    """
    name = models.CharField(
        max_length=100,
        verbose_name='Nombre de la Plantilla'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    species = models.CharField(
        max_length=20,
        choices=VitalSignParameter.SPECIES_CHOICES,
        default='all',
        verbose_name='Especie'
    )
    
    parameters = models.ManyToManyField(
        VitalSignParameter,
        through='VitalSignTemplateParameter',
        verbose_name='Parámetros'
    )
    
    is_default = models.BooleanField(
        default=False,
        verbose_name='Plantilla por Defecto'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Creado por'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Plantilla de Signos Vitales Nueva'
        verbose_name_plural = 'Plantillas de Signos Vitales Nuevas'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_species_display()})"


class VitalSignTemplateParameter(models.Model):
    """
    Relación entre plantillas y parámetros con configuración específica
    """
    template = models.ForeignKey(
        VitalSignTemplateNew,
        on_delete=models.CASCADE
    )
    
    parameter = models.ForeignKey(
        VitalSignParameter,
        on_delete=models.CASCADE
    )
    
    is_required_in_template = models.BooleanField(
        default=False,
        verbose_name='Obligatorio en esta plantilla'
    )
    
    order_in_template = models.IntegerField(
        default=0,
        verbose_name='Orden en plantilla'
    )
    
    class Meta:
        verbose_name = 'Parámetro en Plantilla'
        verbose_name_plural = 'Parámetros en Plantillas'
        ordering = ['order_in_template']
        unique_together = ['template', 'parameter']

