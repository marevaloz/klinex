#!/usr/bin/env python
"""
Script para crear datos de prueba completos para el módulo de Ficha de Evolución Intrahospitalaria
"""
import os
import sys
import django
from datetime import datetime, timedelta
from django.utils import timezone

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

from accounts.models import User, UserProfile
from clients_pets.models import Owner, Pet
from daily_care.models_evolution import Clinic, HospitalizationAttention, IntrahospitalEvolutionSheet, HourlyEvent

def create_test_data():
    print("🚀 Creando datos de prueba completos...")
    
    # 1. Crear usuarios de prueba
    print("👥 Creando usuarios...")
    
    # Admin
    admin_user, created = User.objects.get_or_create(
        username='admin',
        defaults={
            'email': 'admin@klinexia.com',
            'first_name': 'Administrador',
            'last_name': 'Sistema',
            'is_staff': True,
            'is_superuser': True,
            'role': 'admin'
        }
    )
    if created:
        admin_user.set_password('admin123')
        admin_user.save()
    
    # Veterinarios
    vet1, created = User.objects.get_or_create(
        username='dr_martinez',
        defaults={
            'email': 'carlos.martinez@klinexia.com',
            'first_name': 'Carlos',
            'last_name': 'Martínez',
            'role': 'veterinarian',
            'phone': '+57 300 123 4567'
        }
    )
    if created:
        vet1.set_password('vet123')
        vet1.save()
    
    vet2, created = User.objects.get_or_create(
        username='dra_lopez',
        defaults={
            'email': 'maria.lopez@klinexia.com',
            'first_name': 'María',
            'last_name': 'López',
            'role': 'veterinarian',
            'phone': '+57 300 234 5678'
        }
    )
    if created:
        vet2.set_password('vet123')
        vet2.save()
    
    # Técnicos
    tech1, created = User.objects.get_or_create(
        username='tech_gonzalez',
        defaults={
            'email': 'juan.gonzalez@klinexia.com',
            'first_name': 'Juan',
            'last_name': 'González',
            'role': 'technician',
            'phone': '+57 300 345 6789'
        }
    )
    if created:
        tech1.set_password('tech123')
        tech1.save()
    
    tech2, created = User.objects.get_or_create(
        username='tech_perez',
        defaults={
            'email': 'sofia.perez@klinexia.com',
            'first_name': 'Sofía',
            'last_name': 'Pérez',
            'role': 'technician',
            'phone': '+57 300 456 7890'
        }
    )
    if created:
        tech2.set_password('tech123')
        tech2.save()
    
    # 2. Crear clínicas
    print("🏥 Creando clínicas...")
    
    clinic1, created = Clinic.objects.get_or_create(
        name='Clínica Veterinaria Central',
        defaults={
            'address': 'Calle 123 #45-67, Bogotá',
            'phone': '+57 1 234 5678'
        }
    )
    
    clinic2, created = Clinic.objects.get_or_create(
        name='Hospital Animal Urbano',
        defaults={
            'address': 'Carrera 78 #90-12, Medellín',
            'phone': '+57 4 345 6789'
        }
    )
    
    clinic3, created = Clinic.objects.get_or_create(
        name='Centro Veterinario Norte',
        defaults={
            'address': 'Avenida 15 #23-45, Cali',
            'phone': '+57 2 456 7890'
        }
    )
    
    # 3. Crear dueños
    print("👨‍👩‍👧‍👦 Creando dueños...")
    
    owner1, created = Owner.objects.get_or_create(
        rut_passport='12345678-9',
        defaults={
            'first_name': 'Ana',
            'last_name': 'García',
            'email': 'ana.garcia@email.com',
            'phone_primary': '+57 300 111 2222',
            'address': 'Calle 50 #20-30, Bogotá'
        }
    )
    
    owner2, created = Owner.objects.get_or_create(
        rut_passport='98765432-1',
        defaults={
            'first_name': 'Pedro',
            'last_name': 'Rodríguez',
            'email': 'pedro.rodriguez@email.com',
            'phone_primary': '+57 300 333 4444',
            'address': 'Carrera 25 #40-50, Medellín'
        }
    )
    
    owner3, created = Owner.objects.get_or_create(
        rut_passport='11223344-5',
        defaults={
            'first_name': 'Laura',
            'last_name': 'Martínez',
            'email': 'laura.martinez@email.com',
            'phone_primary': '+57 300 555 6666',
            'address': 'Avenida 10 #15-25, Cali'
        }
    )
    
    # 4. Crear mascotas
    print("🐕🐱 Creando mascotas...")
    
    pet1, created = Pet.objects.get_or_create(
        name='Luna',
        defaults={
            'species': 'feline',
            'breed': 'Persa',
            'approx_age_years': 3,
            'weight': 4.5,
            'gender': 'female'
        }
    )
    if created:
        pet1.owners.add(owner1)
    
    pet2, created = Pet.objects.get_or_create(
        name='Max',
        defaults={
            'species': 'canine',
            'breed': 'Golden Retriever',
            'approx_age_years': 5,
            'weight': 28.0,
            'gender': 'male'
        }
    )
    if created:
        pet2.owners.add(owner2)
    
    pet3, created = Pet.objects.get_or_create(
        name='Moka',
        defaults={
            'species': 'canine',
            'breed': 'Poodle',
            'approx_age_years': 2,
            'weight': 8.5,
            'gender': 'female'
        }
    )
    if created:
        pet3.owners.add(owner3)
    
    pet4, created = Pet.objects.get_or_create(
        name='Simba',
        defaults={
            'species': 'feline',
            'breed': 'Maine Coon',
            'approx_age_years': 4,
            'weight': 6.2,
            'gender': 'male'
        }
    )
    if created:
        pet4.owners.add(owner1)
    
    pet5, created = Pet.objects.get_or_create(
        name='Bella',
        defaults={
            'species': 'canine',
            'breed': 'Labrador',
            'approx_age_years': 6,
            'weight': 25.3,
            'gender': 'female'
        }
    )
    if created:
        pet5.owners.add(owner2)
    
    # 5. Crear atenciones hospitalarias
    print("🏥 Creando atenciones hospitalarias...")
    
    # Atención 1 - Luna (activa)
    attention1, created = HospitalizationAttention.objects.get_or_create(
        patient=pet1,
        clinic=clinic1,
        veterinarian=vet1,
        technician=tech1,
        defaults={
            'start_date': timezone.now() - timedelta(days=2),
            'is_active': True
        }
    )
    
    # Atención 2 - Max (activa)
    attention2, created = HospitalizationAttention.objects.get_or_create(
        patient=pet2,
        clinic=clinic2,
        veterinarian=vet2,
        technician=tech2,
        defaults={
            'start_date': timezone.now() - timedelta(days=1),
            'is_active': True
        }
    )
    
    # Atención 3 - Moka (activa)
    attention3, created = HospitalizationAttention.objects.get_or_create(
        patient=pet3,
        clinic=clinic3,
        veterinarian=vet1,
        technician=tech1,
        defaults={
            'start_date': timezone.now(),
            'is_active': True
        }
    )
    
    # Atención 4 - Simba (histórica)
    attention4, created = HospitalizationAttention.objects.get_or_create(
        patient=pet4,
        clinic=clinic1,
        veterinarian=vet2,
        technician=tech2,
        defaults={
            'start_date': timezone.now() - timedelta(days=10),
            'end_date': timezone.now() - timedelta(days=5),
            'is_active': False
        }
    )
    
    # 6. Crear fichas de evolución
    print("📋 Creando fichas de evolución...")
    
    # Ficha para Luna
    sheet1, created = IntrahospitalEvolutionSheet.objects.get_or_create(
        attention=attention1,
        defaults={
            'date': (timezone.now() - timedelta(days=2)).date()
        }
    )
    
    # Ficha para Max
    sheet2, created = IntrahospitalEvolutionSheet.objects.get_or_create(
        attention=attention2,
        defaults={
            'date': (timezone.now() - timedelta(days=1)).date()
        }
    )
    
    # Ficha para Moka
    sheet3, created = IntrahospitalEvolutionSheet.objects.get_or_create(
        attention=attention3,
        defaults={
            'date': timezone.now().date()
        }
    )
    
    # 7. Crear eventos por hora de prueba
    print("⏰ Creando eventos por hora...")
    
    # Eventos para Luna (sheet1)
    events_luna = [
        # Fármacos/Procedimientos
        {
            'hour': 8,
            'event_type': 'F',
            'drug_procedure_name': 'Meloxicam',
            'dose': '0.2mg/kg',
            'ml': '0.5',
            'via': 'SC',
            'rhythm': 'SID',
            'days': '3',
            'notes': 'Antiinflamatorio post-quirúrgico',
            'technician_registered': tech1
        },
        {
            'hour': 12,
            'event_type': 'F',
            'drug_procedure_name': 'Amoxicilina',
            'dose': '20mg/kg',
            'ml': '1.0',
            'via': 'PO',
            'rhythm': 'BID',
            'days': '7',
            'notes': 'Antibiótico profiláctico',
            'technician_registered': tech1
        },
        # Parámetros
        {
            'hour': 9,
            'event_type': 'P',
            'parameter_name': 'FC',
            'value': '140 bpm',
            'notes': 'Frecuencia cardíaca normal',
            'technician_registered': tech1
        },
        {
            'hour': 9,
            'event_type': 'P',
            'parameter_name': 'FR',
            'value': '28 rpm',
            'notes': 'Respiración normal',
            'technician_registered': tech1
        },
        {
            'hour': 15,
            'event_type': 'P',
            'parameter_name': 'Temperatura',
            'value': '38.5°C',
            'notes': 'Temperatura ligeramente elevada',
            'technician_registered': tech2
        },
        # Notas importantes
        {
            'hour': 10,
            'event_type': 'N',
            'notes': 'Paciente alerta, herida quirúrgica limpia y seca. Apetito recuperándose.',
            'technician_registered': vet1
        }
    ]
    
    for event_data in events_luna:
        HourlyEvent.objects.get_or_create(
            evolution_sheet=sheet1,
            hour=event_data['hour'],
            event_type=event_data['event_type'],
            execution_date_time=timezone.now().replace(hour=event_data['hour'], minute=0, second=0, microsecond=0),
            defaults={
                'drug_procedure_name': event_data.get('drug_procedure_name', ''),
                'dose': event_data.get('dose', ''),
                'ml': event_data.get('ml', ''),
                'via': event_data.get('via', ''),
                'rhythm': event_data.get('rhythm', ''),
                'days': event_data.get('days', ''),
                'parameter_name': event_data.get('parameter_name', ''),
                'value': event_data.get('value', ''),
                'notes': event_data.get('notes', ''),
                'technician_registered': event_data['technician_registered'],
                'assigned_by': vet1
            }
        )
    
    # Eventos para Max (sheet2)
    events_max = [
        # Fármacos/Procedimientos
        {
            'hour': 6,
            'event_type': 'F',
            'drug_procedure_name': 'Suero Fisiológico',
            'dose': '60ml/kg/día',
            'ml': '1680',
            'via': 'IV',
            'rhythm': 'Continuo',
            'days': '2',
            'notes': 'Hidratación por gastroenteritis',
            'technician_registered': tech2
        },
        {
            'hour': 14,
            'event_type': 'F',
            'drug_procedure_name': 'Metoclopramida',
            'dose': '0.5mg/kg',
            'ml': '1.4',
            'via': 'SC',
            'rhythm': 'TID',
            'days': '3',
            'notes': 'Antiemético',
            'technician_registered': tech2
        },
        # Parámetros
        {
            'hour': 8,
            'event_type': 'P',
            'parameter_name': 'FC',
            'value': '110 bpm',
            'notes': 'Frecuencia cardíaca estable',
            'technician_registered': tech2
        },
        {
            'hour': 16,
            'event_type': 'P',
            'parameter_name': 'PC',
            'value': '27.8 kg',
            'notes': 'Peso ligeramente reducido',
            'technician_registered': tech1
        }
    ]
    
    for event_data in events_max:
        HourlyEvent.objects.get_or_create(
            evolution_sheet=sheet2,
            hour=event_data['hour'],
            event_type=event_data['event_type'],
            execution_date_time=timezone.now().replace(hour=event_data['hour'], minute=0, second=0, microsecond=0),
            defaults={
                'drug_procedure_name': event_data.get('drug_procedure_name', ''),
                'dose': event_data.get('dose', ''),
                'ml': event_data.get('ml', ''),
                'via': event_data.get('via', ''),
                'rhythm': event_data.get('rhythm', ''),
                'days': event_data.get('days', ''),
                'parameter_name': event_data.get('parameter_name', ''),
                'value': event_data.get('value', ''),
                'notes': event_data.get('notes', ''),
                'technician_registered': event_data['technician_registered'],
                'assigned_by': vet2
            }
        )
    
    print("✅ Datos de prueba creados exitosamente!")
    print(f"📊 Resumen:")
    print(f"   - Usuarios: {User.objects.count()}")
    print(f"   - Clínicas: {Clinic.objects.count()}")
    print(f"   - Dueños: {Owner.objects.count()}")
    print(f"   - Mascotas: {Pet.objects.count()}")
    print(f"   - Atenciones: {HospitalizationAttention.objects.count()}")
    print(f"   - Fichas de evolución: {IntrahospitalEvolutionSheet.objects.count()}")
    print(f"   - Eventos por hora: {HourlyEvent.objects.count()}")

if __name__ == '__main__':
    create_test_data()

