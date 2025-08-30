#!/usr/bin/env python
"""
Script para crear datos de prueba limpios para el módulo de Evolución Intrahospitalaria
Versión corregida que evita duplicados limpiando datos existentes primero
"""

import os
import sys
import django
from datetime import datetime, timedelta
from django.utils import timezone

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

from django.contrib.auth import get_user_model
from daily_care.models_evolution import (
    Clinic, HospitalizationAttention, IntrahospitalEvolutionSheet, HourlyEvent
)
from clients_pets.models import Owner, Pet
from accounts.models import User

def clean_existing_data():
    """Limpiar todos los datos de prueba existentes"""
    print("🧹 Limpiando datos existentes...")
    
    # Eliminar en orden inverso de dependencias
    HourlyEvent.objects.all().delete()
    IntrahospitalEvolutionSheet.objects.all().delete()
    HospitalizationAttention.objects.all().delete()
    Pet.objects.all().delete()
    Owner.objects.all().delete()
    Clinic.objects.all().delete()
    
    # Eliminar usuarios de prueba (excepto superusuarios)
    User.objects.filter(is_superuser=False).delete()
    
    print("✅ Datos existentes eliminados")

def create_test_data():
    """Crear datos de prueba completos y limpios"""
    print("🚀 Creando datos de prueba completos...")
    
    # Limpiar datos existentes primero
    clean_existing_data()
    
    # 1. Crear usuarios
    print("👥 Creando usuarios...")
    
    # Asegurar que el admin tenga rol correcto
    try:
        admin_user = User.objects.get(username='admin')
        admin_user.role = 'admin'
        admin_user.save()
        print("✅ Usuario admin actualizado con rol de administrador")
    except User.DoesNotExist:
        print("❌ Usuario admin no encontrado")
    
    # Veterinarios
    vet1, created = User.objects.get_or_create(
        username='carlos.martinez',
        defaults={
            'email': 'carlos.martinez@klinexia.com',
            'first_name': 'Carlos',
            'last_name': 'Martínez',
            'role': 'veterinarian'
        }
    )
    if created:
        vet1.set_password('vet123')
        vet1.save()
        print("✅ Veterinario Carlos Martínez creado")
    else:
        vet1.role = 'veterinarian'
        vet1.set_password('vet123')
        vet1.save()
        print("✅ Veterinario Carlos Martínez actualizado")
    
    vet2, created = User.objects.get_or_create(
        username='maria.lopez',
        defaults={
            'email': 'maria.lopez@klinexia.com',
            'first_name': 'María',
            'last_name': 'López',
            'role': 'veterinarian'
        }
    )
    if created:
        vet2.set_password('vet123')
        vet2.save()
        print("✅ Veterinaria María López creada")
    else:
        vet2.role = 'veterinarian'
        vet2.set_password('vet123')
        vet2.save()
        print("✅ Veterinaria María López actualizada")
    
    # Técnicos
    tech1, created = User.objects.get_or_create(
        username='sofia.perez',
        defaults={
            'email': 'sofia.perez@klinexia.com',
            'first_name': 'Sofía',
            'last_name': 'Pérez',
            'role': 'technician'
        }
    )
    if created:
        tech1.set_password('tech123')
        tech1.save()
        print("✅ Técnica Sofía Pérez creada")
    else:
        tech1.role = 'technician'
        tech1.set_password('tech123')
        tech1.save()
        print("✅ Técnica Sofía Pérez actualizada")
    
    tech2, created = User.objects.get_or_create(
        username='juan.gonzalez',
        defaults={
            'email': 'juan.gonzalez@klinexia.com',
            'first_name': 'Juan',
            'last_name': 'González',
            'role': 'technician'
        }
    )
    if created:
        tech2.set_password('tech123')
        tech2.save()
        print("✅ Técnico Juan González creado")
    else:
        tech2.role = 'technician'
        tech2.set_password('tech123')
        tech2.save()
        print("✅ Técnico Juan González actualizado")
    
    print(f"✅ Usuarios creados: {User.objects.count()} total")
    
    # 2. Crear clínicas
    print("🏥 Creando clínicas...")
    
    clinic1 = Clinic.objects.create(
        name='Hospital Animal Urbano',
        address='Av. Principal 123, Ciudad',
        phone='555-0001'
    )
    
    clinic2 = Clinic.objects.create(
        name='Clínica Veterinaria Central',
        address='Calle Central 456, Ciudad',
        phone='555-0002'
    )
    
    print(f"✅ Clínicas creadas: {Clinic.objects.count()}")
    
    # 3. Crear dueños
    print("👨‍👩‍👧‍👦 Creando dueños...")
    
    owner1 = Owner.objects.create(
        rut_passport='12.345.678-9',
        first_name='Ana',
        last_name='García',
        email='ana.garcia@email.com',
        phone_primary='555-1001',
        address='Calle Luna 789',
        commune='Santiago'
    )
    
    owner2 = Owner.objects.create(
        rut_passport='98.765.432-1',
        first_name='Pedro',
        last_name='Rodríguez',
        email='pedro.rodriguez@email.com',
        phone_primary='555-1002',
        address='Av. Sol 321',
        commune='Providencia'
    )
    
    owner3 = Owner.objects.create(
        rut_passport='11.222.333-4',
        first_name='Carmen',
        last_name='Fernández',
        email='carmen.fernandez@email.com',
        phone_primary='555-1003',
        address='Plaza Mayor 654',
        commune='Las Condes'
    )
    
    print(f"✅ Dueños creados: {Owner.objects.count()}")
    
    # 4. Crear mascotas
    print("🐕🐱 Creando mascotas...")
    
    pet1 = Pet.objects.create(
        name='Moka',
        species='canine',
        breed='Poodle',
        gender='female',
        date_of_birth=timezone.now().date() - timedelta(days=365*3),  # 3 años
        weight=12.5,
        color='Café claro'
    )
    
    pet2 = Pet.objects.create(
        name='Max',
        species='canine',
        breed='Golden Retriever',
        gender='male',
        date_of_birth=timezone.now().date() - timedelta(days=365*5),  # 5 años
        weight=28.0,
        color='Dorado'
    )
    
    pet3 = Pet.objects.create(
        name='Luna',
        species='feline',
        breed='Persa',
        gender='female',
        date_of_birth=timezone.now().date() - timedelta(days=365*2),  # 2 años
        weight=4.5,
        color='Blanco con gris'
    )
    
    # Crear relaciones de propiedad
    from clients_pets.models import PetOwnership
    
    PetOwnership.objects.create(pet=pet1, owner=owner1, is_primary=True)
    PetOwnership.objects.create(pet=pet2, owner=owner2, is_primary=True)
    PetOwnership.objects.create(pet=pet3, owner=owner3, is_primary=True)
    
    print(f"✅ Mascotas creadas: {Pet.objects.count()}")
    
    # 5. Crear atenciones hospitalarias
    print("🏥 Creando atenciones hospitalarias...")
    
    attention1 = HospitalizationAttention.objects.create(
        patient=pet1,
        clinic=clinic1,
        veterinarian=vet1,
        technician=tech1,
        start_date=timezone.now() - timedelta(days=1)
    )
    
    attention2 = HospitalizationAttention.objects.create(
        patient=pet2,
        clinic=clinic2,
        veterinarian=vet2,
        technician=tech2,
        start_date=timezone.now() - timedelta(hours=12)
    )
    
    attention3 = HospitalizationAttention.objects.create(
        patient=pet3,
        clinic=clinic2,
        veterinarian=vet2,
        technician=tech2,
        start_date=timezone.now() - timedelta(hours=6)
    )
    
    print(f"✅ Atenciones creadas: {HospitalizationAttention.objects.count()}")
    
    # 6. Crear fichas de evolución (una por atención)
    print("📋 Creando fichas de evolución...")
    
    sheet1 = IntrahospitalEvolutionSheet.objects.create(
        attention=attention1,
        date=timezone.now().date()
    )
    
    sheet2 = IntrahospitalEvolutionSheet.objects.create(
        attention=attention2,
        date=timezone.now().date()
    )
    
    sheet3 = IntrahospitalEvolutionSheet.objects.create(
        attention=attention3,
        date=timezone.now().date()
    )
    
    print(f"✅ Fichas de evolución creadas: {IntrahospitalEvolutionSheet.objects.count()}")
    
    # 7. Crear eventos por hora de ejemplo
    print("⏰ Creando eventos por hora...")
    
    # Eventos para Moka (sheet1)
    events_moka = [
        # Fármacos
        {
            'evolution_sheet': sheet1, 'hour': 8, 'event_type': 'F',
            'execution_date_time': timezone.now() - timedelta(hours=16),
            'drug_procedure_name': 'Meloxicam', 'dose': '0.2mg/kg', 'via': 'SC',
            'notes': 'Antiinflamatorio post-cirugía'
        },
        {
            'evolution_sheet': sheet1, 'hour': 14, 'event_type': 'F',
            'execution_date_time': timezone.now() - timedelta(hours=10),
            'drug_procedure_name': 'Amoxicilina', 'dose': '20mg/kg', 'via': 'IM',
            'notes': 'Antibiótico profiláctico'
        },
        # Parámetros
        {
            'evolution_sheet': sheet1, 'hour': 9, 'event_type': 'P',
            'execution_date_time': timezone.now() - timedelta(hours=15),
            'parameter_name': 'FC', 'value': '110 bpm',
            'notes': 'Frecuencia cardíaca normal'
        },
        {
            'evolution_sheet': sheet1, 'hour': 12, 'event_type': 'P',
            'execution_date_time': timezone.now() - timedelta(hours=12),
            'parameter_name': 'Temperatura', 'value': '38.5°C',
            'notes': 'Temperatura ligeramente elevada'
        },
        # Notas
        {
            'evolution_sheet': sheet1, 'hour': 10, 'event_type': 'N',
            'execution_date_time': timezone.now() - timedelta(hours=14),
            'notes': 'Paciente despierta, alerta. Herida quirúrgica limpia y seca.'
        }
    ]
    
    # Eventos para Max (sheet2)
    events_max = [
        # Fármacos
        {
            'evolution_sheet': sheet2, 'hour': 6, 'event_type': 'F',
            'execution_date_time': timezone.now() - timedelta(hours=6),
            'drug_procedure_name': 'Ondansetrón', 'dose': '0.5mg/kg', 'via': 'IV',
            'notes': 'Antiemético para control de vómitos'
        },
        {
            'evolution_sheet': sheet2, 'hour': 12, 'event_type': 'F',
            'execution_date_time': timezone.now(),
            'drug_procedure_name': 'Suero fisiológico', 'dose': '60ml/kg/día', 'via': 'IV',
            'notes': 'Fluidoterapia de mantenimiento'
        },
        # Parámetros
        {
            'evolution_sheet': sheet2, 'hour': 8, 'event_type': 'P',
            'execution_date_time': timezone.now() - timedelta(hours=4),
            'parameter_name': 'FC', 'value': '95 bpm',
            'notes': 'Frecuencia cardíaca estable'
        },
        {
            'evolution_sheet': sheet2, 'hour': 16, 'event_type': 'P',
            'execution_date_time': timezone.now() + timedelta(hours=4),
            'parameter_name': 'Hidratación', 'value': '7%',
            'notes': 'Mejora en estado de hidratación'
        },
        # Notas
        {
            'evolution_sheet': sheet2, 'hour': 14, 'event_type': 'N',
            'execution_date_time': timezone.now() + timedelta(hours=2),
            'notes': 'Sin vómitos en las últimas 4 horas. Acepta pequeñas cantidades de agua.'
        }
    ]
    
    # Eventos para Luna (sheet3)
    events_luna = [
        # Fármacos
        {
            'evolution_sheet': sheet3, 'hour': 7, 'event_type': 'F',
            'execution_date_time': timezone.now() - timedelta(hours=1),
            'drug_procedure_name': 'Buprenorfina', 'dose': '0.02mg/kg', 'via': 'IM',
            'notes': 'Analgésico para manejo del dolor'
        },
        {
            'evolution_sheet': sheet3, 'hour': 13, 'event_type': 'F',
            'execution_date_time': timezone.now() + timedelta(hours=5),
            'drug_procedure_name': 'Furosemida', 'dose': '2mg/kg', 'via': 'SC',
            'notes': 'Diurético para reducir edema'
        },
        # Parámetros
        {
            'evolution_sheet': sheet3, 'hour': 9, 'event_type': 'P',
            'execution_date_time': timezone.now() + timedelta(hours=1),
            'parameter_name': 'FC', 'value': '180 bpm',
            'notes': 'Taquicardia por estrés'
        },
        {
            'evolution_sheet': sheet3, 'hour': 15, 'event_type': 'P',
            'execution_date_time': timezone.now() + timedelta(hours=7),
            'parameter_name': 'Micción', 'value': 'Normal',
            'notes': 'Restablecimiento del flujo urinario'
        },
        # Notas
        {
            'evolution_sheet': sheet3, 'hour': 11, 'event_type': 'N',
            'execution_date_time': timezone.now() + timedelta(hours=3),
            'notes': 'Paciente más tranquila. Sonda urinaria funcionando correctamente.'
        }
    ]
    
    # Crear todos los eventos
    all_events = events_moka + events_max + events_luna
    
    for event_data in all_events:
        HourlyEvent.objects.create(**event_data)
    
    print(f"✅ Eventos creados: {HourlyEvent.objects.count()}")
    
    # Resumen final
    print("\n" + "="*50)
    print("✅ DATOS DE PRUEBA CREADOS EXITOSAMENTE")
    print("="*50)
    print(f"👥 Usuarios: {User.objects.count()}")
    print(f"🏥 Clínicas: {Clinic.objects.count()}")
    print(f"👨‍👩‍👧‍👦 Dueños: {Owner.objects.count()}")
    print(f"🐕🐱 Mascotas: {Pet.objects.count()}")
    print(f"🏥 Atenciones: {HospitalizationAttention.objects.count()}")
    print(f"📋 Fichas: {IntrahospitalEvolutionSheet.objects.count()}")
    print(f"⏰ Eventos: {HourlyEvent.objects.count()}")
    print("\n🎯 CREDENCIALES DE ACCESO:")
    print("Usuario: admin")
    print("Contraseña: admin123")
    print("\n🌐 URL: http://localhost:8000")
    print("📍 Ir a: Control Diario > Evolución Intrahospitalaria")

if __name__ == '__main__':
    try:
        create_test_data()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


    
    # Mostrar información de credenciales
    print("\n" + "🔐" + "="*48)
    print("🔐 CREDENCIALES DE ACCESO")
    print("🔐" + "="*48)
    print("👤 ADMINISTRADOR:")
    print("   Usuario: admin")
    print("   Contraseña: admin123")
    print("   Rol: Administrador")
    print()
    print("👨‍⚕️ VETERINARIOS:")
    print("   Usuario: carlos.martinez | Contraseña: vet123")
    print("   Usuario: maria.lopez     | Contraseña: vet123")
    print()
    print("🔧 TÉCNICOS:")
    print("   Usuario: sofia.perez     | Contraseña: tech123")
    print("   Usuario: juan.gonzalez   | Contraseña: tech123")
    print("🔐" + "="*48)

