#!/usr/bin/env python
"""
Script para crear datos de prueba de signos vitales dinámicos
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

from clinical_records.models import (
    VitalSignParameter, VitalSignCategory, VitalSignParameterCategory,
    VitalSignTemplateNew, VitalSignTemplateParameter
)
from accounts.models import User

def create_vital_signs_categories():
    """Crear categorías de signos vitales"""
    categories_data = [
        {
            'name': 'Signos Vitales Básicos',
            'description': 'Parámetros fundamentales de monitoreo',
            'color': '#dc3545',
            'icon': 'bi-heart-pulse',
            'order': 1
        },
        {
            'name': 'Mediciones Físicas',
            'description': 'Peso, talla y medidas corporales',
            'color': '#28a745',
            'icon': 'bi-rulers',
            'order': 2
        },
        {
            'name': 'Evaluación Clínica',
            'description': 'Estados y condiciones observables',
            'color': '#007bff',
            'icon': 'bi-clipboard-check',
            'order': 3
        },
        {
            'name': 'Laboratorio',
            'description': 'Resultados de análisis de laboratorio',
            'color': '#6f42c1',
            'icon': 'bi-flask',
            'order': 4
        }
    ]
    
    created_categories = []
    for cat_data in categories_data:
        category, created = VitalSignCategory.objects.get_or_create(
            name=cat_data['name'],
            defaults=cat_data
        )
        created_categories.append(category)
        if created:
            print(f"✓ Categoría creada: {category.name}")
        else:
            print(f"- Categoría existente: {category.name}")
    
    return created_categories

def create_vital_signs_parameters():
    """Crear parámetros de signos vitales"""
    
    # Obtener categorías
    categories = {cat.name: cat for cat in VitalSignCategory.objects.all()}
    
    parameters_data = [
        # Signos Vitales Básicos
        {
            'name': 'Temperatura',
            'description': 'Temperatura corporal del animal',
            'parameter_type': 'numeric',
            'unit': 'celsius',
            'min_value': 35.0,
            'max_value': 42.0,
            'normal_min': 38.0,
            'normal_max': 39.5,
            'decimal_places': 1,
            'species': 'all',
            'is_required': True,
            'order': 1,
            'category': 'Signos Vitales Básicos'
        },
        {
            'name': 'Frecuencia Cardíaca',
            'description': 'Latidos por minuto',
            'parameter_type': 'numeric',
            'unit': 'bpm',
            'min_value': 40,
            'max_value': 200,
            'normal_min': 60,
            'normal_max': 120,
            'decimal_places': 0,
            'species': 'canine',
            'is_required': True,
            'order': 2,
            'category': 'Signos Vitales Básicos'
        },
        {
            'name': 'Frecuencia Cardíaca',
            'description': 'Latidos por minuto',
            'parameter_type': 'numeric',
            'unit': 'bpm',
            'min_value': 100,
            'max_value': 250,
            'normal_min': 140,
            'normal_max': 220,
            'decimal_places': 0,
            'species': 'feline',
            'is_required': True,
            'order': 2,
            'category': 'Signos Vitales Básicos'
        },
        {
            'name': 'Frecuencia Respiratoria',
            'description': 'Respiraciones por minuto',
            'parameter_type': 'numeric',
            'unit': 'rpm',
            'min_value': 10,
            'max_value': 60,
            'normal_min': 15,
            'normal_max': 30,
            'decimal_places': 0,
            'species': 'all',
            'is_required': True,
            'order': 3,
            'category': 'Signos Vitales Básicos'
        },
        
        # Mediciones Físicas
        {
            'name': 'Peso',
            'description': 'Peso corporal del animal',
            'parameter_type': 'numeric',
            'unit': 'kg',
            'min_value': 0.1,
            'max_value': 100.0,
            'decimal_places': 2,
            'species': 'all',
            'is_required': False,
            'order': 1,
            'category': 'Mediciones Físicas'
        },
        {
            'name': 'Condición Corporal',
            'description': 'Evaluación de la condición corporal (1-9)',
            'parameter_type': 'select',
            'options': ['1 - Muy delgado', '2 - Delgado', '3 - Ideal', '4 - Sobrepeso', '5 - Obeso'],
            'species': 'all',
            'is_required': False,
            'order': 2,
            'category': 'Mediciones Físicas'
        },
        
        # Evaluación Clínica
        {
            'name': 'Estado de Conciencia',
            'description': 'Nivel de alerta y respuesta del animal',
            'parameter_type': 'select',
            'options': ['Alerta', 'Letárgico', 'Deprimido', 'Estuporoso', 'Comatoso'],
            'species': 'all',
            'is_required': False,
            'order': 1,
            'category': 'Evaluación Clínica'
        },
        {
            'name': 'Hidratación',
            'description': 'Estado de hidratación del animal',
            'parameter_type': 'select',
            'options': ['Normal', 'Ligeramente deshidratado', 'Moderadamente deshidratado', 'Severamente deshidratado'],
            'species': 'all',
            'is_required': False,
            'order': 2,
            'category': 'Evaluación Clínica'
        },
        {
            'name': 'Dolor',
            'description': 'Evaluación del nivel de dolor (0-10)',
            'parameter_type': 'select',
            'options': ['0 - Sin dolor', '1-2 - Dolor leve', '3-4 - Dolor moderado', '5-6 - Dolor considerable', '7-8 - Dolor severo', '9-10 - Dolor extremo'],
            'species': 'all',
            'is_required': False,
            'order': 3,
            'category': 'Evaluación Clínica'
        },
        {
            'name': 'Mucosas',
            'description': 'Color y aspecto de las mucosas',
            'parameter_type': 'select',
            'options': ['Rosadas', 'Pálidas', 'Cianóticas', 'Ictéricas', 'Congestivas'],
            'species': 'all',
            'is_required': False,
            'order': 4,
            'category': 'Evaluación Clínica'
        },
        {
            'name': 'Tiempo de Llenado Capilar',
            'description': 'Tiempo de retorno del color en segundos',
            'parameter_type': 'numeric',
            'unit': 'none',
            'min_value': 0.5,
            'max_value': 5.0,
            'normal_min': 1.0,
            'normal_max': 2.0,
            'decimal_places': 1,
            'species': 'all',
            'is_required': False,
            'order': 5,
            'category': 'Evaluación Clínica'
        },
        
        # Laboratorio
        {
            'name': 'Glucemia',
            'description': 'Nivel de glucosa en sangre',
            'parameter_type': 'numeric',
            'unit': 'mg_dl',
            'min_value': 50,
            'max_value': 500,
            'normal_min': 80,
            'normal_max': 120,
            'decimal_places': 0,
            'species': 'all',
            'is_required': False,
            'order': 1,
            'category': 'Laboratorio'
        }
    ]
    
    # Obtener usuario admin para asignar como creador
    try:
        admin_user = User.objects.filter(role='admin').first()
    except:
        admin_user = None
    
    created_parameters = []
    for param_data in parameters_data:
        category_name = param_data.pop('category')
        category = categories.get(category_name)
        
        # Crear parámetro
        parameter, created = VitalSignParameter.objects.get_or_create(
            name=param_data['name'],
            species=param_data['species'],
            defaults={**param_data, 'created_by': admin_user}
        )
        
        created_parameters.append(parameter)
        
        if created:
            print(f"✓ Parámetro creado: {parameter.name} ({parameter.get_species_display()})")
            
            # Asociar con categoría
            if category:
                VitalSignParameterCategory.objects.get_or_create(
                    parameter=parameter,
                    category=category,
                    defaults={'order_in_category': param_data['order']}
                )
        else:
            print(f"- Parámetro existente: {parameter.name} ({parameter.get_species_display()})")
    
    return created_parameters

def create_vital_signs_templates():
    """Crear plantillas de signos vitales"""
    
    # Obtener usuario admin
    try:
        admin_user = User.objects.filter(role='admin').first()
    except:
        admin_user = None
    
    templates_data = [
        {
            'name': 'Consulta Básica Canina',
            'description': 'Parámetros estándar para consultas de rutina en perros',
            'species': 'canine',
            'is_default': True,
            'parameters': ['Temperatura', 'Frecuencia Cardíaca', 'Frecuencia Respiratoria', 'Peso', 'Estado de Conciencia']
        },
        {
            'name': 'Consulta Básica Felina',
            'description': 'Parámetros estándar para consultas de rutina en gatos',
            'species': 'feline',
            'is_default': True,
            'parameters': ['Temperatura', 'Frecuencia Cardíaca', 'Frecuencia Respiratoria', 'Peso', 'Estado de Conciencia']
        },
        {
            'name': 'Evaluación Completa',
            'description': 'Evaluación exhaustiva con todos los parámetros disponibles',
            'species': 'all',
            'is_default': False,
            'parameters': ['Temperatura', 'Frecuencia Respiratoria', 'Peso', 'Estado de Conciencia', 'Hidratación', 'Dolor', 'Mucosas', 'Tiempo de Llenado Capilar']
        }
    ]
    
    created_templates = []
    for template_data in templates_data:
        parameter_names = template_data.pop('parameters')
        
        template, created = VitalSignTemplateNew.objects.get_or_create(
            name=template_data['name'],
            defaults={**template_data, 'created_by': admin_user}
        )
        
        created_templates.append(template)
        
        if created:
            print(f"✓ Plantilla creada: {template.name}")
            
            # Asociar parámetros
            for i, param_name in enumerate(parameter_names):
                try:
                    parameter = VitalSignParameter.objects.filter(
                        name=param_name,
                        species__in=[template.species, 'all']
                    ).first()
                    
                    if parameter:
                        VitalSignTemplateParameter.objects.get_or_create(
                            template=template,
                            parameter=parameter,
                            defaults={'order_in_template': i}
                        )
                except Exception as e:
                    print(f"  ⚠ Error asociando parámetro {param_name}: {e}")
        else:
            print(f"- Plantilla existente: {template.name}")
    
    return created_templates

def main():
    print("🏥 Creando datos de prueba para signos vitales dinámicos...")
    print()
    
    print("📁 Creando categorías...")
    categories = create_vital_signs_categories()
    print()
    
    print("📊 Creando parámetros...")
    parameters = create_vital_signs_parameters()
    print()
    
    print("📋 Creando plantillas...")
    templates = create_vital_signs_templates()
    print()
    
    print("✅ Datos de prueba creados exitosamente!")
    print(f"   - {len(categories)} categorías")
    print(f"   - {len(parameters)} parámetros")
    print(f"   - {len(templates)} plantillas")
    print()
    print("🎯 El sistema de signos vitales dinámicos está listo para usar.")

if __name__ == '__main__':
    main()

