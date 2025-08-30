#!/usr/bin/env python
"""
Script para resetear completamente la base de datos y crear un superusuario
Útil cuando hay problemas con datos duplicados o corruptos
"""

import os
import sys
import django
from django.core.management import execute_from_command_line

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

from django.contrib.auth import get_user_model

def reset_database():
    """Resetear completamente la base de datos"""
    print("🔄 Reseteando base de datos...")
    
    # Eliminar archivo de base de datos si existe
    db_file = 'db.sqlite3'
    if os.path.exists(db_file):
        os.remove(db_file)
        print(f"✅ Archivo {db_file} eliminado")
    
    # Ejecutar migraciones
    print("📊 Aplicando migraciones...")
    execute_from_command_line(['manage.py', 'migrate'])
    
    # Crear superusuario
    print("👤 Creando superusuario...")
    User = get_user_model()
    
    if not User.objects.filter(username='admin').exists():
        admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@klinexia.com',
            password='admin123',
            first_name='Administrador',
            last_name='Sistema'
        )
        # Asignar rol de admin explícitamente
        admin_user.role = 'admin'
        admin_user.save()
        print("✅ Superusuario 'admin' creado con rol de administrador")
    else:
        # Si ya existe, asegurar que tenga rol de admin
        admin_user = User.objects.get(username='admin')
        admin_user.role = 'admin'
        admin_user.save()
        print("ℹ️ Superusuario 'admin' actualizado con rol de administrador")
    
    print("\n" + "="*50)
    print("✅ BASE DE DATOS RESETEADA EXITOSAMENTE")
    print("="*50)
    print("🎯 CREDENCIALES DE ACCESO:")
    print("Usuario: admin")
    print("Contraseña: admin123")
    print("\n📝 SIGUIENTE PASO:")
    print("Ejecutar: python create_clean_test_data.py")

if __name__ == '__main__':
    try:
        reset_database()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

