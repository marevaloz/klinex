#!/usr/bin/env python3
"""
WSGI config for KlinexIA project.
"""

import os
import sys
import django
from django.core.wsgi import get_wsgi_application

# Agregar el directorio del proyecto al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

# Obtener la aplicación WSGI
application = get_wsgi_application()

