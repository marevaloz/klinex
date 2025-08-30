#!/usr/bin/env python3
"""
KlinexIA - Sistema de Gestión Veterinaria
Aplicación Flask que envuelve Django
"""

import os
import sys
from flask import Flask, request, Response
import django
from django.core.wsgi import get_wsgi_application
from django.core.management import execute_from_command_line

# Agregar el directorio padre al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

# Crear aplicación Flask
app = Flask(__name__)

# Obtener la aplicación WSGI de Django
django_app = get_wsgi_application()

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def proxy_to_django(path):
    """Proxy todas las requests a Django"""
    def start_response(status, headers):
        pass
    
    # Preparar el entorno WSGI
    environ = {
        'REQUEST_METHOD': request.method,
        'SCRIPT_NAME': '',
        'PATH_INFO': '/' + path,
        'QUERY_STRING': request.query_string.decode('utf-8'),
        'CONTENT_TYPE': request.content_type or '',
        'CONTENT_LENGTH': str(len(request.get_data())),
        'SERVER_NAME': request.host.split(':')[0],
        'SERVER_PORT': request.host.split(':')[1] if ':' in request.host else '80',
        'wsgi.version': (1, 0),
        'wsgi.url_scheme': request.scheme,
        'wsgi.input': request.stream,
        'wsgi.errors': sys.stderr,
        'wsgi.multithread': True,
        'wsgi.multiprocess': False,
        'wsgi.run_once': False,
    }
    
    # Agregar headers HTTP
    for key, value in request.headers:
        key = 'HTTP_' + key.upper().replace('-', '_')
        environ[key] = value
    
    # Ejecutar Django
    response_data = []
    status_line = []
    headers_list = []
    
    def start_response(status, headers, exc_info=None):
        status_line.append(status)
        headers_list.extend(headers)
    
    app_iter = django_app(environ, start_response)
    response_data = b''.join(app_iter)
    
    # Crear respuesta Flask
    status_code = int(status_line[0].split()[0])
    response = Response(response_data, status=status_code)
    
    for header_name, header_value in headers_list:
        response.headers[header_name] = header_value
    
    return response

if __name__ == '__main__':
    # Ejecutar migraciones
    try:
        execute_from_command_line(['manage.py', 'migrate', '--noinput'])
        print("✅ Migraciones aplicadas correctamente")
    except Exception as e:
        print(f"⚠️ Error en migraciones: {e}")
    
    # Ejecutar Flask
    app.run(host='0.0.0.0', port=8000, debug=False)

