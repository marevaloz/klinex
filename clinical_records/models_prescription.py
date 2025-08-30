from django.db import models
from django.conf import settings
from django.utils import timezone
from .models import Attention
import uuid
import hashlib
import json


class MedicalPrescription(models.Model):
    """
    Modelo para recetas médicas
    """
    STATUS_CHOICES = [
        ('ACTIVE', 'Activa'),
        ('DISPENSED', 'Dispensada'),
        ('EXPIRED', 'Vencida'),
        ('CANCELLED', 'Cancelada'),
    ]
    
    # Identificación única
    prescription_number = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Número de Receta"
    )
    
    # Relación con atención médica
    attention = models.ForeignKey(
        Attention,
        on_delete=models.CASCADE,
        related_name='prescriptions',
        verbose_name="Atención Médica"
    )
    
    # Información del prescriptor
    prescribed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='prescriptions_issued',
        verbose_name="Prescrito por"
    )
    
    # Fecha y hora de prescripción
    prescription_date = models.DateTimeField(
        default=timezone.now,
        verbose_name="Fecha de Prescripción"
    )
    
    # Validez de la receta (días)
    validity_days = models.IntegerField(
        default=30,
        verbose_name="Validez (días)"
    )
    
    # Estado de la receta
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE',
        verbose_name="Estado"
    )
    
    # Observaciones generales
    general_observations = models.TextField(
        blank=True,
        null=True,
        verbose_name="Observaciones Generales"
    )
    
    # Hash para validación QR
    validation_hash = models.CharField(
        max_length=64,
        unique=True,
        verbose_name="Hash de Validación"
    )
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Receta Médica"
        verbose_name_plural = "Recetas Médicas"
        ordering = ['-prescription_date']
    
    def __str__(self):
        return f"Receta {self.prescription_number} - {self.attention.pet.name}"
    
    def save(self, *args, **kwargs):
        # Generar número de receta si no existe
        if not self.prescription_number:
            self.prescription_number = self.generate_prescription_number()
        
        # Generar hash de validación
        if not self.validation_hash:
            self.validation_hash = self.generate_validation_hash()
        
        super().save(*args, **kwargs)
    
    def generate_prescription_number(self):
        """Generar número único de receta"""
        import datetime
        now = timezone.now()
        prefix = f"RX{now.year}{now.month:02d}"
        
        # Buscar el último número del mes
        last_prescription = MedicalPrescription.objects.filter(
            prescription_number__startswith=prefix
        ).order_by('-prescription_number').first()
        
        if last_prescription:
            last_number = int(last_prescription.prescription_number[-4:])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f"{prefix}{new_number:04d}"
    
    def generate_validation_hash(self):
        """Generar hash para validación QR"""
        data = {
            'prescription_number': self.prescription_number,
            'attention_id': self.attention.id,
            'pet_name': self.attention.pet.name,
            'owner_rut': self.attention.pet.get_primary_owner().rut if self.attention.pet.get_primary_owner() else '',
            'veterinarian': self.prescribed_by.get_full_name(),
            'clinic': getattr(self.attention, 'clinic', 'Clínica Veterinaria'),
            'date': self.prescription_date.isoformat(),
        }
        
        # Crear hash SHA-256
        data_string = json.dumps(data, sort_keys=True)
        return hashlib.sha256(data_string.encode()).hexdigest()
    
    def get_qr_data(self):
        """Obtener datos para código QR"""
        medications_text = ""
        for item in self.prescription_items.all():
            medications_text += f"• {item.medication_name} - {item.dosage} - {item.frequency} - {item.duration}\n"
        
        qr_data = {
            'prescription_number': self.prescription_number,
            'clinic': getattr(self.attention, 'clinic', 'Clínica Veterinaria'),
            'patient': self.attention.pet.name,
            'owner': self.attention.pet.get_primary_owner().get_full_name() if self.attention.pet.get_primary_owner() else '',
            'veterinarian': self.prescribed_by.get_full_name(),
            'date': self.prescription_date.strftime('%d/%m/%Y'),
            'time': self.prescription_date.strftime('%H:%M'),
            'attention_number': self.attention.id,
            'medications': medications_text.strip(),
            'hash': self.validation_hash
        }
        
        return json.dumps(qr_data, ensure_ascii=False)
    
    @property
    def is_expired(self):
        """Verificar si la receta está vencida"""
        expiry_date = self.prescription_date + timezone.timedelta(days=self.validity_days)
        return timezone.now() > expiry_date
    
    @property
    def expiry_date(self):
        """Fecha de vencimiento de la receta"""
        return self.prescription_date + timezone.timedelta(days=self.validity_days)


class PrescriptionItem(models.Model):
    """
    Modelo para items individuales de la receta
    """
    prescription = models.ForeignKey(
        MedicalPrescription,
        on_delete=models.CASCADE,
        related_name='prescription_items',
        verbose_name="Receta"
    )
    
    # Información del medicamento
    medication_name = models.CharField(
        max_length=200,
        verbose_name="Nombre del Medicamento"
    )
    
    # Concentración/Presentación
    concentration = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Concentración/Presentación"
    )
    
    # Dosis
    dosage = models.CharField(
        max_length=100,
        verbose_name="Dosis"
    )
    
    # Frecuencia
    frequency = models.CharField(
        max_length=100,
        verbose_name="Frecuencia"
    )
    
    # Duración del tratamiento
    duration = models.CharField(
        max_length=100,
        verbose_name="Duración"
    )
    
    # Cantidad a dispensar
    quantity = models.CharField(
        max_length=50,
        verbose_name="Cantidad"
    )
    
    # Vía de administración
    administration_route = models.CharField(
        max_length=50,
        verbose_name="Vía de Administración"
    )
    
    # Instrucciones especiales
    special_instructions = models.TextField(
        blank=True,
        null=True,
        verbose_name="Instrucciones Especiales"
    )
    
    # Orden en la receta
    order = models.PositiveIntegerField(
        default=1,
        verbose_name="Orden"
    )
    
    class Meta:
        verbose_name = "Item de Receta"
        verbose_name_plural = "Items de Receta"
        ordering = ['order']
    
    def __str__(self):
        return f"{self.medication_name} - {self.dosage}"


class PrescriptionValidation(models.Model):
    """
    Modelo para registro de validaciones de recetas
    """
    prescription = models.ForeignKey(
        MedicalPrescription,
        on_delete=models.CASCADE,
        related_name='validations',
        verbose_name="Receta"
    )
    
    # Información de la validación
    validated_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="Fecha de Validación"
    )
    
    # IP desde donde se validó
    ip_address = models.GenericIPAddressField(
        verbose_name="Dirección IP"
    )
    
    # User agent del navegador
    user_agent = models.TextField(
        blank=True,
        null=True,
        verbose_name="User Agent"
    )
    
    # Resultado de la validación
    is_valid = models.BooleanField(
        default=True,
        verbose_name="Es Válida"
    )
    
    # Observaciones de la validación
    validation_notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Notas de Validación"
    )
    
    class Meta:
        verbose_name = "Validación de Receta"
        verbose_name_plural = "Validaciones de Recetas"
        ordering = ['-validated_at']
    
    def __str__(self):
        return f"Validación {self.prescription.prescription_number} - {self.validated_at}"

