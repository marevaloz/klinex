from django.db import models
from django.conf import settings
from django.utils import timezone
from .models import Attention
from daily_care.models_evolution import HospitalizationAttention, HourlyEvent


class PatientDischarge(models.Model):
    """
    Modelo para el alta del paciente
    """
    DISCHARGE_TYPES = [
        ('NORMAL', 'Alta Normal'),
        ('WITHDRAWAL', 'Alta por Retiro del Paciente'),
        ('DEATH', 'Alta por Fallecimiento del Paciente'),
    ]
    
    ATTENTION_STATUS = [
        ('COMPLETED', 'Completada'),
    ]
    
    # Relación con la atención clínica
    attention = models.OneToOneField(
        Attention, 
        on_delete=models.CASCADE, 
        related_name='discharge'
    )
    
    # Relación opcional con atención hospitalaria
    hospitalization_attention = models.ForeignKey(
        HospitalizationAttention,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='discharges'
    )
    
    # Datos del alta
    discharge_type = models.CharField(
        max_length=20, 
        choices=DISCHARGE_TYPES,
        verbose_name="Tipo de Alta"
    )
    
    discharge_date = models.DateTimeField(
        default=timezone.now,
        verbose_name="Fecha y Hora de Alta"
    )
    
    discharged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='patient_discharges',
        verbose_name="Dado de alta por"
    )
    
    # Observaciones del alta
    discharge_observations = models.TextField(
        blank=True,
        null=True,
        verbose_name="Observaciones del Alta",
        help_text="Motivo del alta médica (opcional)"
    )
    
    # Resumen automático de tratamientos
    treatments_summary = models.TextField(
        blank=True,
        null=True,
        verbose_name="Resumen de Tratamientos"
    )
    
    # Resumen de valores y signos vitales
    vital_signs_summary = models.TextField(
        blank=True,
        null=True,
        verbose_name="Resumen de Signos Vitales"
    )
    
    # Resumen de productos y servicios
    products_services_summary = models.TextField(
        blank=True,
        null=True,
        verbose_name="Resumen de Productos y Servicios"
    )
    
    # Estado de la atención (siempre COMPLETED al dar de alta)
    attention_status = models.CharField(
        max_length=20,
        choices=ATTENTION_STATUS,
        default='COMPLETED',
        verbose_name="Estado de la Atención"
    )
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Alta del Paciente"
        verbose_name_plural = "Altas de Pacientes"
        ordering = ['-discharge_date']
    
    def __str__(self):
        return f"Alta {self.get_discharge_type_display()} - {self.attention.pet.name} ({self.discharge_date.strftime('%d/%m/%Y %H:%M')})"
    
    def save(self, *args, **kwargs):
        """
        Al guardar el alta, actualizar el estado de la atención a completed
        y generar resúmenes automáticos
        """
        # Actualizar estado de la atención
        self.attention.status = 'completed'
        self.attention.save()
        
        # Generar resúmenes automáticos
        self._generate_summaries()
        
        super().save(*args, **kwargs)
    
    def _generate_summaries(self):
        """
        Generar resúmenes automáticos de tratamientos, signos vitales y productos/servicios
        """
        # Resumen de tratamientos desde evolución hospitalaria
        if self.hospitalization_attention:
            treatments = HourlyEvent.objects.filter(
                evolution_sheet__attention=self.hospitalization_attention,
                event_type='F'  # Fármacos/Procedimientos
            ).values_list('drug_procedure_name', 'dose', 'via', 'notes')
            
            if treatments:
                treatment_list = []
                for treatment in treatments:
                    drug_name, dose, via, notes = treatment
                    treatment_str = f"• {drug_name}"
                    if dose:
                        treatment_str += f" - Dosis: {dose}"
                    if via:
                        treatment_str += f" - Vía: {via}"
                    if notes:
                        treatment_str += f" - Notas: {notes}"
                    treatment_list.append(treatment_str)
                
                self.treatments_summary = "\n".join(treatment_list)
            else:
                self.treatments_summary = "No se registraron tratamientos específicos."
        
        # Resumen de signos vitales
        from .models import VitalSignReading
        vital_signs = VitalSignReading.objects.filter(attention=self.attention)
        
        if vital_signs:
            vital_list = []
            for vital in vital_signs:
                vital_str = f"• {vital.parameter.name}: {vital.value}"
                if vital.parameter.unit:
                    vital_str += f" {vital.parameter.unit}"
                if vital.notes:
                    vital_str += f" - {vital.notes}"
                vital_list.append(vital_str)
            
            self.vital_signs_summary = "\n".join(vital_list)
        else:
            self.vital_signs_summary = "No se registraron signos vitales."
        
        # Resumen de productos y servicios (placeholder para futura implementación)
        self.products_services_summary = "Resumen de productos y servicios aplicados durante la atención."
    
    @property
    def duration_days(self):
        """
        Calcular duración de la atención en días
        """
        if self.attention.date_time:
            duration = self.discharge_date - self.attention.date_time
            return duration.days
        return 0
    
    @property
    def is_normal_discharge(self):
        """
        Verificar si es un alta normal
        """
        return self.discharge_type == 'NORMAL'
    
    @property
    def is_withdrawal_discharge(self):
        """
        Verificar si es alta por retiro
        """
        return self.discharge_type == 'WITHDRAWAL'
    
    @property
    def is_death_discharge(self):
        """
        Verificar si es alta por fallecimiento
        """
        return self.discharge_type == 'DEATH'


class DischargeDocument(models.Model):
    """
    Documentos asociados al alta del paciente
    """
    discharge = models.ForeignKey(
        PatientDischarge,
        on_delete=models.CASCADE,
        related_name='documents'
    )
    
    document_type = models.CharField(
        max_length=50,
        choices=[
            ('DISCHARGE_SUMMARY', 'Resumen de Alta'),
            ('PRESCRIPTION', 'Receta Médica'),
            ('INSTRUCTIONS', 'Instrucciones de Cuidado'),
            ('CERTIFICATE', 'Certificado Médico'),
        ],
        verbose_name="Tipo de Documento"
    )
    
    file_path = models.FileField(
        upload_to='discharge_documents/',
        verbose_name="Archivo"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    
    class Meta:
        verbose_name = "Documento de Alta"
        verbose_name_plural = "Documentos de Alta"
    
    def __str__(self):
        return f"{self.get_document_type_display()} - {self.discharge.attention.pet.name}"

