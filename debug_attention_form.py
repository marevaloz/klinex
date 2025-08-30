#!/usr/bin/env python
"""
Script de debug para probar el formulario de atención
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

from clinical_records.forms import AttentionForm
from clinical_records.models import Attention
from clients_pets.models import Pet
from accounts.models import User
from django.utils import timezone

def test_attention_form():
    print("=== TESTING ATTENTION FORM ===")
    
    # Obtener datos de prueba
    try:
        pet = Pet.objects.first()
        print(f"Mascota de prueba: {pet.name} (ID: {pet.id})")
    except:
        print("ERROR: No hay mascotas en la base de datos")
        return
    
    try:
        user = User.objects.filter(role='veterinarian').first()
        if not user:
            user = User.objects.filter(role='admin').first()
        print(f"Usuario de prueba: {user.username} (Rol: {user.role})")
    except:
        print("ERROR: No hay usuarios en la base de datos")
        return
    
    # Datos de prueba para el formulario
    form_data = {
        'pet': pet.id,
        'attention_type': 'walk_in',
        'date_time': timezone.now().replace(second=0, microsecond=0),
        'status': 'pending',
        'veterinarian': user.id if user else '',
        'reason': 'Consulta de prueba desde script de debug',
        'anamnesis': 'Historia clínica de prueba',
        'physical_exam': 'Examen físico de prueba',
        'diagnosis': 'Diagnóstico de prueba',
        'treatment': 'Tratamiento de prueba'
    }
    
    print(f"Datos del formulario: {form_data}")
    
    # Crear y validar formulario
    form = AttentionForm(data=form_data)
    
    print(f"¿Formulario válido? {form.is_valid()}")
    
    if form.is_valid():
        print("=== FORMULARIO VÁLIDO ===")
        print(f"Datos limpios: {form.cleaned_data}")
        
        try:
            # Intentar guardar
            attention = form.save()
            print(f"=== ATENCIÓN GUARDADA EXITOSAMENTE ===")
            print(f"ID: {attention.id}")
            print(f"Mascota: {attention.pet.name}")
            print(f"Tipo: {attention.attention_type}")
            print(f"Fecha: {attention.date_time}")
            print(f"Motivo: {attention.reason}")
            
            # Verificar en base de datos
            total_attentions = Attention.objects.count()
            print(f"Total de atenciones en BD: {total_attentions}")
            
        except Exception as e:
            print(f"=== ERROR AL GUARDAR ===")
            print(f"Error: {str(e)}")
            print(f"Tipo: {type(e)}")
            import traceback
            traceback.print_exc()
    else:
        print("=== FORMULARIO INVÁLIDO ===")
        print(f"Errores: {form.errors}")
        print(f"Errores no de campo: {form.non_field_errors()}")
        
        for field, errors in form.errors.items():
            print(f"Campo '{field}': {errors}")

if __name__ == "__main__":
    test_attention_form()

