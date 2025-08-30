#!/usr/bin/env python3
"""
KlinexIA - Sistema de Gestión Veterinaria
Aplicación Flask para despliegue
"""

import os
import sys
import django
from django.core.wsgi import get_wsgi_application
from django.core.management import execute_from_command_line

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

# Obtener la aplicación WSGI de Django
application = get_wsgi_application()

if __name__ == '__main__':
    # Ejecutar migraciones si es necesario
    try:
        execute_from_command_line(['manage.py', 'migrate', '--noinput'])
        print("✅ Migraciones aplicadas correctamente")
    except Exception as e:
        print(f"⚠️ Error en migraciones: {e}")
    
    # Ejecutar servidor de desarrollo
    execute_from_command_line(['manage.py', 'runserver', '0.0.0.0:8000'])

