# apps/calculo_salarial/tests.py
from django.test import TestCase
from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import ValidationError
from datetime import date

from apps.calculo_salarial.models import Sobresfuerzo, Sobrecarga
from apps.empleados.models import Empleado, RolTrabajo
from apps.academicos.models import AcademicPeriod, PresupuestoMensual
from apps.areas.models import Area


class SobresfuerzoTestCase(TestCase):
    """Tests para el modelo Sobresfuerzo y sus cálculos"""
    
    def setUp(self):
        """Configurar datos de prueba"""
        # Crear área
        self.area = Area.objects.create(
            nombre_area="Facultad de Tecnologías",
            max_empleados=50
        )
        
        # Crear rol de trabajo
        self.rol = RolTrabajo.objects.create(
            nombre="Profesor Titular",
            salario_base=Decimal('5000.00'),
            tipo_empleado='DOCENTE',
            cuadro=False
        )
        
        # Crear empleado
        self.empleado = Empleado.objects.create(
            id_expediente="E001",
            nombre="Juan",
            apellido_1="Pérez",
            apellido_2="García",
            rol_trabajo=self.rol,
            es_activo=True
        )
        self.empleado.area.add(self.area)
        
        # Crear período académico
        self.periodo = AcademicPeriod.objects.create(
            name="Período 2025-2026",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            presupuesto_total=Decimal('120000.00')
        )
        
        # Obtener presupuesto mensual (se crea automáticamente)
        self.presupuesto_mensual = PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        ).first()
        
        # Ajustar presupuesto para pruebas
        self.presupuesto_mensual.presupuesto_asignadoFSP = Decimal('10000.00')
        self.presupuesto_mensual.presupuesto_ejecutadoFSE = Decimal('0.00')
        self.presupuesto_mensual.save()

    def test_tp_calculo_correcto(self):
        """Test 1: TP (Total Puntos) se calcula correctamente como suma de indicadores"""
        sobresfuerzo = Sobresfuerzo.objects.create(
            empleado=self.empleado,
            mensual=self.presupuesto_mensual,
            indicador1=40,
            indicador2=20,
            indicador3=20,
            indicador4=20
        )
        
        # TP debe ser la suma de todos los indicadores
        self.assertEqual(sobresfuerzo.tp, 100)
        
    def test_tp_con_puntos_parciales(self):
        """Test 2: TP con evaluación parcial"""
        sobresfuerzo = Sobresfuerzo.objects.create(
            empleado=self.empleado,
            mensual=self.presupuesto_mensual,
            indicador1=30,  # 30 de 40
            indicador2=15,  # 15 de 20
            indicador3=10,  # 10 de 20
            indicador4=20   # 20 de 20
        )
        
        self.assertEqual(sobresfuerzo.tp, 75)

    def test_sb_salario_base(self):
        """Test 3: SB (Salario Base) se obtiene correctamente del rol"""
        sobresfuerzo = Sobresfuerzo.objects.create(
            empleado=self.empleado,
            mensual=self.presupuesto_mensual,
            indicador1=40, indicador2=20, indicador3=20, indicador4=20
        )
        
        self.assertEqual(sobresfuerzo.sb, Decimal('5000.00'))

    def test_c_maxima_formula_correcta(self):
        """Test 4: C Máxima = (SB × TP) / 100"""
        sobresfuerzo = Sobresfuerzo.objects.create(
            empleado=self.empleado,
            mensual=self.presupuesto_mensual,
            indicador1=40,
            indicador2=20,
            indicador3=20,
            indicador4=20
        )
        
        # C Máxima = (5000 × 100) / 100 = 5000.00
        esperado = Decimal('5000.00')
        self.assertEqual(sobresfuerzo.c_maxima, esperado)

    def test_c_maxima_con_puntos_parciales(self):
        """Test 5: C Máxima con evaluación parcial"""
        sobresfuerzo = Sobresfuerzo.objects.create(
            empleado=self.empleado,
            mensual=self.presupuesto_mensual,
            indicador1=20,  # 50% del indicador 1
            indicador2=10,  # 50% del indicador 2
            indicador3=10,  # 50% del indicador 3
            indicador4=10   # 50% del indicador 4
        )
        
        # TP = 50, C Máxima = (5000 × 50) / 100 = 2500.00
        esperado = Decimal('2500.00')
        self.assertEqual(sobresfuerzo.c_maxima, esperado)

    def test_pa_con_presupuesto_suficiente(self):
        """Test 6: PA cuando hay presupuesto suficiente (PA >= 1)"""
        # Crear un sobresfuerzo que requiera poco dinero
        sobresfuerzo = Sobresfuerzo.objects.create(
            empleado=self.empleado,
            mensual=self.presupuesto_mensual,
            indicador1=10,
            indicador2=5,
            indicador3=5,
            indicador4=5
        )
        
        # TP = 25, C Máxima = (5000 × 25) / 100 = 1250
        # FNE = 10000 × 0.74 = 7400
        # PA = 7400 / 1250 = 5.92 > 1
        
        pa = Sobresfuerzo.calcular_pa(self.presupuesto_mensual)
        self.assertGreater(pa, Decimal('1'))

    def test_pa_con_presupuesto_insuficiente(self):
        """Test 7: PA cuando no hay presupuesto suficiente (PA < 1)"""
        # Ajustar presupuesto a muy bajo
        self.presupuesto_mensual.presupuesto_asignadoFSP = Decimal('1000.00')
        self.presupuesto_mensual.save()
        
        # Crear sobresfuerzo que requiera mucho dinero
        sobresfuerzo = Sobresfuerzo.objects.create(
            empleado=self.empleado,
            mensual=self.presupuesto_mensual,
            indicador1=40,
            indicador2=20,
            indicador3=20,
            indicador4=20
        )
        
        # TP = 100, C Máxima = 5000
        # FNE = 1000 × 0.74 = 740
        # PA = 740 / 5000 = 0.148 < 1
        
        pa = Sobresfuerzo.calcular_pa(self.presupuesto_mensual)
        self.assertLess(pa, Decimal('1'))

    def test_ca_cuantia_ajustada(self):
        """Test 8: CA (Cuantía Ajustada) = C Máxima × PA"""
        sobresfuerzo = Sobresfuerzo.objects.create(
            empleado=self.empleado,
            mensual=self.presupuesto_mensual,
            indicador1=40,
            indicador2=20,
            indicador3=20,
            indicador4=20
        )
        
        # Verificar que CA se calcula
        ca = sobresfuerzo.ca
        c_maxima = sobresfuerzo.c_maxima
        pa = Sobresfuerzo.calcular_pa(self.presupuesto_mensual)
        
        esperado = c_maxima * pa
        self.assertEqual(ca, esperado)

    def test_uso_de_74_porciento(self):
        """Test 9: Verificar que se usa 74% del presupuesto"""
        # FNE debe ser 74% del presupuesto asignado
        presupuesto_asignado = Decimal('10000.00')
        fne_esperado = presupuesto_asignado * Decimal('0.74')
        
        # Crear sobresfuerzo
        sobresfuerzo = Sobresfuerzo.objects.create(
            empleado=self.empleado,
            mensual=self.presupuesto_mensual,
            indicador1=40, indicador2=20, indicador3=20, indicador4=20
        )
        
        # Calcular FNE manualmente
        pa = Sobresfuerzo.calcular_pa(self.presupuesto_mensual)
        suma_c_maxima = sobresfuerzo.c_maxima
        
        # FNE = PA × suma_c_maxima
        fne_calculado = pa * suma_c_maxima
        
        # Debería ser cercano a 7400
        self.assertAlmostEqual(
            float(fne_calculado), 
            float(fne_esperado), 
            delta=0.01
        )


class SobrecargaTestCase(TestCase):
    """Tests para el modelo Sobrecarga y sus cálculos"""
    
    def setUp(self):
        """Configurar datos de prueba"""
        # Crear área
        self.area = Area.objects.create(
            nombre_area="Facultad de Tecnologías",
            max_empleados=50
        )
        
        # Crear rol de trabajo (NO cuadro)
        self.rol_regular = RolTrabajo.objects.create(
            nombre="Profesor Auxiliar",
            salario_base=Decimal('4800.00'),
            tipo_empleado='DOCENTE',
            cuadro=False
        )
        
        # Crear rol de trabajo (cuadro)
        self.rol_cuadro = RolTrabajo.objects.create(
            nombre="Decano",
            salario_base=Decimal('6000.00'),
            tipo_empleado='DOCENTE',
            cuadro=True
        )
        
        # Crear empleados
        self.empleado_regular = Empleado.objects.create(
            id_expediente="E001",
            nombre="María",
            apellido_1="López",
            apellido_2="Martínez",
            rol_trabajo=self.rol_regular,
            es_activo=True
        )
        self.empleado_regular.area.add(self.area)
        
        self.empleado_cuadro = Empleado.objects.create(
            id_expediente="E002",
            nombre="Carlos",
            apellido_1="Rodríguez",
            apellido_2="Pérez",
            rol_trabajo=self.rol_cuadro,
            es_activo=True
        )
        self.empleado_cuadro.area.add(self.area)
        
        # Crear período académico
        self.periodo = AcademicPeriod.objects.create(
            name="Período 2025-2026",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            presupuesto_total=Decimal('120000.00')
        )
        
        # Obtener presupuesto mensual
        self.presupuesto_mensual = PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        ).first()
        
        self.presupuesto_mensual.presupuesto_asignadoFSP = Decimal('10000.00')
        self.presupuesto_mensual.presupuesto_ejecutadoFSE = Decimal('0.00')
        self.presupuesto_mensual.save()

    def test_thp_calculo_correcto(self):
        """Test 1: THP (Total Horas Trabajadas) suma todas las actividades"""
        sobrecarga = Sobrecarga.objects.create(
            empleado=self.empleado_regular,
            mensual=self.presupuesto_mensual,
            actividad_1=20,
            actividad_2=20,
            actividad_3=20,
            actividad_4=20,
            actividad_5=20,
            actividad_6=14,  # Total = 114 horas (carga base)
        )
        
        self.assertEqual(sobrecarga.thp, 114)

    def test_hsp_regular_sin_sobrecarga(self):
        """Test 2: HSP para empleado regular con 114 horas (sin sobrecarga)"""
        sobrecarga = Sobrecarga.objects.create(
            empleado=self.empleado_regular,
            mensual=self.presupuesto_mensual,
            actividad_1=114  # Exactamente la carga base
        )
        
        # HSP = THP - 114 = 114 - 114 = 0
        self.assertEqual(sobrecarga.hsp, 0)

    def test_hsp_regular_con_sobrecarga(self):
        """Test 3: HSP para empleado regular con horas extra"""
        sobrecarga = Sobrecarga.objects.create(
            empleado=self.empleado_regular,
            mensual=self.presupuesto_mensual,
            actividad_1=120  # 6 horas extra
        )
        
        # HSP = THP - 114 = 120 - 114 = 6
        self.assertEqual(sobrecarga.hsp, 6)

    def test_hsp_cuadro_sin_sobrecarga(self):
        """Test 4: HSP para cuadro con 57 horas (sin sobrecarga)"""
        sobrecarga = Sobrecarga.objects.create(
            empleado=self.empleado_cuadro,
            mensual=self.presupuesto_mensual,
            actividad_1=57  # Exactamente la carga base de cuadro
        )
        
        # HSP = THP - 57 = 57 - 57 = 0
        self.assertEqual(sobrecarga.hsp, 0)

    def test_hsp_cuadro_con_sobrecarga(self):
        """Test 5: HSP para cuadro con horas extra"""
        sobrecarga = Sobrecarga.objects.create(
            empleado=self.empleado_cuadro,
            mensual=self.presupuesto_mensual,
            actividad_1=70  # 13 horas extra
        )
        
        # HSP = THP - 57 = 70 - 57 = 13
        self.assertEqual(sobrecarga.hsp, 13)

    def test_hsp_negativo_se_convierte_a_cero(self):
        """Test 6: HSP negativo se convierte a 0"""
        sobrecarga = Sobrecarga.objects.create(
            empleado=self.empleado_regular,
            mensual=self.presupuesto_mensual,
            actividad_1=50  # Menos de 114 horas
        )
        
        # HSP = max(50 - 114, 0) = 0
        self.assertEqual(sobrecarga.hsp, 0)

    def test_thc_tarifa_horaria(self):
        """Test 7: THC (Tarifa Horaria) = (salario_base / 24) / 8"""
        sobrecarga = Sobrecarga.objects.create(
            empleado=self.empleado_regular,
            mensual=self.presupuesto_mensual,
            actividad_1=120
        )
        
        # THC = (4800 / 24) / 8 = 200 / 8 = 25.00
        esperado = (Decimal('4800.00') / Decimal('24')) / Decimal('8')
        self.assertEqual(sobrecarga.thc, esperado)

    def test_tpp_pago_final(self):
        """Test 8: TPP (Total a Pagar) = CSC × HSP"""
        sobrecarga = Sobrecarga.objects.create(
            empleado=self.empleado_regular,
            mensual=self.presupuesto_mensual,
            actividad_1=120  # 6 horas de sobrecarga
        )
        
        # Verificar que TPP se calcula
        tpp = sobrecarga.tpp
        self.assertIsNotNone(tpp)
        self.assertGreaterEqual(tpp, Decimal('0'))

    def test_multiples_sobrecargas_mismo_mes(self):
        """Test 9: Múltiples sobrecargas en el mismo mes"""
        sobrecarga1 = Sobrecarga.objects.create(
            empleado=self.empleado_regular,
            mensual=self.presupuesto_mensual,
            actividad_1=120
        )
        
        # Crear otro presupuesto mensual para el segundo empleado
        presupuesto_mensual_2 = PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        )[1]
        
        sobrecarga2 = Sobrecarga.objects.create(
            empleado=self.empleado_cuadro,
            mensual=presupuesto_mensual_2,
            actividad_1=70
        )
        
        # Verificar que ambos se calculan independientemente
        self.assertEqual(sobrecarga1.hsp, 6)  # 120 - 114
        self.assertEqual(sobrecarga2.hsp, 13)  # 70 - 57


class PresupuestoDisponibleTestCase(TestCase):
    """Tests para la property presupuesto_disponible"""
    
    def setUp(self):
        """Configurar datos de prueba"""
        self.periodo = AcademicPeriod.objects.create(
            name="Período Test",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            presupuesto_total=Decimal('120000.00')
        )
        
        self.presupuesto_mensual = PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        ).first()

    def test_presupuesto_disponible_sin_ejecutar(self):
        """Test 1: Presupuesto disponible cuando no se ha ejecutado nada"""
        self.presupuesto_mensual.presupuesto_asignadoFSP = Decimal('10000.00')
        self.presupuesto_mensual.presupuesto_ejecutadoFSE = Decimal('0.00')
        self.presupuesto_mensual.save()
        
        # Disponible = 10000 - 0 = 10000
        self.assertEqual(
            self.presupuesto_mensual.presupuesto_disponible,
            Decimal('10000.00')
        )

    def test_presupuesto_disponible_parcialmente_ejecutado(self):
        """Test 2: Presupuesto disponible con ejecución parcial"""
        self.presupuesto_mensual.presupuesto_asignadoFSP = Decimal('10000.00')
        self.presupuesto_mensual.presupuesto_ejecutadoFSE = Decimal('6000.00')
        self.presupuesto_mensual.save()
        
        # Disponible = 10000 - 6000 = 4000
        self.assertEqual(
            self.presupuesto_mensual.presupuesto_disponible,
            Decimal('4000.00')
        )

    def test_presupuesto_disponible_completamente_ejecutado(self):
        """Test 3: Presupuesto disponible cuando está agotado"""
        self.presupuesto_mensual.presupuesto_asignadoFSP = Decimal('10000.00')
        self.presupuesto_mensual.presupuesto_ejecutadoFSE = Decimal('10000.00')
        self.presupuesto_mensual.save()
        
        # Disponible = 10000 - 10000 = 0
        self.assertEqual(
            self.presupuesto_mensual.presupuesto_disponible,
            Decimal('0.00')
        )

    def test_presupuesto_disponible_redondeo(self):
        """Test 4: Presupuesto disponible con redondeo correcto"""
        self.presupuesto_mensual.presupuesto_asignadoFSP = Decimal('10000.33')
        self.presupuesto_mensual.presupuesto_ejecutadoFSE = Decimal('3456.78')
        self.presupuesto_mensual.save()
        
        # Disponible = 10000.33 - 3456.78 = 6543.55
        esperado = Decimal('6543.55')
        self.assertEqual(
            self.presupuesto_mensual.presupuesto_disponible,
            esperado
        )


class PeriodosConfigurablesTestCase(TestCase):
    """Tests para períodos académicos con cantidad de meses configurable"""
    
    def test_periodo_automatico_10_meses(self):
        """Test 1: Período automático de 10 meses (sep-jun)"""
        periodo = AcademicPeriod.objects.create(
            name="Período 2025-2026",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            presupuesto_total=Decimal('100000.00')
        )
        
        # Debe calcular 10 meses automáticamente
        self.assertEqual(periodo.cantidad_meses(), 10)
    
    def test_periodo_manual_10_meses(self):
        """Test 2: Período con cantidad_meses_manual = 10"""
        periodo = AcademicPeriod.objects.create(
            name="Período 10 meses",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            presupuesto_total=Decimal('100000.00'),
            cantidad_meses_manual=10
        )
        
        # Debe usar el valor manual
        self.assertEqual(periodo.cantidad_meses(), 10)
    
    def test_periodo_manual_crea_n_presupuestos(self):
        """Test 3: Período manual crea exactamente N presupuestos"""
        periodo = AcademicPeriod.objects.create(
            name="Período 8 meses",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            presupuesto_total=Decimal('80000.00'),
            cantidad_meses_manual=8
        )
        
        # Debe crear exactamente 8 presupuestos
        presupuestos = PresupuestoMensual.objects.filter(
            academic_period=periodo
        ).count()
        self.assertEqual(presupuestos, 8)
    
    def test_presupuesto_distribuido_equitativamente(self):
        """Test 4: Presupuesto se distribuye equitativamente entre meses"""
        periodo = AcademicPeriod.objects.create(
            name="Período 10 meses",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            presupuesto_total=Decimal('100000.00'),
            cantidad_meses_manual=10
        )
        
        # Presupuesto por mes = 100000 / 10 = 10000
        presupuestos = list(PresupuestoMensual.objects.filter(
            academic_period=periodo
        ))
        
        # Verificar que todos los meses tengan presupuesto similar
        for pm in presupuestos[:-1]:  # Todos menos el último
            self.assertAlmostEqual(
                float(pm.presupuesto_asignadoFSP),
                10000.00,
                delta=1.00
            )
        
        # Verificar que la suma total sea exacta
        suma_total = sum(
            pm.presupuesto_asignadoFSP 
            for pm in presupuestos
        )
        self.assertEqual(suma_total, Decimal('100000.00'))
    
    def test_validacion_cantidad_minima(self):
        """Test 5: Validación de cantidad mínima de meses"""
        with self.assertRaises(ValidationError):
            periodo = AcademicPeriod(
                name="Período inválido",
                start_date=date(2025, 9, 1),
                end_date=date(2026, 6, 30),
                presupuesto_total=Decimal('100000.00'),
                cantidad_meses_manual=0  # Inválido: debe ser >= 1
            )
            periodo.full_clean()
    
    def test_validacion_cantidad_maxima(self):
        """Test 6: Validación de cantidad máxima de meses"""
        with self.assertRaises(ValidationError):
            periodo = AcademicPeriod(
                name="Período inválido",
                start_date=date(2025, 1, 1),
                end_date=date(2025, 12, 31),
                presupuesto_total=Decimal('100000.00'),
                cantidad_meses_manual=15  # Inválido: debe ser <= 12
            )
            periodo.full_clean()
    
    def test_validacion_diferencia_razonable(self):
        """Test 7: Validación de diferencia razonable entre manual y automático"""
        # Período de 10 meses (sep-jun)
        # Si especificas 4 meses manual, debería fallar (diferencia > 2)
        with self.assertRaises(ValidationError):
            periodo = AcademicPeriod(
                name="Período inválido",
                start_date=date(2025, 9, 1),
                end_date=date(2026, 6, 30),  # 10 meses
                presupuesto_total=Decimal('100000.00'),
                cantidad_meses_manual=4  # Diferencia de 6 meses: inválido
            )
            periodo.full_clean()
    
    def test_meses_consecutivos_desde_inicio(self):
        """Test 8: Meses son consecutivos desde fecha de inicio"""
        # Período de 8 meses (sep-abr) pero queremos solo 6
        # Diferencia de 2 meses: dentro del límite permitido
        periodo = AcademicPeriod.objects.create(
            name="Período 6 meses",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 4, 30),  # 8 meses automáticos
            presupuesto_total=Decimal('60000.00'),
            cantidad_meses_manual=6  # 6 meses manual (diferencia = 2)
        )
        
        # Obtener presupuestos ordenados por fecha
        presupuestos = PresupuestoMensual.objects.filter(
            academic_period=periodo
        ).order_by('month')
        
        # Verificar que empiezan en septiembre 2025
        self.assertEqual(
            presupuestos[0].month,
            date(2025, 9, 1)
        )
        
        # Verificar que hay exactamente 6 presupuestos
        self.assertEqual(presupuestos.count(), 6)
        
        # Verificar que son consecutivos (sep, oct, nov, dic, ene, feb)
        meses_esperados = [
            date(2025, 9, 1),
            date(2025, 10, 1),
            date(2025, 11, 1),
            date(2025, 12, 1),
            date(2026, 1, 1),
            date(2026, 2, 1),
        ]
        
        for i, pm in enumerate(presupuestos):
            self.assertEqual(pm.month, meses_esperados[i])


class RedistribucionPresupuestoTestCase(TestCase):
    """Tests para redistribución manual de presupuestos"""
    
    def setUp(self):
        """Crear datos de prueba para redistribución"""
        from django.contrib.auth.models import User
        from apps.users.models import Profile
        
        # Crear usuario JEFE_RRHH para permisos
        self.user_rrhh = User.objects.create_user(
            username='jefe_rrhh_test',
            password='test123',
            is_staff=True
        )
        
        # El profile se crea automáticamente por el signal, solo actualizarlo
        self.profile_rrhh = self.user_rrhh.profile
        self.profile_rrhh.rol = 'JEFE_RRHH'
        self.profile_rrhh.save()
        
        # Crear período de prueba
        self.periodo = AcademicPeriod.objects.create(
            name="Período Test Redistribución",
            start_date=date(2025, 9, 1),
            end_date=date(2026, 6, 30),
            presupuesto_total=Decimal('100000.00'),
            cantidad_meses_manual=10
        )
    
    def test_suma_presupuestos_igual_a_total(self):
        """Test 1: Suma de presupuestos mensuales = presupuesto total"""
        presupuestos = PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        )
        
        suma = sum(pm.presupuesto_asignadoFSP for pm in presupuestos)
        
        self.assertEqual(suma, self.periodo.presupuesto_total)
    
    def test_redistribucion_correcta(self):
        """Test 2: Redistribución manual manteniendo suma total"""
        presupuestos = list(PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        ).order_by('month'))
        
        # Redistribuir: quitar $2000 del primer mes y agregarlo al segundo
        presupuestos[0].presupuesto_asignadoFSP -= Decimal('2000.00')
        presupuestos[0].save()
        
        presupuestos[1].presupuesto_asignadoFSP += Decimal('2000.00')
        presupuestos[1].save()
        
        # Verificar que la suma total sigue siendo correcta
        suma = sum(
            pm.presupuesto_asignadoFSP 
            for pm in PresupuestoMensual.objects.filter(
                academic_period=self.periodo
            )
        )
        
        self.assertEqual(suma, self.periodo.presupuesto_total)
    
    def test_redistribucion_extrema(self):
        """Test 3: Redistribución extrema (todo a un mes)"""
        presupuestos = list(PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        ).order_by('month'))
        
        # Poner todo el presupuesto en el primer mes
        for i, pm in enumerate(presupuestos):
            if i == 0:
                pm.presupuesto_asignadoFSP = self.periodo.presupuesto_total
            else:
                pm.presupuesto_asignadoFSP = Decimal('0.00')
            pm.save()
        
        # Verificar suma
        suma = sum(
            pm.presupuesto_asignadoFSP 
            for pm in PresupuestoMensual.objects.filter(
                academic_period=self.periodo
            )
        )
        
        self.assertEqual(suma, self.periodo.presupuesto_total)
    
    def test_redistribucion_equitativa_personalizada(self):
        """Test 4: Redistribución equitativa personalizada"""
        presupuestos = list(PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        ).order_by('month'))
        
        # Distribuir: primeros 5 meses $15000, últimos 5 meses $5000
        for i, pm in enumerate(presupuestos):
            if i < 5:
                pm.presupuesto_asignadoFSP = Decimal('15000.00')
            else:
                pm.presupuesto_asignadoFSP = Decimal('5000.00')
            pm.save()
        
        # Verificar suma
        suma = sum(
            pm.presupuesto_asignadoFSP 
            for pm in PresupuestoMensual.objects.filter(
                academic_period=self.periodo
            )
        )
        
        self.assertEqual(suma, self.periodo.presupuesto_total)
    
    def test_validacion_presupuesto_negativo(self):
        """Test 5: Validar que no se permitan presupuestos negativos"""
        pm = PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        ).first()
        
        # Intentar asignar presupuesto negativo debería fallar
        # porque la validación en save() comprueba que ejecutado <= asignado
        pm.presupuesto_asignadoFSP = Decimal('-1000.00')
        
        # El save() debe levantar ValidationError
        with self.assertRaises(ValidationError):
            pm.save()
    
    def test_decimales_precision(self):
        """Test 6: Verificar precisión decimal en redistribución"""
        presupuestos = list(PresupuestoMensual.objects.filter(
            academic_period=self.periodo
        ).order_by('month'))
        
        # Distribuir con decimales complejos
        presupuestos[0].presupuesto_asignadoFSP = Decimal('9999.99')
        presupuestos[0].save()
        
        # Calcular resto para mantener suma exacta
        resto = self.periodo.presupuesto_total - Decimal('9999.99')
        resto_por_mes = resto / Decimal(len(presupuestos) - 1)
        
        for i, pm in enumerate(presupuestos[1:], 1):
            if i == len(presupuestos) - 1:
                # Último mes ajusta cualquier diferencia
                suma_parcial = sum(
                    p.presupuesto_asignadoFSP 
                    for p in presupuestos[:-1]
                )
                pm.presupuesto_asignadoFSP = self.periodo.presupuesto_total - suma_parcial
            else:
                pm.presupuesto_asignadoFSP = resto_por_mes.quantize(
                    Decimal('0.01'), 
                    rounding=ROUND_HALF_UP
                )
            pm.save()
        
        # Verificar suma exacta
        suma = sum(
            pm.presupuesto_asignadoFSP 
            for pm in PresupuestoMensual.objects.filter(
                academic_period=self.periodo
            )
        )
        
        self.assertEqual(suma, self.periodo.presupuesto_total)

