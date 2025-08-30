
from django.db import models
from django.conf import settings
from clients_pets.models import Pet
from accounts.models import User

class Clinic(models.Model):
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=255, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)

    def __str__(self):
        return self.name

class HospitalizationAttention(models.Model):
    patient = models.ForeignKey(Pet, on_delete=models.CASCADE, related_name='hospitalization_attentions')
    clinic = models.ForeignKey(Clinic, on_delete=models.CASCADE)
    veterinarian = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': 'veterinarian'}, related_name='assigned_veterinarian_attentions')
    technician = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': 'technician'}, related_name='assigned_technician_attentions')
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Atención {self.id} - {self.patient.name}"

class IntrahospitalEvolutionSheet(models.Model):
    attention = models.ForeignKey(HospitalizationAttention, on_delete=models.CASCADE, related_name='evolution_sheets')
    date = models.DateField()

    class Meta:
        unique_together = ('attention', 'date')
        ordering = ['date']

    def __str__(self):
        return f"Ficha de Evolución para {self.attention.patient.name} - {self.date}"

class HourlyEvent(models.Model):
    EVENT_TYPES = [
        ('F', 'Fármaco/Procedimiento'),
        ('P', 'Parámetro'),
        ('N', 'Nota Importante'),
    ]

    evolution_sheet = models.ForeignKey(IntrahospitalEvolutionSheet, on_delete=models.CASCADE, related_name='hourly_events')
    hour = models.IntegerField(choices=[(i, f'{i:02d}:00') for i in range(24)])
    event_type = models.CharField(max_length=1, choices=EVENT_TYPES)
    technician_registered = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, limit_choices_to={'role': 'technician'}, related_name='registered_events')
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_events')
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='received_events')
    execution_date_time = models.DateTimeField()
    notes = models.TextField(blank=True, null=True)
    # Campos específicos para Fármacos/Procedimientos
    drug_procedure_name = models.CharField(max_length=255, blank=True, null=True)
    dose = models.CharField(max_length=50, blank=True, null=True)
    ml = models.CharField(max_length=50, blank=True, null=True)
    via = models.CharField(max_length=50, blank=True, null=True)
    rhythm = models.CharField(max_length=50, blank=True, null=True)
    days = models.CharField(max_length=50, blank=True, null=True)
    # Campos específicos para Parámetros
    parameter_name = models.CharField(max_length=100, blank=True, null=True)
    value = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        unique_together = ('evolution_sheet', 'hour', 'event_type', 'execution_date_time')
        ordering = ['hour', 'execution_date_time']

    def __str__(self):
        return f"Evento en {self.evolution_sheet.date} a las {self.hour}:00 - {self.get_event_type_display()}"



