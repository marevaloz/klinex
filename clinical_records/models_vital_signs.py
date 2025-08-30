from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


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
        'Attention',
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


class VitalSignTemplate(models.Model):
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
        verbose_name = 'Plantilla de Signos Vitales'
        verbose_name_plural = 'Plantillas de Signos Vitales'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_species_display()})"


class VitalSignTemplateParameter(models.Model):
    """
    Relación entre plantillas y parámetros con configuración específica
    """
    template = models.ForeignKey(
        VitalSignTemplate,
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

