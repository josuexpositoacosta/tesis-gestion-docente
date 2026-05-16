# apps/academicos/models.py
from django.db import models
from django.core.exceptions import ValidationError
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from datetime import timedelta
import calendar
from django.db import transaction
from decimal import Decimal, ROUND_HALF_UP

class AcademicPeriod(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nombre del período académico")
    start_date = models.DateField(verbose_name="Fecha de inicio")
    end_date = models.DateField(verbose_name="Fecha de fin")
    presupuesto_total = models.DecimalField(
        decimal_places=2,
        max_digits=65,
        verbose_name="Presupuesto Total Anual",
        null=False,
        blank=False,
    )
    cantidad_meses_manual = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Cantidad de Meses (Manual)",
        help_text="Si se especifica, se usará este valor en lugar del cálculo automático basado en fechas. Útil para períodos de 10 meses, etc."
    )

    class Meta:
        verbose_name = "Período Académico"
        verbose_name_plural = "Períodos Académicos"

    def __str__(self):
        return self.name
    
    def clean(self):
        """Validaciones personalizadas del período"""
        super().clean()
        
        # Validar que fecha fin sea posterior a fecha inicio
        if self.start_date and self.end_date:
            if self.end_date <= self.start_date:
                raise ValidationError({
                    'end_date': 'La fecha de fin debe ser posterior a la fecha de inicio.'
                })
        
        # Validación: El período debe iniciar y terminar en el primer día de un mes
        # y el fin debe ser el último día del mes
        if self.start_date:
            if self.start_date.day != 1:
                raise ValidationError({
                    'start_date': 'La fecha de inicio debe ser el primer día del mes (ej: 01/02/2024).'
                })
        
        if self.end_date:
            # Obtener el último día del mes de la fecha fin
            if self.end_date.month == 12:
                ultimo_dia = self.end_date.replace(day=31)
            else:
                import calendar
                ultimo_dia = self.end_date.replace(
                    day=calendar.monthrange(self.end_date.year, self.end_date.month)[1]
                )
            
            if self.end_date.day != ultimo_dia.day:
                raise ValidationError({
                    'end_date': f'La fecha de fin debe ser el último día del mes (ej: {ultimo_dia.day:02d}/{self.end_date.month:02d}/{self.end_date.year}).'
                })
        
        # Validación: Nombre único
        queryset = AcademicPeriod.objects.filter(name=self.name)
        if self.pk:  # Si es una edición, excluir el registro actual
            queryset = queryset.exclude(pk=self.pk)
        
        if queryset.exists():
            raise ValidationError({
                'name': f'Ya existe un período académico con el nombre "{self.name}". El nombre debe ser único.'
            })
        
        # Validación: No solapar fechas con otros períodos
        if self.start_date and self.end_date:
            # Excluir el período actual si es una edición
            otros_periodos = AcademicPeriod.objects.all()
            if self.pk:
                otros_periodos = otros_periodos.exclude(pk=self.pk)
            
            for periodo in otros_periodos:
                # Verificar si hay solapamiento
                # Dos rangos se solapan si:
                # - El inicio del nuevo período es menor que el fin del otro AND
                # - El fin del nuevo período es mayor que el inicio del otro
                if self.start_date < periodo.end_date and self.end_date > periodo.start_date:
                    raise ValidationError({
                        'start_date': (
                            f'El nuevo período (de {self.start_date.strftime("%B %Y").capitalize()} '
                            f'a {self.end_date.strftime("%B %Y").capitalize()}) se solapa con el período existente '
                            f'"{periodo.name}" (de {periodo.start_date.strftime("%B %Y").capitalize()} '
                            f'a {periodo.end_date.strftime("%B %Y").capitalize()}). '
                            f'Los períodos académicos no pueden solaparse. Ajuste los meses.'
                        )
                    })
        
        # Validación solo al EDITAR (pk existe):
        # la suma de presupuestos mensuales asignados debe ser igual al presupuesto_total.
        # Al crear, los presupuestos aún no existen (se crean en el signal post_save).
        if self.pk and self.presupuesto_total:
            presupuestos_existentes = PresupuestoMensual.objects.filter(academic_period=self)
            if presupuestos_existentes.exists():
                suma_mensual = sum(p.presupuesto_asignadoFSP for p in presupuestos_existentes)
                if suma_mensual != self.presupuesto_total:
                    diferencia = self.presupuesto_total - suma_mensual
                    raise ValidationError({
                        'presupuesto_total': (
                            f'La suma de los presupuestos mensuales (${suma_mensual:,.2f}) no coincide '
                            f'con el presupuesto total del período (${self.presupuesto_total:,.2f}). '
                            f'Diferencia: ${diferencia:+,.2f}. '
                            f'Para modificar el presupuesto total, primero ajuste los presupuestos '
                            f'mensuales usando la función "💰 Redistribuir" o edite cada '
                            f'"Presupuesto Mensual" directamente desde el administrador.'
                        )
                    })

        # Validar que cantidad_meses_manual sea razonable
        if self.cantidad_meses_manual is not None:
            if self.cantidad_meses_manual < 1:
                raise ValidationError({
                    'cantidad_meses_manual': 'La cantidad de meses debe ser al menos 1.'
                })
            
            if self.cantidad_meses_manual > 12:
                raise ValidationError({
                    'cantidad_meses_manual': 'La cantidad de meses no puede exceder 12.'
                })
            
            # Validar que la cantidad manual sea razonable respecto a las fechas
            if self.start_date and self.end_date:
                meses_calculados = len(self.get_meses_en_periodo())
                diferencia = abs(meses_calculados - self.cantidad_meses_manual)
                
                # Permitir una diferencia de hasta 2 meses
                if diferencia > 2:
                    raise ValidationError({
                        'cantidad_meses_manual': 
                            f'La cantidad manual ({self.cantidad_meses_manual}) difiere demasiado '
                            f'de los meses entre fechas ({meses_calculados}). Diferencia máxima permitida: 2 meses.'
                    })

    def get_meses_en_periodo(self):
        """Retorna la lista de meses dentro del período académico"""
        meses = []
        current = self.start_date.replace(day=1)
        end = self.end_date.replace(day=1)
        
        while current <= end:
            meses.append(current)
            # Avanzar al siguiente mes
            if current.month == 12:
                current = current.replace(year=current.year + 1, month=1)
            else:
                current = current.replace(month=current.month + 1)
        return meses

    def cantidad_meses(self):
        """
        Retorna la cantidad de meses en el período académico.
        
        Si se especificó cantidad_meses_manual, usa ese valor.
        Sino, calcula automáticamente basándose en las fechas.
        """
        if self.cantidad_meses_manual is not None:
            return self.cantidad_meses_manual
        return len(self.get_meses_en_periodo())

    def save(self, *args, **kwargs):
        # Ejecutar validaciones completas.
        # En edición: verifica que la suma de presupuestos mensuales == presupuesto_total.
        self.full_clean()

        # Guardar el período.
        # Los presupuestos mensuales se crean via signal post_save SOLO al crear (created=True).
        # Al editar un período NO se modifican automáticamente los presupuestos mensuales.
        super().save(*args, **kwargs)

    @staticmethod
    def _calcular_fse_inicial():
        """Suma de salarios base de todos los empleados activos.

        Se usa como valor inicial de presupuesto_ejecutadoFSE en cada mes
        al crear un período, representando el coste fijo de nómina.
        """
        from django.db.models import Sum
        from apps.empleados.models import Empleado
        agg = Empleado.objects.filter(es_activo=True).aggregate(
            total=Sum('rol_trabajo__salario_base')
        )
        total = agg['total'] or Decimal('0.00')
        return total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def crear_presupuestos_mensuales(self):
        """
        Crea los presupuestos mensuales para el período.

        Si cantidad_meses_manual está especificado, crea exactamente esa cantidad
        de presupuestos mensuales consecutivos desde la fecha de inicio.

        Sino, usa todos los meses entre fecha inicio y fecha fin.
        """
        # Determinar cuántos meses crear
        cantidad = self.cantidad_meses()

        # Generar lista de meses
        if self.cantidad_meses_manual is not None:
            # Modo manual: crear N meses consecutivos desde fecha inicio
            meses = []
            current = self.start_date.replace(day=1)
            for _ in range(cantidad):
                meses.append(current)
                # Avanzar al siguiente mes
                if current.month == 12:
                    current = current.replace(year=current.year + 1, month=1)
                else:
                    current = current.replace(month=current.month + 1)
        else:
            # Modo automático: todos los meses entre fechas
            meses = self.get_meses_en_periodo()

        # Calcular el presupuesto por mes redondeado a 2 decimales
        presupuesto_por_mes = (self.presupuesto_total / Decimal(cantidad)).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )

        # Ajustar el último mes para que la suma total sea exacta
        presupuestos = [presupuesto_por_mes] * cantidad
        total_calculado = sum(presupuestos)

        # Si hay diferencia por redondeo, ajustar el último mes
        if total_calculado != self.presupuesto_total:
            diferencia = self.presupuesto_total - total_calculado
            presupuestos[-1] = presupuestos[-1] + diferencia

        # FSE inicial = suma de salarios base de empleados activos.
        # Si no hay empleados, queda en 0 (comportamiento original).
        fse_inicial = self._calcular_fse_inicial()

        # Salvaguarda: bulk_create salta save() y por tanto la validación
        # FSE <= FSP. Verificamos aquí antes de insertar para no dejar
        # registros incoherentes en la BD.
        if fse_inicial > min(presupuestos):
            raise ValidationError({
                'presupuesto_total': (
                    f'El presupuesto total (${self.presupuesto_total:,.2f}) es insuficiente '
                    f'para cubrir la nómina mensual (${fse_inicial:,.2f}/mes en salarios base). '
                    f'Con la distribución actual cada mes recibe ${min(presupuestos):,.2f}, '
                    f'menos que el coste de nómina. Aumenta el presupuesto total o reduce la '
                    f'cantidad de meses.'
                )
            })

        # Crear todos los presupuestos mensuales de una vez (bulk para eficiencia).
        # ignore_conflicts=True es seguro: la constraint unique_presupuesto_por_mes
        # impide duplicados si por alguna razón se llamara dos veces.
        nuevos = [
            PresupuestoMensual(
                academic_period=self,
                month=mes,
                presupuesto_asignadoFSP=presupuestos[i],
                presupuesto_ejecutadoFSE=fse_inicial,
            )
            for i, mes in enumerate(meses)
        ]
        PresupuestoMensual.objects.bulk_create(nuevos, ignore_conflicts=True)


class PresupuestoMensual(models.Model):
    academic_period = models.ForeignKey(
        AcademicPeriod,
        on_delete=models.CASCADE,
        related_name="presupuestos_mensuales",
        verbose_name="Período Académico",
    )
    month = models.DateField(verbose_name="Mes")
    presupuesto_ejecutadoFSE = models.DecimalField(
        default=0,
        decimal_places=2,
        max_digits=65,
        verbose_name="Presupuesto Ejecutado(FSE)",
    )
    presupuesto_asignadoFSP = models.DecimalField(
        decimal_places=2,
        max_digits=65,
        verbose_name="Presupuesto Asignado(FSP)",
    )

    class Meta:
        verbose_name = "Presupuesto Mensual"
        verbose_name_plural = "Presupuestos Mensuales"
        constraints = [
            models.UniqueConstraint(
                fields=['academic_period', 'month'],
                name='unique_presupuesto_por_mes'
            )
        ]

    def __str__(self):
        return f"{self.mes_en_letras()} - {self.academic_period.name}"

    def mes_en_letras(self):
        """Retorna el mes en formato de letras (ej: 'Enero 2024')"""
        meses = {
            1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
            5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
            9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
        }
        mes = meses[self.month.month]
        año = self.month.year
        return f"{mes} {año}"

    @property
    def presupuesto_disponible(self):
        """
        Calcula el presupuesto disponible para el mes.
        
        Fórmula: Presupuesto Disponible = Asignado - Ejecutado
        
        Ejemplo:
        - Si asignado = $10,000 y ejecutado = $6,000
        - Entonces disponible = $4,000
        
        Returns:
            Decimal: Presupuesto disponible con 2 decimales
        """
        resultado = self.presupuesto_asignadoFSP - self.presupuesto_ejecutadoFSE
        return resultado.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def clean(self):
        """Validaciones personalizadas"""
        super().clean()
        
        # Validar que el mes esté dentro del período académico
        if self.month and self.academic_period:
            mes_primer_dia = self.month.replace(day=1)
            periodo_start = self.academic_period.start_date.replace(day=1)
            periodo_end = self.academic_period.end_date.replace(day=1)
            
            if not (periodo_start <= mes_primer_dia <= periodo_end):
                raise ValidationError({
                    'month': f"El mes debe estar dentro del período académico ({self.academic_period.start_date} - {self.academic_period.end_date})"
                })

        # Validar que no haya más de un presupuesto por mes en el mismo período
        if self.pk is None:  # Solo para nuevas instancias
            existe = PresupuestoMensual.objects.filter(
                academic_period=self.academic_period,
                month__year=self.month.year,
                month__month=self.month.month
            ).exists()
            if existe:
                raise ValidationError({
                    'month': "Ya existe un presupuesto para este mes en el período académico seleccionado"
                })

        # Validar que la suma de presupuesto ejecutado y asignado no supere el total
        self.validar_presupuesto_total()

    def validar_presupuesto_total(self):
        """Valida que la suma de todos los presupuestos no exceda el total del período"""
        if not self.academic_period or not self.pk:
            return

        # Calcular la suma actual de presupuesto ejecutado para todos los meses
        presupuestos_mensuales = PresupuestoMensual.objects.filter(
            academic_period=self.academic_period
        ).exclude(pk=self.pk)  # Excluir la instancia actual
        
        # Sumar el presupuesto ejecutado de todos los meses existentes + el actual
        total_ejecutado = Decimal('0.00')
        for p in presupuestos_mensuales:
            total_ejecutado += p.presupuesto_ejecutadoFSE
        total_ejecutado += self.presupuesto_ejecutadoFSE

        if total_ejecutado > self.academic_period.presupuesto_total:
            raise ValidationError({
                'presupuesto_ejecutadoFSE': 
                    f"El presupuesto ejecutado total ({total_ejecutado}) excede "
                    f"el presupuesto total del período ({self.academic_period.presupuesto_total})"
            })

    def save(self, *args, **kwargs):
        # Validar antes de guardar
        self.full_clean()
        
        # Asegurar que el mes siempre sea el primer día del mes
        if self.month:
            self.month = self.month.replace(day=1)
        
        # Asegurar que los valores decimales tengan exactamente 2 decimales
        self.presupuesto_ejecutadoFSE = self.presupuesto_ejecutadoFSE.quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )
        self.presupuesto_asignadoFSP = self.presupuesto_asignadoFSP.quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )
        
        # Validar que el presupuesto ejecutado no exceda el asignado
        if self.presupuesto_ejecutadoFSE > self.presupuesto_asignadoFSP:
            raise ValidationError({
                'presupuesto_ejecutadoFSE': 
                    f"El presupuesto ejecutado (${self.presupuesto_ejecutadoFSE}) no puede exceder "
                    f"el asignado (${self.presupuesto_asignadoFSP})"
            })
        
        super().save(*args, **kwargs)

# Signal para crear presupuestos mensuales automáticamente al crear un AcademicPeriod
@receiver(post_save, sender=AcademicPeriod)
def crear_presupuestos_mensuales_signal(sender, instance, created, **kwargs):
    if created:
        instance.crear_presupuestos_mensuales()