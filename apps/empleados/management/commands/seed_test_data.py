"""
Pobla la base de datos con datos de prueba COHERENTES.

Crea aproximadamente ~900 registros (debajo de 1000):
  - 1 superusuario "admin" (si no existe)
  - 3 usuarios staff (1 Jefe RRHH + 2 Jefes de Área)
  - 6 áreas
  - 12 roles de trabajo (6 docentes + 6 no docentes, algunos "cuadro")
  - 80 empleados activos (40 docentes + 40 no docentes)
  - 1 período académico de 10 meses (curso actual)
  - 10 presupuestos mensuales (creados por signal del período)
  - ~400 sobrecargas (40 docentes × 10 meses)
  - ~400 sobresfuerzos (40 no docentes × 10 meses)

Uso:
    python manage.py seed_test_data                # incremental (no borra nada)
    python manage.py seed_test_data --reset        # borra Empleados/Areas/Roles/Períodos
                                                   # y vuelve a generar desde cero
    python manage.py seed_test_data --reset --yes  # sin pedir confirmación

Las cantidades respetan TODAS las reglas del dominio:
  - Profesor Auxiliar: actividades 11-14 = 0
  - Instructor: actividad_10 ≤ 8
  - Asistente/Instructor: actividades 11-14 ≤ 16
  - Sobresfuerzo: indicador1 ≤ 40, otros ≤ 20, TP ≤ 100
  - Sobrecargas solo en docentes, sobresfuerzos solo en no docentes
  - Presupuesto del período = FSE (nómina) × meses × 1.5 (50% margen para HSP)
"""

from __future__ import annotations

import random
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Sum

from apps.academicos.models import AcademicPeriod, PresupuestoMensual
from apps.areas.models import Area
from apps.calculo_salarial.models import Sobrecarga, Sobresfuerzo
from apps.empleados.models import Empleado, RolTrabajo


# ---------------------------------------------------------------------------
# Datos fijos (nombres, apellidos, áreas, roles)
# ---------------------------------------------------------------------------

NOMBRES_M = [
    "Carlos", "Luis", "Juan", "Pedro", "Miguel", "Jorge", "Antonio", "Ricardo",
    "Roberto", "Fernando", "Diego", "Pablo", "Andres", "Manuel", "Rafael",
    "Eduardo", "Alberto", "Daniel", "Sergio", "Hector",
]
NOMBRES_F = [
    "Maria", "Ana", "Lucia", "Carmen", "Laura", "Patricia", "Sofia", "Elena",
    "Isabel", "Rosa", "Marta", "Beatriz", "Cristina", "Silvia", "Mónica",
    "Daniela", "Valeria", "Adriana", "Paula", "Sara",
]
APELLIDOS = [
    "Garcia", "Rodriguez", "Lopez", "Martinez", "Gonzalez", "Perez", "Sanchez",
    "Ramirez", "Torres", "Flores", "Rivera", "Gomez", "Diaz", "Hernandez",
    "Jimenez", "Morales", "Cruz", "Castillo", "Ortiz", "Vargas", "Romero",
    "Suarez", "Mendoza", "Castro", "Reyes",
]

AREAS_DATA = [
    ("Matematicas", 50),
    ("Programacion", 50),
    ("Idiomas", 40),
    ("Administracion", 30),
    ("Mantenimiento", 30),
    ("Servicios Generales", 30),
]

# (nombre, tipo, salario_base, cuadro)
ROLES_DATA = [
    # Docentes
    ("Profesor Titular",     "DOCENTE",    Decimal("4800.00"), False),
    ("Profesor Auxiliar",    "DOCENTE",    Decimal("3800.00"), False),
    ("Asistente",            "DOCENTE",    Decimal("3000.00"), False),
    ("Instructor",           "DOCENTE",    Decimal("2600.00"), False),
    ("Jefe de Departamento", "DOCENTE",    Decimal("5200.00"), True),
    ("Decano",               "DOCENTE",    Decimal("6000.00"), True),
    # No docentes
    ("Secretaria",           "NO_DOCENTE", Decimal("2200.00"), False),
    ("Custodio",             "NO_DOCENTE", Decimal("1800.00"), False),
    ("Chofer",               "NO_DOCENTE", Decimal("2000.00"), False),
    ("Tecnico Informatico",  "NO_DOCENTE", Decimal("2800.00"), False),
    ("Contador",             "NO_DOCENTE", Decimal("3200.00"), False),
    ("Director Administrativo", "NO_DOCENTE", Decimal("5000.00"), True),
]


class Command(BaseCommand):
    help = "Llena la base de datos con datos de prueba coherentes (hasta ~1000 registros)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset", action="store_true",
            help="Borra empleados, áreas, roles, períodos, sobrecargas y sobresfuerzos antes de generar.",
        )
        parser.add_argument(
            "--yes", action="store_true",
            help="Confirma --reset sin preguntar.",
        )
        parser.add_argument(
            "--seed", type=int, default=42,
            help="Semilla del generador aleatorio (para reproducibilidad).",
        )
        parser.add_argument(
            "--empleados", type=int, default=80,
            help="Cantidad de empleados a crear (mitad docentes, mitad no docentes). Default 80.",
        )

    # ------------------------------------------------------------------ MAIN
    def handle(self, *args, **opts):
        random.seed(opts["seed"])

        if opts["reset"]:
            if not opts["yes"]:
                self.stdout.write(self.style.WARNING(
                    "Vas a borrar TODOS los empleados, áreas, roles, períodos, "
                    "sobrecargas y sobresfuerzos. Esta acción no se puede deshacer."
                ))
                respuesta = input("Escribe 'si' para continuar: ").strip().lower()
                if respuesta != "si":
                    self.stdout.write(self.style.ERROR("Operación cancelada."))
                    return
            self._reset_db()

        with transaction.atomic():
            self._crear_usuarios()
            areas = self._crear_areas()
            roles = self._crear_roles()
            empleados = self._crear_empleados(areas, roles, opts["empleados"])
            periodo = self._crear_periodo_academico()
            self._crear_sobrecargas_y_sobresfuerzos(empleados, periodo)

        self._resumen_final()

    # ----------------------------------------------------------------- RESET
    def _reset_db(self):
        self.stdout.write("Limpiando tablas...")
        # CASCADE se encarga de sobrecargas/sobresfuerzos/presupuestos_mensuales
        Sobrecarga.objects.all().delete()
        Sobresfuerzo.objects.all().delete()
        PresupuestoMensual.objects.all().delete()
        AcademicPeriod.objects.all().delete()
        Empleado.objects.all().delete()
        RolTrabajo.objects.all().delete()
        Area.objects.all().delete()
        # Borramos solo usuarios no-superuser para no quedarnos sin acceso al admin
        User.objects.filter(is_superuser=False).delete()
        self.stdout.write(self.style.SUCCESS("OK - tablas limpiadas."))

    # ---------------------------------------------------------------- USERS
    def _crear_usuarios(self):
        self.stdout.write("Usuarios...")

        # 1) Superusuario "admin" (si no hay ninguno)
        if not User.objects.filter(is_superuser=True).exists():
            User.objects.create_superuser(
                username="admin", email="admin@example.com", password="admin1234",
                first_name="Super", last_name="Administrador",
            )
            self.stdout.write("  + superuser admin/admin1234")

        # 2) Jefe RRHH
        if not User.objects.filter(username="rrhh").exists():
            u = User.objects.create_user(
                username="rrhh", email="rrhh@example.com", password="rrhh1234",
                first_name="Pedro", last_name="Jimenez",
            )
            u.profile.rol = "JEFE_RRHH"
            u.profile.save()
            self.stdout.write("  + rrhh/rrhh1234 (Jefe RRHH)")

        # 3) Dos Jefes de Área (no asignamos áreas todavía, se hace luego)
        for username in ("jefe1", "jefe2"):
            if not User.objects.filter(username=username).exists():
                u = User.objects.create_user(
                    username=username, email=f"{username}@example.com",
                    password=f"{username}1234",
                    first_name=username.capitalize(), last_name="Lopez",
                )
                u.profile.rol = "JEFE_AREA"
                u.profile.save()
                self.stdout.write(f"  + {username}/{username}1234 (Jefe de Área)")

    # ---------------------------------------------------------------- AREAS
    def _crear_areas(self):
        self.stdout.write("Áreas...")
        areas = []
        for nombre, max_emp in AREAS_DATA:
            area, created = Area.objects.get_or_create(
                nombre_area=nombre, defaults={"max_empleados": max_emp},
            )
            areas.append(area)
            if created:
                self.stdout.write(f"  + {nombre} (cap. {max_emp})")
        # Asignamos áreas a los Jefes de Área existentes (3 cada uno)
        jefe1 = User.objects.filter(username="jefe1").first()
        jefe2 = User.objects.filter(username="jefe2").first()
        if jefe1 and not jefe1.profile.areas_asignadas.exists():
            jefe1.profile.areas_asignadas.set(areas[:3])
        if jefe2 and not jefe2.profile.areas_asignadas.exists():
            jefe2.profile.areas_asignadas.set(areas[3:])
        return areas

    # ---------------------------------------------------------------- ROLES
    def _crear_roles(self):
        self.stdout.write("Roles de trabajo...")
        roles = []
        for nombre, tipo, salario, cuadro in ROLES_DATA:
            rol, created = RolTrabajo.objects.get_or_create(
                nombre=nombre,
                defaults={"tipo_empleado": tipo, "salario_base": salario, "cuadro": cuadro},
            )
            roles.append(rol)
            if created:
                self.stdout.write(f"  + {nombre} ({tipo}, ${salario})")
        return roles

    # ------------------------------------------------------------ EMPLEADOS
    def _crear_empleados(self, areas, roles, total):
        self.stdout.write(f"Empleados (target: {total})...")
        docentes_roles = [r for r in roles if r.tipo_empleado == "DOCENTE"]
        no_docentes_roles = [r for r in roles if r.tipo_empleado == "NO_DOCENTE"]

        existentes = Empleado.objects.count()
        n_docentes = total // 2
        n_no_docentes = total - n_docentes

        empleados_creados = []

        def _gen_id_expediente(idx):
            return f"EXP-{idx:05d}"

        next_idx = existentes + 1
        for i in range(n_docentes):
            emp = self._crear_un_empleado(
                _gen_id_expediente(next_idx + i),
                random.choice(docentes_roles), areas,
            )
            if emp:
                empleados_creados.append(emp)

        next_idx += n_docentes
        for i in range(n_no_docentes):
            emp = self._crear_un_empleado(
                _gen_id_expediente(next_idx + i),
                random.choice(no_docentes_roles), areas,
            )
            if emp:
                empleados_creados.append(emp)

        self.stdout.write(f"  + {len(empleados_creados)} empleados creados")
        # Devolvemos TODOS los empleados activos (incluidos los previos)
        return list(Empleado.objects.filter(es_activo=True).select_related("rol_trabajo"))

    def _crear_un_empleado(self, id_expediente, rol, areas):
        if Empleado.objects.filter(id_expediente=id_expediente).exists():
            return None
        es_mujer = random.random() < 0.5
        nombre = random.choice(NOMBRES_F if es_mujer else NOMBRES_M)
        apellido_1 = random.choice(APELLIDOS)
        apellido_2 = random.choice(APELLIDOS)
        emp = Empleado.objects.create(
            id_expediente=id_expediente,
            nombre=nombre,
            apellido_1=apellido_1,
            apellido_2=apellido_2,
            rol_trabajo=rol,
            es_activo=True,
        )
        # Asignamos 1 o 2 áreas
        cuantas = random.choice([1, 1, 1, 2])
        emp.area.set(random.sample(areas, min(cuantas, len(areas))))
        return emp

    # ----------------------------------------------------------- PERIODO
    def _crear_periodo_academico(self):
        self.stdout.write("Período académico...")
        hoy = date.today()

        # Curso académico de 10 meses arrancando septiembre del año actual.
        # Si septiembre ya pasó usamos el año actual; si no, usamos el año anterior.
        anio_inicio = hoy.year if hoy.month >= 9 else hoy.year - 1
        start_date = date(anio_inicio, 9, 1)
        end_date = date(anio_inicio + 1, 6, 30)
        nombre = f"Curso {anio_inicio}-{anio_inicio + 1}"

        # ¿Ya existe? lo reusamos
        existente = AcademicPeriod.objects.filter(name=nombre).first()
        if existente:
            self.stdout.write(f"  = ya existía: {nombre}")
            return existente

        # ¿Hay otro período que se solape? movemos al año siguiente
        while AcademicPeriod.objects.filter(
            start_date__lte=end_date, end_date__gte=start_date,
        ).exists():
            anio_inicio += 1
            start_date = date(anio_inicio, 9, 1)
            end_date = date(anio_inicio + 1, 6, 30)
            nombre = f"Curso {anio_inicio}-{anio_inicio + 1}"

        # Presupuesto = FSE (nómina mensual) × meses × 1.5 (50% margen para HSP/sobresfuerzo)
        # FSE = suma de salarios base de empleados activos
        suma_salarios = (
            Empleado.objects.filter(es_activo=True)
            .aggregate(t=Sum("rol_trabajo__salario_base"))["t"] or Decimal("0.00")
        )
        meses = 10
        presupuesto_total = (suma_salarios * meses * Decimal("1.5")).quantize(Decimal("0.01"))

        periodo = AcademicPeriod.objects.create(
            name=nombre,
            start_date=start_date,
            end_date=end_date,
            presupuesto_total=presupuesto_total,
            cantidad_meses_manual=meses,
        )
        self.stdout.write(
            f"  + {nombre} ({start_date} -> {end_date}) presupuesto=${presupuesto_total:,.2f}"
        )
        return periodo

    # --------------------------------------------------- SOBRECARGAS Y SOBRESFUERZOS
    def _crear_sobrecargas_y_sobresfuerzos(self, empleados, periodo):
        self.stdout.write("Sobrecargas y sobresfuerzos por mes...")

        docentes = [e for e in empleados if e.rol_trabajo.tipo_empleado == "DOCENTE"]
        no_docentes = [e for e in empleados if e.rol_trabajo.tipo_empleado == "NO_DOCENTE"]

        sobrecargas_total = 0
        sobresfuerzos_total = 0
        meses = list(PresupuestoMensual.objects.filter(academic_period=periodo).order_by("month"))

        for mensual in meses:
            for emp in docentes:
                _, created = Sobrecarga.objects.update_or_create(
                    empleado=emp, mensual=mensual,
                    defaults=self._horas_sobrecarga_por_rol(emp),
                )
                sobrecargas_total += 1 if created else 0
            for emp in no_docentes:
                _, created = Sobresfuerzo.objects.update_or_create(
                    empleado=emp, mensual=mensual,
                    defaults=self._puntos_sobresfuerzo(),
                )
                sobresfuerzos_total += 1 if created else 0

        self.stdout.write(
            f"  + {sobrecargas_total} sobrecargas, {sobresfuerzos_total} sobresfuerzos"
        )

    def _horas_sobrecarga_por_rol(self, empleado):
        """Genera horas por actividad respetando reglas del rol.

        Distribución:
          - 70 % de los empleados con sobrecarga (THP por encima del umbral)
          - 30 % sin sobrecarga (THP por debajo del umbral)
          - Profesor Auxiliar: actividades 11-14 forzadas a 0
          - Instructor: actividad_10 ≤ 8, actividades 11-14 ≤ 16
          - Asistente: actividades 11-14 ≤ 16
        """
        umbral = 57 if empleado.es_cuadro else 114
        con_sobrecarga = random.random() < 0.7
        if con_sobrecarga:
            # THP objetivo: entre umbral+5 y umbral+90 (con tope 280 ≈ 190.6 de HSP)
            thp_objetivo = umbral + random.randint(5, 90)
        else:
            # THP por debajo del umbral → HSP = 0
            thp_objetivo = max(0, umbral - random.randint(5, 30))

        rol_nombre = empleado.rol_trabajo.nombre
        # Cuáles actividades puede usar
        if rol_nombre == "Profesor Auxiliar":
            actividades_validas = list(range(1, 11))   # 1..10
            tope_act_10 = None
            tope_act_11_14 = 0  # no aplica, se excluyen
        elif rol_nombre == "Instructor":
            actividades_validas = list(range(1, 15))
            tope_act_10 = 8
            tope_act_11_14 = 16
        elif rol_nombre == "Asistente":
            actividades_validas = list(range(1, 15))
            tope_act_10 = None
            tope_act_11_14 = 16
        else:
            actividades_validas = list(range(1, 15))
            tope_act_10 = None
            tope_act_11_14 = None

        horas = {f"actividad_{i}": 0 for i in range(1, 15)}
        restante = thp_objetivo
        # Repartimos aleatoriamente entre las actividades válidas
        random.shuffle(actividades_validas)
        for i, act in enumerate(actividades_validas):
            if restante <= 0:
                break
            es_ultima = (i == len(actividades_validas) - 1)
            if es_ultima:
                aporte = restante
            else:
                # Hasta 1/3 de lo restante en cada actividad
                aporte = random.randint(0, max(1, restante // 3))
            # Aplicar topes específicos
            if act == 10 and tope_act_10 is not None:
                aporte = min(aporte, tope_act_10)
            if act in (11, 12, 13, 14) and tope_act_11_14 is not None:
                aporte = min(aporte, tope_act_11_14)
            aporte = min(aporte, restante)
            horas[f"actividad_{act}"] = aporte
            restante -= aporte
        return horas

    def _puntos_sobresfuerzo(self):
        """Genera indicadores respetando: indicador1 ≤ 40, 2-4 ≤ 20, TP ≤ 100.

        80 % de los empleados con puntos, 20 % en 0.
        """
        if random.random() < 0.2:
            return {"indicador1": 0, "indicador2": 0, "indicador3": 0, "indicador4": 0}
        # Generamos valores y si TP > 100, escalamos
        i1 = random.randint(0, 40)
        i2 = random.randint(0, 20)
        i3 = random.randint(0, 20)
        i4 = random.randint(0, 20)
        tp = i1 + i2 + i3 + i4
        if tp > 100:
            # Escalar proporcionalmente
            factor = Decimal("100") / Decimal(tp)
            i1 = int(i1 * factor)
            i2 = int(i2 * factor)
            i3 = int(i3 * factor)
            i4 = int(i4 * factor)
        return {"indicador1": i1, "indicador2": i2, "indicador3": i3, "indicador4": i4}

    # ------------------------------------------------------------- RESUMEN
    def _resumen_final(self):
        self.stdout.write(self.style.SUCCESS("\nResumen:"))
        self.stdout.write(f"  Usuarios:        {User.objects.count()}")
        self.stdout.write(f"  Áreas:           {Area.objects.count()}")
        self.stdout.write(f"  Roles:           {RolTrabajo.objects.count()}")
        self.stdout.write(f"  Empleados:       {Empleado.objects.count()}")
        self.stdout.write(f"  Períodos:        {AcademicPeriod.objects.count()}")
        self.stdout.write(f"  Pres. mensuales: {PresupuestoMensual.objects.count()}")
        self.stdout.write(f"  Sobrecargas:     {Sobrecarga.objects.count()}")
        self.stdout.write(f"  Sobresfuerzos:   {Sobresfuerzo.objects.count()}")
        total = (
            User.objects.count() + Area.objects.count() + RolTrabajo.objects.count()
            + Empleado.objects.count() + AcademicPeriod.objects.count()
            + PresupuestoMensual.objects.count() + Sobrecarga.objects.count()
            + Sobresfuerzo.objects.count()
        )
        self.stdout.write(self.style.SUCCESS(f"  TOTAL registros: {total}"))
