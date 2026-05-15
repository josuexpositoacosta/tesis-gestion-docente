#!/usr/bin/env python
"""
Script para crear usuarios de prueba con diferentes roles.
Ejecutar: python create_test_users.py
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
sys.path.insert(0, '/mnt/datos/mi carpeta de tesis/Tesis Mejorada')
django.setup()

from django.contrib.auth.models import User
from apps.users.models import Profile
from apps.areas.models import Area

def create_test_users():
    print("=" * 70)
    print("CREANDO USUARIOS DE PRUEBA PARA EL SISTEMA")
    print("=" * 70)
    
    # ========================================================================
    # 1. SUPERUSUARIO (acceso completo al sistema y Django admin)
    # ========================================================================
    print("\n1. Creando SUPERUSUARIO...")
    if User.objects.filter(username='admin').exists():
        print("   ⚠️  El usuario 'admin' ya existe. Eliminando...")
        User.objects.filter(username='admin').delete()
    
    admin = User.objects.create_superuser(
        username='admin',
        email='admin@universidad.cu',
        password='admin',
        first_name='Super',
        last_name='Administrador'
    )
    # Los superusuarios no necesitan perfil, pero lo creamos para consistencia
    Profile.objects.get_or_create(
        user=admin,
        defaults={'rol': 'SUPERUSUARIO'}
    )
    print("   ✅ Usuario: admin | Contraseña: admin | Rol: SUPERUSUARIO")
    print("      Permisos: Acceso total (Django admin + todas las vistas)")
    
    # ========================================================================
    # 2. JEFE DE RECURSOS HUMANOS (acceso completo excepto Django admin)
    # ========================================================================
    print("\n2. Creando JEFE DE RECURSOS HUMANOS...")
    if User.objects.filter(username='rrhh').exists():
        print("   ⚠️  El usuario 'rrhh' ya existe. Eliminando...")
        User.objects.filter(username='rrhh').delete()
    
    rrhh = User.objects.create_user(
        username='rrhh',
        email='rrhh@universidad.cu',
        password='rrhh',
        first_name='Pedro',
        last_name='Jiménez Castro'
    )
    rrhh.is_staff = False  # No puede acceder a Django admin
    rrhh.save()
    
    Profile.objects.get_or_create(
        user=rrhh,
        defaults={'rol': 'JEFE_RRHH'}
    )
    print("   ✅ Usuario: rrhh | Contraseña: rrhh | Rol: JEFE_RRHH")
    print("      Permisos: Gestión completa de empleados, áreas, presupuestos")
    print("      Restricciones: NO puede gestionar usuarios ni acceder a Django admin")
    
    # ========================================================================
    # 3. JEFES DE ÁREA (acceso filtrado solo a sus áreas asignadas)
    # ========================================================================
    print("\n3. Creando JEFES DE ÁREA...")
    
    # Obtener áreas existentes
    areas = Area.objects.all()
    if areas.count() < 2:
        print("   ⚠️  No hay suficientes áreas en el sistema.")
        print("   💡 Ejecuta primero: python populate_data.py")
        return
    
    # 3.1 Jefe de Área 1 - Matemática y Física
    print("\n   3.1. Creando Jefe de Área 1...")
    if User.objects.filter(username='area1').exists():
        print("        ⚠️  El usuario 'area1' ya existe. Eliminando...")
        User.objects.filter(username='area1').delete()
    
    jefe_area1 = User.objects.create_user(
        username='area1',
        email='jefe.matematica@universidad.cu',
        password='area1',
        first_name='María',
        last_name='Rodríguez Pérez'
    )
    jefe_area1.is_staff = False
    jefe_area1.save()
    
    profile1, _ = Profile.objects.get_or_create(
        user=jefe_area1,
        defaults={'rol': 'JEFE_AREA'}
    )
    
    # Asignar áreas de Matemática y Física
    areas_asignadas1 = areas.filter(nombre_area__icontains='Matemática') | areas.filter(nombre_area__icontains='Física')
    if areas_asignadas1.exists():
        profile1.areas_asignadas.set(areas_asignadas1)
        areas_nombres1 = ", ".join([a.nombre_area for a in areas_asignadas1])
        print(f"   ✅ Usuario: area1 | Contraseña: area1 | Rol: JEFE_AREA")
        print(f"      Áreas asignadas: {areas_nombres1}")
        print(f"      Permisos: Solo ve empleados, sobrecargas y sobresfuerzos de sus áreas")
        print(f"      Restricciones: NO puede crear/editar/eliminar áreas ni gestionar usuarios")
    else:
        print("   ⚠️  No se encontraron áreas de Matemática o Física")
    
    # 3.2 Jefe de Área 2 - Computación y Idiomas
    print("\n   3.2. Creando Jefe de Área 2...")
    if User.objects.filter(username='area2').exists():
        print("        ⚠️  El usuario 'area2' ya existe. Eliminando...")
        User.objects.filter(username='area2').delete()
    
    jefe_area2 = User.objects.create_user(
        username='area2',
        email='jefe.computacion@universidad.cu',
        password='area2',
        first_name='Carlos',
        last_name='López Martínez'
    )
    jefe_area2.is_staff = False
    jefe_area2.save()
    
    profile2, _ = Profile.objects.get_or_create(
        user=jefe_area2,
        defaults={'rol': 'JEFE_AREA'}
    )
    
    # Asignar áreas de Computación e Idiomas
    areas_asignadas2 = areas.filter(nombre_area__icontains='Computación') | areas.filter(nombre_area__icontains='Idiomas')
    if areas_asignadas2.exists():
        profile2.areas_asignadas.set(areas_asignadas2)
        areas_nombres2 = ", ".join([a.nombre_area for a in areas_asignadas2])
        print(f"   ✅ Usuario: area2 | Contraseña: area2 | Rol: JEFE_AREA")
        print(f"      Áreas asignadas: {areas_nombres2}")
        print(f"      Permisos: Solo ve empleados, sobrecargas y sobresfuerzos de sus áreas")
        print(f"      Restricciones: NO puede crear/editar/eliminar áreas ni gestionar usuarios")
    else:
        print("   ⚠️  No se encontraron áreas de Computación o Idiomas")
    
    # ========================================================================
    # RESUMEN FINAL
    # ========================================================================
    print("\n" + "=" * 70)
    print("✅ USUARIOS DE PRUEBA CREADOS EXITOSAMENTE")
    print("=" * 70)
    print("\n📋 RESUMEN DE CREDENCIALES:\n")
    print("┌─────────────────────────────────────────────────────────────────┐")
    print("│ 1. SUPERUSUARIO                                                 │")
    print("│    Usuario: admin         Contraseña: admin                     │")
    print("│    Acceso: Total (Django admin + todas las vistas)             │")
    print("├─────────────────────────────────────────────────────────────────┤")
    print("│ 2. JEFE DE RECURSOS HUMANOS                                     │")
    print("│    Usuario: rrhh          Contraseña: rrhh                      │")
    print("│    Acceso: Gestión completa (excepto usuarios y admin)         │")
    print("├─────────────────────────────────────────────────────────────────┤")
    print("│ 3. JEFE DE ÁREA 1 (Matemática y Física)                        │")
    print("│    Usuario: area1         Contraseña: area1                     │")
    print("│    Acceso: Solo sus áreas asignadas (lectura en áreas)         │")
    print("├─────────────────────────────────────────────────────────────────┤")
    print("│ 4. JEFE DE ÁREA 2 (Computación e Idiomas)                      │")
    print("│    Usuario: area2         Contraseña: area2                     │")
    print("│    Acceso: Solo sus áreas asignadas (lectura en áreas)         │")
    print("└─────────────────────────────────────────────────────────────────┘")
    print("\n💡 Inicia el servidor con: python manage.py runserver")
    print("🌐 Accede en: http://127.0.0.1:8000/login/")
    print("\n")

if __name__ == '__main__':
    try:
        create_test_users()
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
