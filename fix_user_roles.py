#!/usr/bin/env python
"""
Script para corregir roles de usuarios existentes
"""

import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'klinexia.settings')
django.setup()

from django.contrib.auth import get_user_model

def fix_user_roles():
    """Corregir roles de usuarios existentes"""
    print("🔧 Corrigiendo roles de usuarios...")
    
    User = get_user_model()
    
    # Corregir admin
    try:
        admin_user = User.objects.get(username='admin')
        admin_user.role = 'admin'
        admin_user.save()
        print("✅ Usuario 'admin' corregido - rol: admin")
    except User.DoesNotExist:
        print("❌ Usuario 'admin' no encontrado")
    
    # Corregir veterinarios
    vet_users = ['carlos.martinez', 'maria.lopez']
    for username in vet_users:
        try:
            user = User.objects.get(username=username)
            user.role = 'veterinarian'
            user.save()
            print(f"✅ Usuario '{username}' corregido - rol: veterinarian")
        except User.DoesNotExist:
            print(f"❌ Usuario '{username}' no encontrado")
    
    # Corregir técnicos
    tech_users = ['sofia.perez', 'juan.gonzalez']
    for username in tech_users:
        try:
            user = User.objects.get(username=username)
            user.role = 'technician'
            user.save()
            print(f"✅ Usuario '{username}' corregido - rol: technician")
        except User.DoesNotExist:
            print(f"❌ Usuario '{username}' no encontrado")
    
    print("\n" + "="*50)
    print("✅ ROLES DE USUARIOS CORREGIDOS")
    print("="*50)
    
    # Mostrar todos los usuarios y sus roles
    print("👥 USUARIOS ACTUALES:")
    for user in User.objects.all():
        print(f"- {user.username}: {user.get_role_display()} ({'Superusuario' if user.is_superuser else 'Usuario normal'})")
    
    print("\n🎯 CREDENCIALES DE ACCESO:")
    print("Usuario: admin")
    print("Contraseña: admin123")
    print("Rol: Administrador")

if __name__ == '__main__':
    try:
        fix_user_roles()
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

