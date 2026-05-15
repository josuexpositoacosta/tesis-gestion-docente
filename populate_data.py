#!/usr/bin/env python
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
sys.path.insert(0, '/mnt/datos/mi carpeta de tesis/Tesis Mejorada')
django.setup()

from django.contrib.auth.models import User
from apps.empleados.models import Empleado, RolTrabajo
from apps.areas.models import Area
from apps.academicos.models import AcademicPeriod, PresupuestoMensual
from apps.calculo_salarial.models import Sobrecarga, Sobresfuerzo
from apps.users.models import Profile
from datetime import date, timedelta
from decimal import Decimal
import random

def populate():
    print("Iniciando populate de datos...")
    
    # Crear Roles de Trabajo
    print("1. Creando Roles de Trabajo...")
    roles = [
        {"nombre": "Profesor Titular", "salario_base": 1500.00, "tipo_empleado": "DOCENTE", "cuadro": True},
        {"nombre": "Profesor Auxiliar", "salario_base": 900.00, "tipo_empleado": "DOCENTE", "cuadro": False},
        {"nombre": "Instructor", "salario_base": 750.00, "tipo_empleado": "DOCENTE", "cuadro": False},
        {"nombre": "Jefe de Departamento", "salario_base": 1800.00, "tipo_empleado": "DOCENTE", "cuadro": True},
        {"nombre": "Técnico Superior", "salario_base": 650.00, "tipo_empleado": "NO_DOCENTE", "cuadro": False},
        {"nombre": "Administrativo", "salario_base": 550.00, "tipo_empleado": "NO_DOCENTE", "cuadro": False},
    ]
    roles_creados = []
    for r in roles:
        rol, _ = RolTrabajo.objects.get_or_create(
            nombre=r["nombre"],
            defaults={
                "salario_base": Decimal(str(r["salario_base"])),
                "tipo_empleado": r["tipo_empleado"],
                "cuadro": r["cuadro"]
            }
        )
        roles_creados.append(rol)
    print(f"   - {len(roles_creados)} roles creados")
    
    # Crear Áreas
    print("2. Creando Áreas...")
    areas = [
        {"nombre_area": "Departamento de Matemática", "max_empleados": 15},
        {"nombre_area": "Departamento de Física", "max_empleados": 10},
        {"nombre_area": "Departamento de Química", "max_empleados": 8},
        {"nombre_area": "Departamento de Computación", "max_empleados": 12},
        {"nombre_area": "Departamento de Idiomas", "max_empleados": 6},
        {"nombre_area": "Secretaría General", "max_empleados": 20},
    ]
    areas_creadas = []
    for a in areas:
        area, _ = Area.objects.get_or_create(
            nombre_area=a["nombre_area"],
            defaults={"max_empleados": a["max_empleados"]}
        )
        areas_creadas.append(area)
    print(f"   - {len(areas_creadas)} áreas creadas")
    
    # Crear Empleados
    print("3. Creando Empleados...")
    nombres = ["Juan", "Pedro", "María", "Ana", "Carlos", "Laura", "Miguel", "Sofia", "José", "Isabel"]
    apellidos = ["García", "Rodríguez", "Martínez", "López", "González", "Pérez", "Sánchez", "Ramírez", "Torres", "Flores"]
    
    empleados = []
    for i in range(20):
        nombre = random.choice(nombres)
        ape1 = random.choice(apellidos)
        ape2 = random.choice(apellidos)
        rol = random.choice(roles_creados)
        
        emp, created = Empleado.objects.get_or_create(
            id_expediente=f"EXP{1000+i}",
            defaults={
                "nombre": nombre,
                "apellido_1": ape1,
                "apellido_2": ape2,
                "rol_trabajo": rol,
                "es_activo": random.choice([True, True, True, False])
            }
        )
        if created:
            # Asignar áreas aleatorias
            num_areas = random.randint(0, 3)
            areas_asignadas = random.sample(areas_creadas, min(num_areas, len(areas_creadas)))
            for area in areas_asignadas:
                emp.area.add(area)
        empleados.append(emp)
    print(f"   - {len(empleados)} empleados creados")
    
    # Crear Períodos Académicos
    print("4. Creando Períodos Académicos...")
    periodos = [
        {"name": "Curso 2023-2024", "presupuesto_total": 500000.00, "start_date": date(2023, 9, 1), "end_date": date(2024, 7, 31)},
        {"name": "Curso 2024-2025", "presupuesto_total": 550000.00, "start_date": date(2024, 9, 1), "end_date": date(2025, 7, 31)},
        {"name": "Curso 2025-2026", "presupuesto_total": 600000.00, "start_date": date(2025, 9, 1), "end_date": date(2026, 7, 31)},
    ]
    periodos_creados = []
    for p in periodos:
        periodo, _ = AcademicPeriod.objects.get_or_create(
            name=p["name"],
            defaults={
                "presupuesto_total": Decimal(str(p["presupuesto_total"])),
                "start_date": p["start_date"],
                "end_date": p["end_date"]
            }
        )
        periodos_creados.append(periodo)
    print(f"   - {len(periodos_creados)} períodos creados")
    
    # Crear Presupuestos Mensuales
    print("5. Creando Presupuestos Mensuales...")
    
    for periodo in periodos_creados:
        # Determinar los meses válidos para este período
        año_inicio = periodo.start_date.year
        año_fin = periodo.end_date.year
        
        # Crear presupuestos solo para meses válidos del período
        for año in range(año_inicio, año_fin + 1):
            mes_inicio = 9 if año == año_inicio else 1
            mes_fin = 7 if año == año_fin else 12
            
            for mes in range(mes_inicio, mes_fin + 1):
                presupuesto_asignado = Decimal(str(round(random.uniform(30000, 80000), 2)))
                presupuesto_ejecutado = Decimal(str(round(random.uniform(15000, 90000), 2)))
                
                mes_date = date(año, mes, 1)
                
                try:
                    presupuesto, created = PresupuestoMensual.objects.get_or_create(
                        academic_period=periodo,
                        month=mes_date,
                        defaults={
                            "presupuesto_asignadoFSP": presupuesto_asignado,
                            "presupuesto_ejecutadoFSE": presupuesto_ejecutado
                        }
                    )
                except Exception as e:
                    print(f"   - Error creando presupuesto: {e}")
    print(f"   - presupuestos creados")
    
    # Crear Sobrecargas
    print("6. Creando Sobrecargas...")
    empleados_activos = [e for e in empleados if e.es_activo]
    
    for emp in empleados_activos[:10]:
        if emp.rol_trabajo.tipo_empleado == "DOCENTE":
            # Crear con campos válidos
            sobrecarga = Sobrecarga(empleado=emp)
            # Asignar horas aleatorias a las actividades
            for i in range(1, 12):
                setattr(sobrecarga, f'actividad_{i}', random.randint(0, 5))
            try:
                sobrecarga.save()
            except Exception as e:
                print(f"   - Error: {e}")
    print(f"   - sobrecargas creadas")
    
    # Crear Sobresfuerzos
    print("7. Creando Sobresfuerzos...")
    # Los sobresfuerzos requieren PresupuestoMensual, así que los creamos vinculados a presupuestos
    presupuestos = PresupuestoMensual.objects.all()[:10]
    for i, presupuesto in enumerate(presupuestos):
        for emp in random.sample(empleados_activos, min(3, len(empleados_activos))):
            if emp.rol_trabajo.tipo_empleado == "DOCENTE":
                try:
                    sobresfuerzo = Sobresfuerzo(
                        empleado=emp,
                        mensual=presupuesto,
                        indicador1=random.randint(10, 50),
                        indicador2=random.randint(10, 50),
                        indicador3=random.randint(10, 50),
                        indicador4=random.randint(10, 50)
                    )
                    sobresfuerzo.save()
                except Exception as e:
                    pass  # Ya existe o error
    print(f"   - sobresfuerzos creados")
    
    # Crear Usuarios (si no existen)
    print("8. Creando Usuarios...")
    if not User.objects.filter(username='admin').exists():
        admin = User.objects.create_user(
            username='admin',
            email='admin@sistema.edu',
            first_name='Administrador',
            last_name='Sistema',
            password='admin123'
        )
        if hasattr(admin, 'profile'):
            admin.profile.rol = 'JEFE_RRHH'
            admin.profile.save()
        print("   - Usuario admin creado")
    else:
        print("   - Usuario admin ya existe")
        
    if not User.objects.filter(username='jefe').exists():
        jefe = User.objects.create_user(
            username='jefe',
            email='jefe@sistema.edu',
            first_name='Jefe',
            last_name='Área',
            password='jefe123'
        )
        if hasattr(jefe, 'profile'):
            jefe.profile.rol = 'JEFE_AREA'
            jefe.profile.areas_asignadas.set(random.sample(areas_creadas, 2))
            jefe.profile.save()
        print("   - Usuario jefe creado")
    else:
        print("   - Usuario jefe ya existe")
    
    print("\n✅ Populate completado exitosamente!")
    print(f"\nResumen:")
    print(f"  - Roles: {RolTrabajo.objects.count()}")
    print(f"  - Áreas: {Area.objects.count()}")
    print(f"  - Empleados: {Empleado.objects.count()}")
    print(f"  - Períodos: {AcademicPeriod.objects.count()}")
    print(f"  - Presupuestos: {PresupuestoMensual.objects.count()}")
    print(f"  - Sobrecargas: {Sobrecarga.objects.count()}")
    print(f"  - Sobresfuerzos: {Sobresfuerzo.objects.count()}")
    print(f"  - Usuarios: {User.objects.count()}")

if __name__ == "__main__":
    populate()