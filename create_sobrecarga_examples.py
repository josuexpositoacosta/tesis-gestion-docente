#!/usr/bin/env python
"""
Script para crear ejemplos de Sobrecargas y Sobresfuerzos.
Ejecutar: python create_sobrecarga_examples.py
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
sys.path.insert(0, '/mnt/datos/mi carpeta de tesis/Tesis Mejorada')
django.setup()

from apps.calculo_salarial.models import Sobrecarga, Sobresfuerzo
from apps.empleados.models import Empleado
from apps.academicos.models import AcademicPeriod, PresupuestoMensual
from decimal import Decimal
import random

def create_sobrecarga_examples():
    print("=" * 70)
    print("CREANDO EJEMPLOS DE SOBRECARGAS Y SOBRESFUERZOS")
    print("=" * 70)
    
    # Verificar que existan empleados
    empleados = Empleado.objects.filter(es_activo=True)
    if not empleados.exists():
        print("\n❌ ERROR: No hay empleados en el sistema.")
        print("   💡 Ejecuta primero: python populate_data.py")
        return
    
    print(f"\n📊 Empleados disponibles: {empleados.count()}")
    
    # ========================================================================
    # LIMPIAR DATOS ANTERIORES
    # ========================================================================
    print("\n🧹 Limpiando sobrecargas y sobresfuerzos anteriores...")
    Sobrecarga.objects.all().delete()
    Sobresfuerzo.objects.all().delete()
    print("   ✅ Datos anteriores eliminados")
    
    # ========================================================================
    # CREAR SOBRECARGAS (Horas Extra)
    # ========================================================================
    print("\n1. CREANDO SOBRECARGAS (Horas Extra)...")
    
    # Patrones de distribución de horas realistas por categoría
    patrones_profesor_titular = {
        'actividad_1': (10, 20),   # Clases
        'actividad_2': (5, 15),    # Preparación
        'actividad_3': (3, 10),    # Consultas
        'actividad_4': (2, 8),     # Evaluaciones
        'actividad_5': (5, 12),    # Tutorías
        'actividad_6': (4, 10),    # Investigación
        'actividad_7': (3, 8),     # Extensión
        'actividad_8': (2, 6),     # Metodología
        'actividad_9': (1, 5),     # Otras
        'actividad_10': (2, 6),    # Administrativas
        'actividad_11': (4, 10),   # Posgrado
        'actividad_12': (2, 6),    # Superación
        'actividad_13': (1, 4),    # Comisiones
        'actividad_14': (1, 3),    # Otras docentes
    }
    
    patrones_profesor_auxiliar = {
        'actividad_1': (12, 25),   # Más clases
        'actividad_2': (6, 18),    # Más preparación
        'actividad_3': (4, 12),    # Consultas
        'actividad_4': (3, 10),    # Evaluaciones
        'actividad_5': (6, 15),    # Tutorías
        'actividad_6': (2, 8),     # Menos investigación
        'actividad_7': (2, 6),     # Extensión
        'actividad_8': (1, 5),     # Metodología
        'actividad_9': (1, 4),     # Otras
        'actividad_10': (1, 4),    # Administrativas
        'actividad_11': (0, 0),    # NO puede hacer posgrado
        'actividad_12': (0, 0),    # NO puede hacer superación
        'actividad_13': (0, 0),    # NO puede hacer comisiones
        'actividad_14': (0, 0),    # NO puede hacer otras docentes
    }
    
    patrones_instructor = {
        'actividad_1': (15, 30),   # Muchas clases
        'actividad_2': (8, 20),    # Mucha preparación
        'actividad_3': (5, 15),    # Consultas
        'actividad_4': (4, 12),    # Evaluaciones
        'actividad_5': (4, 10),    # Tutorías
        'actividad_6': (1, 5),     # Poca investigación
        'actividad_7': (1, 4),     # Extensión
        'actividad_8': (1, 3),     # Metodología
        'actividad_9': (1, 3),     # Otras
        'actividad_10': (0, 8),    # Administrativas (máx 8h)
        'actividad_11': (0, 0),    # NO puede hacer posgrado
        'actividad_12': (0, 0),    # NO puede hacer superación
        'actividad_13': (0, 0),    # NO puede hacer comisiones
        'actividad_14': (0, 0),    # NO puede hacer otras docentes
    }
    
    # Verificar/crear presupuestos mensuales
    presupuestos = PresupuestoMensual.objects.all()
    if not presupuestos.exists():
        print("   ⚠️  No hay presupuestos mensuales. Creando período y presupuestos...")
        
        # Buscar o crear período académico
        periodo = AcademicPeriod.objects.filter(activo=True).first()
        if not periodo:
            from datetime import date
            periodo = AcademicPeriod.objects.create(
                name="Curso 2025-2026",
                start_date=date(2025, 9, 1),
                end_date=date(2026, 7, 31),
                presupuesto_total=Decimal('500000.00'),
                activo=True
            )
            print(f"   ✅ Período académico creado: {periodo.name}")
        
        # Crear presupuestos mensuales para diferentes meses
        meses = ['Septiembre', 'Octubre', 'Noviembre', 'Diciembre', 'Enero', 'Febrero', 
                 'Marzo', 'Abril', 'Mayo', 'Junio']
        for mes in meses:
            PresupuestoMensual.objects.create(
                periodo_academico=periodo,
                mes=mes,
                presupuesto_asignado=Decimal('50000.00'),
                presupuesto_disponible=Decimal('37000.00')  # 74%
            )
        presupuestos = PresupuestoMensual.objects.all()
        print(f"   ✅ {presupuestos.count()} presupuestos mensuales creados")
    
    presupuestos_list = list(presupuestos)
    sobrecargas_creadas = 0
    errores = []
    presupuesto_idx = 0
    
    for empleado in empleados:
        # Solo docentes pueden tener sobrecarga
        if empleado.rol_trabajo.tipo_empleado != 'DOCENTE':
            continue
        
        # Verificar que hay presupuestos disponibles
        if presupuesto_idx >= len(presupuestos_list):
            print(f"   ⚠️  No hay más presupuestos disponibles (OneToOne constraint)")
            break
        
        presupuesto_actual = presupuestos_list[presupuesto_idx]
        presupuesto_idx += 1
        
        # Seleccionar patrón según categoría
        categoria = empleado.rol_trabajo.nombre
        if 'Titular' in categoria or 'Jefe' in categoria:
            patron = patrones_profesor_titular
        elif 'Auxiliar' in categoria:
            patron = patrones_profesor_auxiliar
        elif 'Instructor' in categoria:
            patron = patrones_instructor
        else:
            patron = patrones_profesor_auxiliar  # Default
        
        # Crear sobrecarga con presupuesto mensual
        sobrecarga = Sobrecarga(empleado=empleado, mensual=presupuesto_actual)
        
        # Asignar horas según patrón
        total_horas = 0
        for actividad, (min_h, max_h) in patron.items():
            if max_h == 0:
                horas = 0
            else:
                horas = random.randint(min_h, max_h)
            setattr(sobrecarga, actividad, horas)
            total_horas += horas
        
        # Asegurar que no exceda límites (HSP máximo 190.6)
        carga_base = 57 if empleado.rol_trabajo.cuadro else 114
        hsp = total_horas - carga_base
        
        # Si excede, reducir proporcionalmente
        if hsp > 190:
            factor = 190.0 / hsp
            for i in range(1, 15):
                actividad = f'actividad_{i}'
                horas_actual = getattr(sobrecarga, actividad)
                if horas_actual > 0:
                    setattr(sobrecarga, actividad, int(horas_actual * factor))
        
        # Intentar guardar
        try:
            sobrecarga.save()
            sobrecargas_creadas += 1
            print(f"   ✅ {empleado.nombre} {empleado.apellido_1} ({presupuesto_actual.mes}) - THP: {sobrecarga.thp}h, HSP: {sobrecarga.hsp}h, CSC: ${sobrecarga.thc}")
        except Exception as e:
            errores.append(f"{empleado.nombre} {empleado.apellido_1}: {str(e)}")
    
    print(f"\n   📊 Total: {sobrecargas_creadas} sobrecargas creadas")
    if errores:
        print(f"   ⚠️  {len(errores)} errores:")
        for error in errores[:5]:  # Mostrar solo los primeros 5
            print(f"      - {error}")
    
    # ========================================================================
    # CREAR SOBRESFUERZOS (Bonificación por Desempeño)
    # ========================================================================
    print("\n2. CREANDO SOBRESFUERZOS (Bonificación por Desempeño)...")
    
    # Usar presupuestos que NO tienen sobrecarga asignada
    # Ya que mensual es OneToOne, cada presupuesto solo puede tener UNA sobrecarga
    # Pero puede tener múltiples sobresfuerzos si cambiamos el diseño
    # Por ahora, usaremos presupuestos diferentes
    
    presupuestos_disponibles = []
    for p in presupuestos_list:
        # Verificar si este presupuesto ya tiene sobresfuerzo
        if not hasattr(p, 'sobresfuerzo'):
            presupuestos_disponibles.append(p)
    
    if not presupuestos_disponibles:
        print("   ⚠️  No hay presupuestos disponibles para sobresfuerzos (todos están usados)")
        print("   💡 El modelo tiene OneToOneField - solo un sobresfuerzo por presupuesto")
    else:
        print(f"   📊 Presupuestos disponibles: {len(presupuestos_disponibles)}")
    
    # Patrones de indicadores por desempeño
    patrones_desempeno = {
        'excelente': {
            'indicador1': (35, 40),  # Publicaciones (max 40)
            'indicador2': (18, 20),  # Proyectos (max 20)
            'indicador3': (18, 20),  # Eventos (max 20)
            'indicador4': (18, 20),  # Tutorías (max 20)
        },
        'muy_bueno': {
            'indicador1': (25, 34),
            'indicador2': (12, 17),
            'indicador3': (12, 17),
            'indicador4': (12, 17),
        },
        'bueno': {
            'indicador1': (15, 24),
            'indicador2': (8, 11),
            'indicador3': (8, 11),
            'indicador4': (8, 11),
        },
        'regular': {
            'indicador1': (5, 14),
            'indicador2': (3, 7),
            'indicador3': (3, 7),
            'indicador4': (3, 7),
        },
    }
    
    sobresfuerzos_creados = 0
    errores_sf = []
    presupuesto_sf_idx = 0
    
    for empleado in empleados:
        # Solo docentes pueden tener sobresfuerzo
        if empleado.rol_trabajo.tipo_empleado != 'DOCENTE':
            continue
        
        # Verificar que hay presupuestos disponibles
        if presupuesto_sf_idx >= len(presupuestos_disponibles):
            print(f"   ⚠️  No hay más presupuestos disponibles para sobresfuerzos")
            break
        
        presupuesto_sf = presupuestos_disponibles[presupuesto_sf_idx]
        presupuesto_sf_idx += 1
        
        # Asignar desempeño aleatorio (más probabilidad de bueno/muy bueno)
        desempeno = random.choices(
            ['excelente', 'muy_bueno', 'bueno', 'regular'],
            weights=[10, 30, 40, 20]
        )[0]
        
        patron = patrones_desempeno[desempeno]
        
        # Crear sobresfuerzo
        sobresfuerzo = Sobresfuerzo(
            empleado=empleado,
            mensual=presupuesto_sf
        )
        
        # Asignar indicadores
        for indicador, (min_pts, max_pts) in patron.items():
            valor = random.randint(min_pts, max_pts)
            setattr(sobresfuerzo, indicador, valor)
        
        # Intentar guardar
        try:
            sobresfuerzo.save()
            sobresfuerzos_creados += 1
            print(f"   ✅ {empleado.nombre} {empleado.apellido_1} ({presupuesto_sf.mes}) - TP: {sobresfuerzo.tp} pts, C.Max: ${sobresfuerzo.c_maxima}")
        except Exception as e:
            errores_sf.append(f"{empleado.nombre} {empleado.apellido_1}: {str(e)}")
    
    print(f"\n   📊 Total: {sobresfuerzos_creados} sobresfuerzos creados")
    if errores_sf:
        print(f"   ⚠️  {len(errores_sf)} errores:")
        for error in errores_sf[:5]:
            print(f"      - {error}")
    
    # ========================================================================
    # RESUMEN FINAL
    # ========================================================================
    print("\n" + "=" * 70)
    print("✅ EJEMPLOS CREADOS EXITOSAMENTE")
    print("=" * 70)
    print(f"\n📊 RESUMEN:")
    print(f"   - Sobrecargas (Horas Extra): {sobrecargas_creadas}")
    print(f"   - Sobresfuerzos (Bonificaciones): {sobresfuerzos_creados}")
    print(f"   - Total de registros: {sobrecargas_creadas + sobresfuerzos_creados}")
    
    print("\n💡 Ahora puedes:")
    print("   1. Ver sobrecargas en: http://127.0.0.1:8000/sobrecargas/")
    print("   2. Ver sobresfuerzos en: http://127.0.0.1:8000/sobresfuerzos/")
    print("   3. Probar con diferentes usuarios (admin, rrhh, area1, area2)")
    print("\n")

if __name__ == '__main__':
    try:
        create_sobrecarga_examples()
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
