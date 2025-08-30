#!/usr/bin/env python3
"""
Script para poblar la base de datos con datos de prueba
"""
import os
import sys
import django
from datetime import date, datetime, timedelta
from django.utils import timezone

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

from accounts.models import User
from clients_pets.models import Owner, Pet, PetOwnership, CustomFieldDefinition
from clinical_records.models import Attention, VitalSignTemplate, MedicalHistory
from products_services.models import (
    ProductCategory, ServiceCategory, Product, Service, Discount
)
from appointments.models import Appointment, AppointmentType, VeterinarianSchedule, Alert

def create_users():
    """Crear usuarios de prueba"""
    print("Creando usuarios...")
    
    # Veterinarios
    vet1 = User.objects.create_user(
        username='dr_martinez',
        email='martinez@klinexia.com',
        password='vet123',
        first_name='Carlos',
        last_name='Martínez',
        role='veterinarian',
        professional_license='VET-001',
        specialty='Medicina General'
    )
    
    vet2 = User.objects.create_user(
        username='dra_lopez',
        email='lopez@klinexia.com',
        password='vet123',
        first_name='María',
        last_name='López',
        role='veterinarian',
        professional_license='VET-002',
        specialty='Cirugía'
    )
    
    # Técnico
    tech1 = User.objects.create_user(
        username='tech_gonzalez',
        email='gonzalez@klinexia.com',
        password='tech123',
        first_name='Juan',
        last_name='González',
        role='technician'
    )
    
    # Recepcionista
    recep1 = User.objects.create_user(
        username='recep_silva',
        email='silva@klinexia.com',
        password='recep123',
        first_name='Ana',
        last_name='Silva',
        role='receptionist'
    )
    
    print(f"Usuarios creados: {User.objects.count()}")
    return vet1, vet2, tech1, recep1

def create_custom_fields():
    """Crear campos personalizados"""
    print("Creando campos personalizados...")
    
    # Campos para dueños
    CustomFieldDefinition.objects.create(
        name='Profesión',
        field_type='text',
        model_name='Owner',
        order=1
    )
    
    CustomFieldDefinition.objects.create(
        name='Preferencia de contacto',
        field_type='select',
        model_name='Owner',
        options=['Email', 'Teléfono', 'WhatsApp'],
        order=2
    )
    
    # Campos para mascotas
    CustomFieldDefinition.objects.create(
        name='Temperamento',
        field_type='select',
        model_name='Pet',
        options=['Tranquilo', 'Activo', 'Agresivo', 'Tímido'],
        order=1
    )
    
    CustomFieldDefinition.objects.create(
        name='Seguro veterinario',
        field_type='boolean',
        model_name='Pet',
        order=2
    )
    
    print(f"Campos personalizados creados: {CustomFieldDefinition.objects.count()}")

def create_owners_and_pets():
    """Crear dueños y mascotas"""
    print("Creando dueños y mascotas...")
    
    # Dueños
    owner1 = Owner.objects.create(
        rut_passport='12.345.678-9',
        first_name='Pedro',
        last_name='Ramírez',
        email='pedro.ramirez@email.com',
        commune='Las Condes',
        address='Av. Apoquindo 1234',
        phone_primary='+56912345678',
        custom_fields={'Profesión': 'Ingeniero', 'Preferencia de contacto': 'WhatsApp'}
    )
    
    owner2 = Owner.objects.create(
        rut_passport='98.765.432-1',
        first_name='Carmen',
        last_name='Torres',
        email='carmen.torres@email.com',
        commune='Providencia',
        address='Av. Providencia 567',
        phone_primary='+56987654321',
        custom_fields={'Profesión': 'Doctora', 'Preferencia de contacto': 'Email'}
    )
    
    # Mascotas
    pet1 = Pet.objects.create(
        name='Max',
        species='canine',
        breed='Golden Retriever',
        gender='male',
        date_of_birth=date(2020, 5, 15),
        color='Dorado',
        weight=25.5,
        chip_number='123456789012345',
        custom_fields={'Temperamento': 'Tranquilo', 'Seguro veterinario': True}
    )
    
    pet2 = Pet.objects.create(
        name='Luna',
        species='feline',
        breed='Persa',
        gender='female',
        approx_age_years=3,
        color='Blanco',
        weight=4.2,
        is_sterilized=True,
        custom_fields={'Temperamento': 'Tímido', 'Seguro veterinario': False}
    )
    
    # Relaciones dueño-mascota
    PetOwnership.objects.create(pet=pet1, owner=owner1, is_primary=True, relationship='Propietario')
    PetOwnership.objects.create(pet=pet2, owner=owner2, is_primary=True, relationship='Propietario')
    
    print(f"Dueños creados: {Owner.objects.count()}")
    print(f"Mascotas creadas: {Pet.objects.count()}")
    return owner1, owner2, pet1, pet2

def create_products_and_services():
    """Crear productos y servicios"""
    print("Creando productos y servicios...")
    
    # Categorías
    med_cat = ProductCategory.objects.create(name='Medicamentos', description='Medicamentos veterinarios')
    food_cat = ProductCategory.objects.create(name='Alimentos', description='Alimentos para mascotas')
    
    serv_cat = ServiceCategory.objects.create(name='Consultas', description='Servicios de consulta')
    
    # Productos
    Product.objects.create(
        name='Amoxicilina 500mg',
        category=med_cat,
        sku='MED-001',
        price=15000,
        cost=8000,
        stock=50,
        min_stock=10,
        unit='tablet',
        active_ingredient='Amoxicilina',
        concentration='500mg',
        laboratory='VetPharma',
        requires_prescription=True
    )
    
    Product.objects.create(
        name='Alimento Premium Adulto',
        category=food_cat,
        sku='FOOD-001',
        price=25000,
        cost=18000,
        stock=20,
        min_stock=5,
        unit='kg'
    )
    
    # Servicios
    Service.objects.create(
        name='Consulta General',
        category=serv_cat,
        price=30000,
        duration_minutes=30,
        requires_appointment=True,
        requires_veterinarian=True
    )
    
    Service.objects.create(
        name='Vacunación',
        category=serv_cat,
        price=20000,
        duration_minutes=15,
        requires_appointment=True,
        requires_veterinarian=True
    )
    
    print(f"Productos creados: {Product.objects.count()}")
    print(f"Servicios creados: {Service.objects.count()}")

def create_appointments_and_attentions(vet1, vet2, owner1, owner2, pet1, pet2):
    """Crear citas y atenciones"""
    print("Creando citas y atenciones...")
    
    # Tipos de cita
    AppointmentType.objects.create(
        name='Consulta General',
        description='Consulta médica general',
        default_duration=30,
        color='#007bff'
    )
    
    AppointmentType.objects.create(
        name='Vacunación',
        description='Aplicación de vacunas',
        default_duration=15,
        color='#28a745'
    )
    
    # Horarios de veterinarios
    for day in range(5):  # Lunes a viernes
        VeterinarianSchedule.objects.create(
            veterinarian=vet1,
            weekday=day,
            start_time='09:00',
            end_time='18:00'
        )
        
        VeterinarianSchedule.objects.create(
            veterinarian=vet2,
            weekday=day,
            start_time='10:00',
            end_time='19:00'
        )
    
    # Citas
    tomorrow = timezone.now() + timedelta(days=1)
    appointment1 = Appointment.objects.create(
        pet=pet1,
        owner=owner1,
        veterinarian=vet1,
        start_time=tomorrow.replace(hour=10, minute=0),
        duration_minutes=30,
        reason='Consulta de rutina',
        status='scheduled',
        created_by=vet1
    )
    
    # Atención completada
    yesterday = timezone.now() - timedelta(days=1)
    attention1 = Attention.objects.create(
        pet=pet2,
        attention_type='scheduled',
        veterinarian=vet2,
        date_time=yesterday,
        status='completed',
        reason='Vacunación anual',
        anamnesis='Mascota en buen estado general',
        physical_examination='Sin hallazgos patológicos',
        vital_signs={
            'temperature': 38.5,
            'heart_rate': 120,
            'respiratory_rate': 25
        },
        diagnosis='Mascota sana',
        treatment='Vacuna aplicada',
        total_cost=20000,
        is_paid=True
    )
    
    # Historial médico
    MedicalHistory.objects.create(
        pet=pet1,
        allergies='Ninguna conocida',
        vaccination_status={'rabia': '2024-01-15', 'multiple': '2024-01-15'},
        last_updated_by=vet1
    )
    
    # Alertas
    Alert.objects.create(
        pet=pet1,
        alert_type='vaccination',
        title='Recordatorio de vacunación',
        message='Es hora de la vacuna anual de Max',
        alert_time=timezone.now() + timedelta(days=30),
        frequency='yearly',
        created_by=vet1
    )
    
    print(f"Citas creadas: {Appointment.objects.count()}")
    print(f"Atenciones creadas: {Attention.objects.count()}")

def create_vital_sign_templates():
    """Crear plantillas de signos vitales"""
    print("Creando plantillas de signos vitales...")
    
    # Plantilla para caninos
    VitalSignTemplate.objects.create(
        name='Caninos - Estándar',
        description='Plantilla estándar para signos vitales de caninos',
        species='canine',
        is_default=True,
        fields_config={
            'temperature': {
                'label': 'Temperatura (°C)',
                'type': 'number',
                'unit': '°C',
                'normal_range': [37.5, 39.2],
                'required': True
            },
            'heart_rate': {
                'label': 'Frecuencia Cardíaca (BPM)',
                'type': 'number',
                'unit': 'BPM',
                'normal_range': [60, 140],
                'required': True
            },
            'respiratory_rate': {
                'label': 'Frecuencia Respiratoria (RPM)',
                'type': 'number',
                'unit': 'RPM',
                'normal_range': [10, 30],
                'required': True
            },
            'weight': {
                'label': 'Peso (kg)',
                'type': 'number',
                'unit': 'kg',
                'required': False
            }
        }
    )
    
    # Plantilla para felinos
    VitalSignTemplate.objects.create(
        name='Felinos - Estándar',
        description='Plantilla estándar para signos vitales de felinos',
        species='feline',
        is_default=True,
        fields_config={
            'temperature': {
                'label': 'Temperatura (°C)',
                'type': 'number',
                'unit': '°C',
                'normal_range': [38.0, 39.5],
                'required': True
            },
            'heart_rate': {
                'label': 'Frecuencia Cardíaca (BPM)',
                'type': 'number',
                'unit': 'BPM',
                'normal_range': [120, 220],
                'required': True
            },
            'respiratory_rate': {
                'label': 'Frecuencia Respiratoria (RPM)',
                'type': 'number',
                'unit': 'RPM',
                'normal_range': [20, 40],
                'required': True
            }
        }
    )
    
    print(f"Plantillas de signos vitales creadas: {VitalSignTemplate.objects.count()}")

def main():
    """Función principal"""
    print("Iniciando población de datos de prueba...")
    
    # Crear usuarios
    vet1, vet2, tech1, recep1 = create_users()
    
    # Crear campos personalizados
    create_custom_fields()
    
    # Crear dueños y mascotas
    owner1, owner2, pet1, pet2 = create_owners_and_pets()
    
    # Crear productos y servicios
    create_products_and_services()
    
    # Crear plantillas de signos vitales
    create_vital_sign_templates()
    
    # Crear citas y atenciones
    create_appointments_and_attentions(vet1, vet2, owner1, owner2, pet1, pet2)
    
    print("\n¡Datos de prueba creados exitosamente!")
    print("\nCredenciales de acceso:")
    print("- Admin: admin / admin123")
    print("- Veterinario: dr_martinez / vet123")
    print("- Veterinario: dra_lopez / vet123")
    print("- Técnico: tech_gonzalez / tech123")
    print("- Recepcionista: recep_silva / recep123")

if __name__ == '__main__':
    main()

