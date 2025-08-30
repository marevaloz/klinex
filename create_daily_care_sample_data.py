#!/usr/bin/env python
"""
Script para crear datos de prueba para el módulo de control diario de KlinexIA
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
from daily_care.models import TaskType, TaskTemplate, DailyTask
from daily_care.models_alerts import Alert, AlertPreference
from daily_care.models_reports import Report


def create_task_types():
    """Crear tipos de tareas"""
    task_types = [
        {
            'name': 'Medicación',
            'description': 'Administración de medicamentos',
            'color': '#e74c3c',
            'icon': 'bi-capsule',
            'order': 1
        },
        {
            'name': 'Alimentación',
            'description': 'Control de alimentación y dieta',
            'color': '#f39c12',
            'icon': 'bi-bowl',
            'order': 2
        },
        {
            'name': 'Ejercicio',
            'description': 'Actividad física y rehabilitación',
            'color': '#27ae60',
            'icon': 'bi-activity',
            'order': 3
        },
        {
            'name': 'Higiene',
            'description': 'Cuidados de higiene y aseo',
            'color': '#3498db',
            'icon': 'bi-droplet',
            'order': 4
        },
        {
            'name': 'Monitoreo',
            'description': 'Observación y control de signos vitales',
            'color': '#9b59b6',
            'icon': 'bi-heart-pulse',
            'order': 5
        },
        {
            'name': 'Terapia',
            'description': 'Sesiones de terapia y tratamiento',
            'color': '#1abc9c',
            'icon': 'bi-bandaid',
            'order': 6
        },
        {
            'name': 'Revisión',
            'description': 'Revisión médica general',
            'color': '#34495e',
            'icon': 'bi-search',
            'order': 7
        }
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


def create_task_templates(task_types):
    """Crear plantillas de tareas"""
    # Obtener un usuario administrador para crear las plantillas
    admin_user = User.objects.filter(role='admin').first()
    if not admin_user:
        print("⚠ No hay usuario administrador para crear plantillas")
        return []
    templates_data = [
        # Medicación
        {
            'task_type': 'Medicación',
            'name': 'Antibiótico oral',
            'description': 'Administración de antibiótico por vía oral',
            'instructions': '1. Verificar dosis según peso\n2. Administrar con alimento\n3. Registrar hora exacta',
            'estimated_duration': 10,
            'default_frequency': 'daily'
        },
        {
            'task_type': 'Medicación',
            'name': 'Analgésico inyectable',
            'description': 'Aplicación de analgésico por vía intramuscular',
            'instructions': '1. Preparar jeringa estéril\n2. Localizar sitio de inyección\n3. Aplicar técnica aséptica',
            'estimated_duration': 15,
            'default_frequency': 'twice_daily'
        },
        
        # Alimentación
        {
            'task_type': 'Alimentación',
            'name': 'Dieta especial post-cirugía',
            'description': 'Alimentación controlada para recuperación',
            'instructions': '1. Servir porción pequeña\n2. Observar tolerancia\n3. Registrar cantidad consumida',
            'estimated_duration': 20,
            'default_frequency': 'three_times_daily'
        },
        {
            'task_type': 'Alimentación',
            'name': 'Hidratación forzada',
            'description': 'Administración de líquidos por sonda',
            'instructions': '1. Verificar posición de sonda\n2. Administrar lentamente\n3. Controlar reflujo',
            'estimated_duration': 25,
            'default_frequency': 'four_times_daily'
        },
        
        # Ejercicio
        {
            'task_type': 'Ejercicio',
            'name': 'Fisioterapia básica',
            'description': 'Ejercicios de rehabilitación básica',
            'instructions': '1. Calentar articulaciones\n2. Movimientos pasivos\n3. Evaluar respuesta',
            'estimated_duration': 30,
            'default_frequency': 'twice_daily'
        },
        {
            'task_type': 'Ejercicio',
            'name': 'Caminata controlada',
            'description': 'Paseo corto para movilización',
            'instructions': '1. Usar correa corta\n2. Superficie plana\n3. Observar claudicación',
            'estimated_duration': 15,
            'default_frequency': 'daily'
        },
        
        # Higiene
        {
            'task_type': 'Higiene',
            'name': 'Limpieza de herida',
            'description': 'Curación y limpieza de herida quirúrgica',
            'instructions': '1. Lavar manos\n2. Usar solución salina\n3. Aplicar antiséptico\n4. Cubrir con gasa',
            'estimated_duration': 20,
            'default_frequency': 'twice_daily'
        },
        {
            'task_type': 'Higiene',
            'name': 'Baño medicinal',
            'description': 'Baño con champú medicinal',
            'instructions': '1. Agua tibia\n2. Champú específico\n3. Enjuagar completamente\n4. Secar bien',
            'estimated_duration': 45,
            'default_frequency': 'weekly'
        },
        
        # Monitoreo
        {
            'task_type': 'Monitoreo',
            'name': 'Control de signos vitales',
            'description': 'Medición de temperatura, pulso y respiración',
            'instructions': '1. Tomar temperatura rectal\n2. Contar pulso por 15 seg\n3. Observar respiración\n4. Registrar valores',
            'estimated_duration': 10,
            'default_frequency': 'four_times_daily'
        },
        {
            'task_type': 'Monitoreo',
            'name': 'Control de glucosa',
            'description': 'Medición de glucosa en sangre',
            'instructions': '1. Limpiar oreja\n2. Punción pequeña\n3. Aplicar gota en tira\n4. Leer resultado',
            'estimated_duration': 8,
            'default_frequency': 'twice_daily'
        },
        
        # Terapia
        {
            'task_type': 'Terapia',
            'name': 'Sesión de láser',
            'description': 'Terapia con láser de baja intensidad',
            'instructions': '1. Proteger ojos\n2. Aplicar en zona afectada\n3. Tiempo según protocolo\n4. Registrar respuesta',
            'estimated_duration': 20,
            'default_frequency': 'daily'
        },
        {
            'task_type': 'Terapia',
            'name': 'Nebulización',
            'description': 'Terapia respiratoria con nebulizador',
            'instructions': '1. Preparar medicamento\n2. Colocar mascarilla\n3. Nebulizar 10-15 min\n4. Limpiar secreciones',
            'estimated_duration': 25,
            'default_frequency': 'three_times_daily'
        },
        
        # Revisión
        {
            'task_type': 'Revisión',
            'name': 'Evaluación general',
            'description': 'Revisión del estado general del paciente',
            'instructions': '1. Observar comportamiento\n2. Palpar abdomen\n3. Revisar mucosas\n4. Evaluar hidratación',
            'estimated_duration': 15,
            'default_frequency': 'twice_daily'
        },
        {
            'task_type': 'Revisión',
            'name': 'Control post-anestésico',
            'description': 'Monitoreo después de anestesia',
            'instructions': '1. Verificar consciencia\n2. Control de temperatura\n3. Observar respiración\n4. Evaluar dolor',
            'estimated_duration': 20,
            'default_frequency': 'hourly'
        }
    ]
    
    created_templates = []
    for template_data in templates_data:
        task_type = next((tt for tt in task_types if tt.name == template_data['task_type']), None)
        if task_type:
            template_data['task_type'] = task_type
            template_data['created_by'] = admin_user  # Agregar created_by
            template, created = TaskTemplate.objects.get_or_create(
                name=template_data['name'],
                task_type=task_type,
                defaults=template_data
            )
            created_templates.append(template)
            if created:
                print(f"✓ Plantilla creada: {template.name}")
            else:
                print(f"- Plantilla ya existe: {template.name}")
    
    return created_templates


def create_daily_tasks(task_types, templates):
    """Crear tareas diarias de ejemplo"""
    # Obtener usuarios y mascotas
    veterinarians = User.objects.filter(role__in=['admin', 'veterinarian'])
    technicians = User.objects.filter(role='technician')
    pets = Pet.objects.filter(is_active=True)[:10]  # Primeras 10 mascotas
    
    if not veterinarians.exists() or not pets.exists():
        print("⚠ No hay veterinarios o mascotas disponibles para crear tareas")
        return []
    
    # Crear tareas para los próximos 7 días
    created_tasks = []
    today = timezone.now().date()
    
    for day_offset in range(-3, 8):  # 3 días atrás y 7 días adelante
        current_date = today + timedelta(days=day_offset)
        
        # Crear 5-15 tareas por día
        import random
        num_tasks = random.randint(5, 15)
        
        for i in range(num_tasks):
            # Seleccionar datos aleatorios
            pet = random.choice(pets)
            template = random.choice(templates)
            veterinarian = random.choice(veterinarians)
            assigned_to = random.choice(list(technicians) + list(veterinarians)) if technicians.exists() else veterinarian
            
            # Hora aleatoria entre 8:00 y 18:00
            hour = random.randint(8, 18)
            minute = random.choice([0, 15, 30, 45])
            scheduled_time = time(hour, minute)
            
            # Estado aleatorio (más completadas para días pasados)
            if day_offset < 0:  # Días pasados
                status = random.choices(
                    ['completed', 'completed', 'completed', 'cancelled'],
                    weights=[70, 20, 5, 5]
                )[0]
            elif day_offset == 0:  # Hoy
                status = random.choices(
                    ['completed', 'in_progress', 'planned'],
                    weights=[40, 30, 30]
                )[0]
            else:  # Días futuros
                status = 'planned'
            
            # Prioridad aleatoria
            priority = random.choices(
                ['low', 'normal', 'high', 'critical'],
                weights=[20, 50, 25, 5]
            )[0]
            
            # Crear tarea
            task_data = {
                'pet': pet,
                'task_type': template.task_type,
                'template': template,
                'title': f"{template.name} - {pet.name}",
                'description': template.description,
                'instructions': template.instructions,
                'scheduled_date': current_date,
                'scheduled_time': scheduled_time,
                'assigned_by': veterinarian,
                'assigned_to': assigned_to,
                'status': status,
                'priority': priority,
                'is_critical': priority == 'critical',
                'estimated_duration': template.estimated_duration,
            }
            
            # Si está completada, agregar datos de completación
            if status == 'completed':
                # Completada con un retraso aleatorio de -10 a +30 minutos
                delay_minutes = random.randint(-10, 30)
                scheduled_datetime = timezone.make_aware(
                    datetime.combine(current_date, scheduled_time)
                )
                completed_at = scheduled_datetime + timedelta(minutes=delay_minutes)
                
                task_data.update({
                    'completed_at': completed_at,
                    'completed_by': assigned_to,
                    'completion_notes': f"Tarea completada. Paciente respondió bien al tratamiento."
                })
            
            task = DailyTask.objects.create(**task_data)
            created_tasks.append(task)
    
    print(f"✓ {len(created_tasks)} tareas diarias creadas")
    return created_tasks


def create_alert_preferences():
    """Crear preferencias de alertas para usuarios"""
    users = User.objects.filter(is_active=True)
    
    for user in users:
        preferences, created = AlertPreference.objects.get_or_create(
            user=user,
            defaults={
                'task_due_enabled': True,
                'task_due_minutes': 30,
                'task_overdue_enabled': True,
                'workload_alerts_enabled': True,
                'workload_threshold': 10,
                'critical_task_alerts': True,
                'browser_notifications': True,
                'notification_start_time': time(8, 0),
                'notification_end_time': time(20, 0),
                'notification_days': '1,2,3,4,5,6,7',
            }
        )
        
        if created:
            print(f"✓ Preferencias de alertas creadas para: {user.get_full_name()}")


def create_sample_alerts(tasks):
    """Crear alertas de ejemplo"""
    # Crear algunas alertas para tareas vencidas
    overdue_tasks = [task for task in tasks if task.is_overdue and task.status != 'completed']
    
    for task in overdue_tasks[:5]:  # Solo las primeras 5
        alert = Alert.create_task_overdue_alert(task)
        print(f"✓ Alerta de tarea vencida creada: {alert.title}")
    
    # Crear alertas para tareas que vencen pronto
    today = timezone.now().date()
    upcoming_tasks = [
        task for task in tasks 
        if task.scheduled_date == today and task.status == 'planned'
    ]
    
    for task in upcoming_tasks[:3]:  # Solo las primeras 3
        alert = Alert.create_task_due_alert(task, minutes_before=30)
        print(f"✓ Alerta de tarea por vencer creada: {alert.title}")


def create_sample_reports():
    """Crear reportes de ejemplo"""
    admin_user = User.objects.filter(role='admin').first()
    if not admin_user:
        print("⚠ No hay usuario administrador para crear reportes")
        return
    
    today = timezone.now().date()
    
    # Reporte de resumen semanal
    report1 = Report.objects.create(
        title="Resumen Semanal - Semana Actual",
        report_type="weekly_summary",
        description="Resumen de actividades de la semana actual",
        date_from=today - timedelta(days=7),
        date_to=today,
        created_by=admin_user,
        format="html",
        include_charts=True,
        include_details=True
    )
    
    # Generar datos del reporte
    try:
        report1.generate_data()
        print(f"✓ Reporte creado y generado: {report1.title}")
    except Exception as e:
        print(f"⚠ Error al generar reporte: {e}")
    
    # Reporte de análisis de retrasos
    report2 = Report.objects.create(
        title="Análisis de Retrasos - Último Mes",
        report_type="delay_analysis",
        description="Análisis detallado de retrasos en tareas del último mes",
        date_from=today - timedelta(days=30),
        date_to=today,
        created_by=admin_user,
        format="html",
        include_charts=True,
        include_details=True
    )
    
    try:
        report2.generate_data()
        print(f"✓ Reporte creado y generado: {report2.title}")
    except Exception as e:
        print(f"⚠ Error al generar reporte: {e}")


def main():
    """Función principal"""
    print("🚀 Creando datos de prueba para el módulo de Control Diario...")
    print("=" * 60)
    
    # Crear tipos de tareas
    print("\n📋 Creando tipos de tareas...")
    task_types = create_task_types()
    
    # Crear plantillas
    print("\n📝 Creando plantillas de tareas...")
    templates = create_task_templates(task_types)
    
    # Crear tareas diarias
    print("\n📅 Creando tareas diarias...")
    tasks = create_daily_tasks(task_types, templates)
    
    # Crear preferencias de alertas
    print("\n🔔 Creando preferencias de alertas...")
    create_alert_preferences()
    
    # Crear alertas de ejemplo
    print("\n⚠️ Creando alertas de ejemplo...")
    create_sample_alerts(tasks)
    
    # Crear reportes de ejemplo
    print("\n📊 Creando reportes de ejemplo...")
    create_sample_reports()
    
    print("\n" + "=" * 60)
    print("✅ ¡Datos de prueba creados exitosamente!")
    print(f"   - {len(task_types)} tipos de tareas")
    print(f"   - {len(templates)} plantillas de tareas")
    print(f"   - {len(tasks)} tareas diarias")
    print("   - Preferencias de alertas para todos los usuarios")
    print("   - Alertas y reportes de ejemplo")
    print("\n🎯 El módulo de Control Diario está listo para usar!")


if __name__ == '__main__':
    main()

