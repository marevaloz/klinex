#!/usr/bin/env python
"""
Script para crear datos de prueba para el módulo de control diario - CORREGIDO
"""

import os
import sys
import django
from datetime import datetime, timedelta, time
from django.utils import timezone

# Configurar Django
sys.path.append('/home/ubuntu/klinexia')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

from accounts.models import User
from clients_pets.models import Pet
from daily_care.models import TaskType, DailyTask, TaskTemplate

def create_task_types():
    """Crear tipos de tareas"""
    task_types = [
        {
            'name': 'Medicamento',
            'description': 'Administración de medicamentos',
            'color': '#007bff',
            'icon': 'fas fa-pills',
            'order': 1,
            'is_active': True,
        },
        {
            'name': 'Alimentación',
            'description': 'Control de alimentación',
            'color': '#28a745',
            'icon': 'fas fa-utensils',
            'order': 2,
            'is_active': True,
        },
        {
            'name': 'Tratamiento',
            'description': 'Aplicación de tratamientos',
            'color': '#6f42c1',
            'icon': 'fas fa-syringe',
            'order': 3,
            'is_active': True,
        },
        {
            'name': 'Observación',
            'description': 'Observación del estado del paciente',
            'color': '#17a2b8',
            'icon': 'fas fa-eye',
            'order': 4,
            'is_active': True,
        },
    ]
    
    created_types = []
    for task_type_data in task_types:
        task_type, created = TaskType.objects.get_or_create(
            name=task_type_data['name'],
            defaults=task_type_data
        )
        created_types.append(task_type)
        if created:
            print(f"✓ Tipo de tarea creado: {task_type.name}")
        else:
            print(f"- Tipo de tarea ya existe: {task_type.name}")
    
    return created_types

def create_task_templates():
    """Crear plantillas de tareas"""
    # Obtener un usuario admin para asignar como creador
    admin_user = User.objects.filter(role='admin', is_active=True).first()
    if not admin_user:
        print("⚠️  No hay usuarios admin disponibles para crear plantillas")
        return []
    
    templates = [
        {
            'name': 'Antibiótico cada 8 horas',
            'description': 'Administración de antibiótico cada 8 horas',
            'task_type': TaskType.objects.get(name='Medicamento'),
            'instructions': 'Administrar antibiótico según prescripción médica',
            'default_frequency': 'daily',
            'estimated_duration': 15,
            'is_active': True,
            'created_by': admin_user,
        },
        {
            'name': 'Control de signos vitales',
            'description': 'Monitoreo de signos vitales cada 4 horas',
            'task_type': TaskType.objects.get(name='Observación'),
            'instructions': 'Verificar temperatura, pulso y respiración',
            'default_frequency': 'daily',
            'estimated_duration': 10,
            'is_active': True,
            'created_by': admin_user,
        },
    ]
    
    created_templates = []
    for template_data in templates:
        template, created = TaskTemplate.objects.get_or_create(
            name=template_data['name'],
            defaults=template_data
        )
        created_templates.append(template)
        if created:
            print(f"✓ Plantilla creada: {template.name}")
        else:
            print(f"- Plantilla ya existe: {template.name}")
    
    return created_templates

def create_daily_tasks():
    """Crear tareas diarias de ejemplo"""
    # Obtener datos necesarios
    pets = list(Pet.objects.filter(is_active=True)[:2])
    task_types = list(TaskType.objects.all())
    users = list(User.objects.filter(
        role__in=['veterinarian', 'technician', 'admin'],
        is_active=True
    ))
    
    if not pets or not task_types or not users:
        print("⚠️  No hay suficientes datos base para crear tareas")
        return []
    
    today = timezone.now().date()
    
    # Tareas para hoy
    today_tasks = [
        {
            'pet': pets[0],
            'task_type': TaskType.objects.get(name='Medicamento'),
            'scheduled_date': today,
            'scheduled_time': time(8, 0),
            'title': 'Antibiótico matutino',
            'description': 'Administrar Amoxicilina 250mg',
            'instructions': 'Dar con alimento para evitar molestias estomacales',
            'priority': 'high',
            'status': 'completed',
            'assigned_to': users[0],
            'assigned_by': users[0],
        },
        {
            'pet': pets[0],
            'task_type': TaskType.objects.get(name='Observación'),
            'scheduled_date': today,
            'scheduled_time': time(10, 0),
            'title': 'Control post-operatorio',
            'description': 'Verificar estado general después de cirugía',
            'instructions': 'Revisar herida, signos vitales y comportamiento',
            'priority': 'high',
            'status': 'planned',
            'assigned_to': users[0],
            'assigned_by': users[0],
        },
    ]
    
    created_tasks = []
    for task_data in today_tasks:
        task, created = DailyTask.objects.get_or_create(
            pet=task_data['pet'],
            scheduled_date=task_data['scheduled_date'],
            scheduled_time=task_data['scheduled_time'],
            title=task_data['title'],
            defaults=task_data
        )
        created_tasks.append(task)
        if created:
            print(f"✓ Tarea creada: {task.title} - {task.pet.name}")
        else:
            print(f"- Tarea ya existe: {task.title} - {task.pet.name}")
    
    return created_tasks

def main():
    """Función principal"""
    print("🚀 Creando datos de prueba para el módulo de control diario...")
    print()
    
    # Crear tipos de tareas
    print("📋 Creando tipos de tareas...")
    task_types = create_task_types()
    print(f"✅ {len(task_types)} tipos de tareas procesados")
    print()
    
    # Crear plantillas
    print("📝 Creando plantillas de tareas...")
    templates = create_task_templates()
    print(f"✅ {len(templates)} plantillas procesadas")
    print()
    
    # Crear tareas diarias
    print("📅 Creando tareas diarias de ejemplo...")
    tasks = create_daily_tasks()
    print(f"✅ {len(tasks)} tareas procesadas")
    print()
    
    print("🎉 ¡Datos de prueba creados exitosamente!")
    print()
    print("📊 Resumen:")
    print(f"   • Tipos de tareas: {TaskType.objects.count()}")
    print(f"   • Plantillas: {TaskTemplate.objects.count()}")
    print(f"   • Tareas diarias: {DailyTask.objects.count()}")
    print()
    print("🔗 Puedes acceder al módulo en: /daily-care/")

if __name__ == '__main__':
    main()

