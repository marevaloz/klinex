
import os
import django
from datetime import datetime, timedelta
import random

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "klinexia.settings")
django.setup()

from daily_care.models_evolution import Clinic, HospitalizationAttention, HourlyEvent, IntrahospitalEvolutionSheet
from clients_pets.models import Pet, Owner
from accounts.models import User

def create_test_data():
    print("Creando datos de prueba...")

    # Limpiar datos existentes para evitar duplicados en cada ejecución
    HourlyEvent.objects.all().delete()
    HospitalizationAttention.objects.all().delete()
    Clinic.objects.all().delete()
    Pet.objects.all().delete()
    Owner.objects.all().delete()
    User.objects.filter(role__in=["veterinarian", "technician"]).delete()

    # 1. Crear Owners
    owner1, _ = Owner.objects.get_or_create(first_name="Ana", last_name="García", phone_primary="111-222-3333", email="ana.garcia@example.com", rut_passport="11.111.111-1")
    owner2, _ = Owner.objects.get_or_create(first_name="Luis", last_name="Martínez", phone_primary="444-555-6666", email="luis.martinez@example.com", rut_passport="22.222.222-2")
    owner3, _ = Owner.objects.get_or_create(first_name="María", last_name="Rodríguez", phone_primary="777-888-9999", email="maria.rodriguez@example.com", rut_passport="33.333.333-3")

    # 2. Crear Pets
    pet1, _ = Pet.objects.get_or_create(name="Luna", species="feline", breed="Persa", approx_age_years=3, weight=4.5)
    pet1.owners.add(owner1)
    pet2, _ = Pet.objects.get_or_create(name="Max", species="canine", breed="Golden Retriever", approx_age_years=5, weight=30.0)
    pet2.owners.add(owner2)
    pet3, _ = Pet.objects.get_or_create(name="Moka", species="canine", breed="Poodle", approx_age_years=2, weight=7.0)
    pet3.owners.add(owner3)
    pet4, _ = Pet.objects.get_or_create(name="Pinpon", species="canine", breed="Chihuahua", approx_age_years=1, weight=3.0)
    pet4.owners.add(owner1)

    # 3. Crear Veterinarians
    vet1, _ = User.objects.get_or_create(username="carlos.m", first_name="Carlos", last_name="Martínez", role="veterinarian", license_number="VET123", phone="987-654-3210", email="carlos.m@example.com")
    vet2, _ = User.objects.get_or_create(username="maria.l", first_name="María", last_name="López", role="veterinarian", license_number="VET456", phone="123-456-7890", email="maria.l@example.com")

    # 4. Crear Technicians
    tech1, _ = User.objects.get_or_create(username="juan.g", first_name="Juan", last_name="González", role="technician", phone="112-233-4455", email="juan.g@example.com")
    tech2, _ = User.objects.get_or_create(username="sofia.p", first_name="Sofía", last_name="Pérez", role="technician", phone="667-788-9900", email="sofia.p@example.com")

    # 5. Crear Clinics
    clinic1, _ = Clinic.objects.get_or_create(name="Clínica Veterinaria Central", address="Calle Falsa 123", phone="555-123-4567")
    clinic2, _ = Clinic.objects.get_or_create(name="Hospital Animal Urbano", address="Avenida Siempre Viva 742", phone="555-987-6543")

    # 6. Crear HospitalAttentions
    attention1 = HospitalizationAttention.objects.create(
        patient=pet1,
        clinic=clinic1,
        veterinarian=vet1,
        technician=tech1,
        start_date=datetime.now() - timedelta(days=2)
    )
    attention2 = HospitalizationAttention.objects.create(
        patient=pet2,
        clinic=clinic1,
        veterinarian=vet2,
        technician=tech1,
        start_date=datetime.now() - timedelta(days=1)
    )
    attention3 = HospitalizationAttention.objects.create(
        patient=pet3,
        clinic=clinic2,
        veterinarian=vet1,
        technician=tech2,
        start_date=datetime.now()
    )

    # 7. Crear HourlyEvents para attention1 (Luna)
    # Crear una IntrahospitalEvolutionSheet para attention1
    evolution_sheet1 = IntrahospitalEvolutionSheet.objects.create(
        attention=attention1,
        date=attention1.start_date.date()
    )

    # Eventos de Fármacos/Procedimientos
    HourlyEvent.objects.create(
        evolution_sheet=evolution_sheet1,
        event_type='F',
        hour=0,
        drug_procedure_name="Tramadol",
        dose="2mg/kg",
        ml="0.5",
        via="IV",
        rhythm="Cada 8h",
        days=3,
        notes="Administrado para control del dolor",
        technician_registered=tech1,
        execution_date_time=attention1.start_date.replace(hour=0, minute=0, second=0, microsecond=0)
    )
    HourlyEvent.objects.create(
        evolution_sheet=evolution_sheet1,
        event_type='F',
        hour=8,
        drug_procedure_name="Amoxicilina",
        dose="10mg/kg",
        ml="1.0",
        via="Oral",
        rhythm="Cada 12h",
        days=7,
        notes="Antibiótico para infección respiratoria",
        technician_registered=tech1,
        execution_date_time=attention1.start_date.replace(hour=8, minute=0, second=0, microsecond=0)
    )

    # Eventos de Parámetros
    HourlyEvent.objects.create(
        evolution_sheet=evolution_sheet1,
        event_type='P',
        hour=1,
        parameter_name="FC",
        value="120 bpm",
        notes="Frecuencia cardíaca dentro de rangos normales",
        technician_registered=tech1,
        execution_date_time=attention1.start_date.replace(hour=1, minute=0, second=0, microsecond=0)
    )
    HourlyEvent.objects.create(
        evolution_sheet=evolution_sheet1,
        event_type='P',
        hour=9,
        parameter_name="Temp",
        value="38.5 C",
        notes="Temperatura corporal estable",
        technician_registered=tech1,
        execution_date_time=attention1.start_date.replace(hour=9, minute=0, second=0, microsecond=0)
    )

    # Eventos de Notas Importantes
    HourlyEvent.objects.create(
        evolution_sheet=evolution_sheet1,
        event_type='N',
        hour=12,
        notes="Paciente alerta y reactivo. Ha comido bien.",
        technician_registered=tech1,
        execution_date_time=attention1.start_date.replace(hour=12, minute=0, second=0, microsecond=0)
    )


    print("Datos de prueba creados exitosamente.")

if __name__ == "__main__":
    create_test_data()




