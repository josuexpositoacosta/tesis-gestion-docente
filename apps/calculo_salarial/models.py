# apps/sobrecargas/models.py
from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Sum
from apps.areas.models import Area
from apps.empleados.models import Empleado
from django.contrib import admin
from apps.academicos.models import PresupuestoMensual
from decimal import Decimal
import pandas as pd
from io import BytesIO
from django.http import HttpResponse
import os

class Sobresfuerzo(models.Model):
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.CASCADE,
        related_name="sobresfuerzos",
        verbose_name="Empleado",
    )
    indicador1 = models.PositiveIntegerField(default=0, verbose_name="Indicador 1")
    indicador2 = models.PositiveIntegerField(default=0, verbose_name="Indicador 2")
    indicador3 = models.PositiveIntegerField(default=0, verbose_name="Indicador 3")
    indicador4 = models.PositiveIntegerField(default=0, verbose_name="Indicador 4")

    mensual = models.ForeignKey(
        PresupuestoMensual,
        on_delete=models.CASCADE,
        related_name="sobresfuerzos",
        verbose_name="Presupuesto Mensual"
    )

    class Meta:
        # Un empleado solo puede tener UN sobresfuerzo por mes (par único).
        unique_together = (('empleado', 'mensual'),)

    def __str__(self):
        return f"Sobresfuerzo de {self.empleado.nombre_completo()} - {self.mensual.month.strftime('%B %Y')}"

    @property
    def indicadores(self):
        """Retorna una lista con todos los indicadores"""
        return [self.indicador1, self.indicador2, self.indicador3, self.indicador4]

    @property
    def tp(self):
        """TP: Total de puntos - suma de todos los indicadores"""
        return sum(self.indicadores)

    @property
    def sb(self):
        """SB: Salario básico del empleado"""
        return self.empleado.rol_trabajo.salario_base

    @property
    def c_maxima(self):
        """C Máxima: Cuantía máxima = (SB * TP) / 100"""
        return (self.sb * Decimal(str(self.tp))) / Decimal('100')

    @classmethod
    def calcular_pa(cls, presupuesto_mensual):
        """PA: Porcentaje a aplicar"""
        # FNE = Fondo de salario no ejecutado * 0.74 (74% para sobresfuerzo)
        fne = presupuesto_mensual.presupuesto_asignadoFSP * Decimal('0.74')
        
        # Sumatoria de todas las C Máxima para este mes
        sobresfuerzos = cls.objects.filter(mensual=presupuesto_mensual)
        suma_c_maxima = sum(sobresfuerzo.c_maxima for sobresfuerzo in sobresfuerzos)
        
        if suma_c_maxima == 0:
            return Decimal('0')
        
        # PA = FNE / (sumatoria de C Máxima)
        return fne / suma_c_maxima

    @property
    def ca(self):
        """CA: Cuantía ajustada = C Máxima * PA"""
        pa = self.calcular_pa(self.mensual)
        return self.c_maxima * pa

    @property
    def pa(self):
        """PA: Porcentaje a aplicar para este sobresfuerzo"""
        return self.calcular_pa(self.mensual)

    @property
    def fne(self):
        """FNE: Fondo no ejecutado (74% del FSP)"""
        return self.mensual.presupuesto_asignadoFSP * Decimal('0.74')

    # --- Fórmulas detalladas (para mostrar paso a paso en el template) ---

    @property
    def tp_formula(self):
        i1, i2, i3, i4 = self.indicador1, self.indicador2, self.indicador3, self.indicador4
        total = self.tp
        return f"Indicador 1 ({i1}) + Indicador 2 ({i2}) + Indicador 3 ({i3}) + Indicador 4 ({i4}) = {total} pts"

    @property
    def sb_formula(self):
        return f"Salario base del rol de {self.empleado.rol_trabajo.nombre}: ${self.sb:,.2f}"

    @property
    def c_maxima_formula(self):
        return (
            f"C Máxima = SB (${self.sb:,.2f}) × TP ({self.tp}) ÷ 100 "
            f"= ${self.c_maxima:,.2f}"
        )

    @property
    def pa_formula(self):
        fsp = self.mensual.presupuesto_asignadoFSP
        fne = fsp * Decimal('0.74')
        sobresfuerzos = Sobresfuerzo.objects.filter(mensual=self.mensual)
        suma_c_maxima = sum(s.c_maxima for s in sobresfuerzos)
        if suma_c_maxima == 0:
            pa_val = Decimal('0')
        else:
            pa_val = fne / suma_c_maxima
        return (
            f"FNE = FSP (${fsp:,.2f}) × 0.74 = ${fne:,.2f}  /  "
            f"Σ C Máxima del mes (${suma_c_maxima:,.2f}) = PA ({pa_val * 100:.2f}%)"
        )

    @property
    def ca_formula(self):
        pa = self.calcular_pa(self.mensual)
        return (
            f"CA = C Máxima (${self.c_maxima:,.2f}) × PA ({pa * 100:.2f}%) "
            f"= ${self.ca:,.2f}"
        )

    # Métodos para mostrar en el admin
    def tp_display(self):
        return f"{self.tp} pts"
    tp_display.short_description = "TP (Total Puntos)"

    def sb_display(self):
        return f"${self.sb:,.2f}"
    sb_display.short_description = "SB (Salario Base)"

    def c_maxima_display(self):
        return f"${self.c_maxima:,.2f}"
    c_maxima_display.short_description = "C Máxima"

    def pa_display(self):
        pa = self.calcular_pa(self.mensual)
        return f"{pa * 100:.2f}%"
    pa_display.short_description = "PA (%)"

    def ca_display(self):
        return f"${self.ca:,.2f}"
    ca_display.short_description = "CA (Cuantía Ajustada)"

    def clean(self):
        super().clean()
        # Regla de negocio: el Sobresfuerzo es SOLO para empleados NO docentes.
        if self.empleado_id and self.empleado.rol_trabajo.tipo_empleado != 'NO_DOCENTE':
            raise ValidationError(
                f'El sobresfuerzo solo se puede registrar para empleados no docentes. '
                f'{self.empleado.nombre_completo()} es {self.empleado.rol_trabajo.get_tipo_empleado_display()}. '
                f'Usa "Sobrecarga" para docentes.'
            )

        # Validaciones existentes
        if any([
            self.indicador1 > 40,
            self.indicador2 > 20,
            self.indicador3 > 20,
            self.indicador4 > 20,
        ]):
            raise ValidationError(
                "El indicador 1 no puede exceder de 40 y los demás indicadores de 20."
            )

        # Validación: TP no puede exceder 100 puntos (máximo teórico)
        if self.tp > 100:
            raise ValidationError(
                f"El total de puntos (TP) no puede exceder 100 puntos. Actual: {self.tp} puntos"
            )

    # MÉTODOS PARA REPORTES CON PANDAS
    @classmethod
    def generar_reporte_excel(cls, presupuesto_mensual=None):
        """Genera un reporte en Excel de todos los sobresfuerzos"""
        queryset = cls.objects.all()
        if presupuesto_mensual:
            queryset = queryset.filter(mensual=presupuesto_mensual)
        
        # Prefetch related para optimizar consultas
        queryset = queryset.select_related('empleado', 'empleado__rol_trabajo', 'mensual')
        
        data = []
        for sobresfuerzo in queryset:
            data.append({
                'Empleado': sobresfuerzo.empleado.nombre_completo(),
                'ID Expediente': sobresfuerzo.empleado.id_expediente,
                'Rol': sobresfuerzo.empleado.rol_trabajo.nombre,
                'Mes': sobresfuerzo.mensual.month.strftime('%B %Y'),
                'Indicador 1': sobresfuerzo.indicador1,
                'Indicador 2': sobresfuerzo.indicador2,
                'Indicador 3': sobresfuerzo.indicador3,
                'Indicador 4': sobresfuerzo.indicador4,
                'TP (Total Puntos)': sobresfuerzo.tp,
                'SB (Salario Base)': float(sobresfuerzo.sb),
                'C Máxima': float(sobresfuerzo.c_maxima),
                'CA (Cuantía Ajustada)': float(sobresfuerzo.ca),
                'Es Cuadro': 'Sí' if sobresfuerzo.empleado.es_cuadro else 'No'
            })
        
        df = pd.DataFrame(data)
        
        # Crear el archivo Excel en memoria
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Sobresfuerzos', index=False)
            
            # Agregar resumen
            if not df.empty:
                resumen_data = {
                    'Métrica': ['Total Empleados', 'Total Puntos Promedio', 'Total CA', 'Presupuesto Utilizado'],
                    'Valor': [
                        len(df),
                        df['TP (Total Puntos)'].mean(),
                        df['CA (Cuantía Ajustada)'].sum(),
                        f"${df['CA (Cuantía Ajustada)'].sum():,.2f}"
                    ]
                }
                resumen_df = pd.DataFrame(resumen_data)
                resumen_df.to_excel(writer, sheet_name='Resumen', index=False)
        
        output.seek(0)
        return output

    @classmethod
    def generar_reporte_detallado(cls, presupuesto_mensual):
        """Genera un reporte detallado para un mes específico"""
        sobresfuerzos = cls.objects.filter(mensual=presupuesto_mensual).select_related(
            'empleado', 'empleado__rol_trabajo'
        )
        
        data = []
        total_ca = Decimal('0')
        
        for sobresfuerzo in sobresfuerzos:
            total_ca += sobresfuerzo.ca
            data.append({
                'empleado': sobresfuerzo.empleado.nombre_completo(),
                'rol': sobresfuerzo.empleado.rol_trabajo.nombre,
                'indicadores': sobresfuerzo.indicadores,
                'tp': sobresfuerzo.tp,
                'sb': sobresfuerzo.sb,
                'c_maxima': sobresfuerzo.c_maxima,
                'ca': sobresfuerzo.ca,
                'es_cuadro': sobresfuerzo.empleado.es_cuadro
            })
        
        # Calcular PA para el resumen
        pa = cls.calcular_pa(presupuesto_mensual)
        fne = presupuesto_mensual.presupuesto_asignadoFSP * Decimal('0.74')
        
        reporte = {
            'mes': presupuesto_mensual.mes_en_letras(),
            'presupuesto_total': presupuesto_mensual.presupuesto_asignadoFSP,
            'fne_74porciento': fne,
            'pa_porcentaje': pa * 100,
            'total_empleados': len(sobresfuerzos),
            'total_ca': total_ca,
            'sobresfuerzos': data
        }
        
        return reporte

    @classmethod
    def importar_desde_excel(cls, archivo_excel, presupuesto_mensual):
        """Importa datos de sobresfuerzo desde un archivo Excel"""
        try:
            df = pd.read_excel(archivo_excel)
            registros_creados = 0
            errores = []
            
            for index, row in df.iterrows():
                try:
                    # Buscar empleado por ID de expediente
                    empleado = Empleado.objects.get(id_expediente=row['id_expediente'])
                    
                    # Crear o actualizar sobresfuerzo
                    sobresfuerzo, created = cls.objects.get_or_create(
                        empleado=empleado,
                        mensual=presupuesto_mensual,
                        defaults={
                            'indicador1': row.get('indicador1', 0),
                            'indicador2': row.get('indicador2', 0),
                            'indicador3': row.get('indicador3', 0),
                            'indicador4': row.get('indicador4', 0),
                        }
                    )
                    
                    if not created:
                        # Actualizar existente
                        sobresfuerzo.indicador1 = row.get('indicador1', 0)
                        sobresfuerzo.indicador2 = row.get('indicador2', 0)
                        sobresfuerzo.indicador3 = row.get('indicador3', 0)
                        sobresfuerzo.indicador4 = row.get('indicador4', 0)
                        sobresfuerzo.save()
                    
                    registros_creados += 1
                    
                except Empleado.DoesNotExist:
                    errores.append(f"Empleado con expediente {row['id_expediente']} no encontrado")
                except Exception as e:
                    errores.append(f"Error en fila {index + 2}: {str(e)}")
            
            return {
                'registros_creados': registros_creados,
                'errores': errores,
                'total_filas': len(df)
            }
            
        except Exception as e:
            return {'error': f"Error al procesar archivo: {str(e)}"}

    class Meta:
        verbose_name = "Sobresfuerzo"
        verbose_name_plural = "Sobresfuerzos"
        
class Sobrecarga(models.Model):
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.CASCADE,
        related_name="sobrecargas",
        verbose_name="Empleado",
    )
    actividad_1 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 1"
    )
    actividad_2 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 2"
    )
    actividad_3 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 3"
    )
    actividad_4 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 4"
    )
    actividad_5 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 5"
    )
    actividad_6 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 6"
    )
    actividad_7 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 7"
    )
    actividad_8 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 8"
    )
    actividad_9 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 9"
    )
    actividad_10 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 10"
    )
    actividad_11 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 11"
    )
    actividad_12 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 12"
    )
    actividad_13 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 13"
    )
    actividad_14 = models.PositiveIntegerField(
        default=0, verbose_name="Horas Actividad 14"
    )
    mensual = models.ForeignKey(
        PresupuestoMensual,
        on_delete=models.CASCADE,
        related_name="sobrecargas",
        verbose_name="Presupuesto Mensual"
    )

    class Meta:
        # Un empleado solo puede tener UNA sobrecarga por mes (par único).
        unique_together = (('empleado', 'mensual'),)

    def __str__(self):
        return f"Sobrecarga de {self.empleado.nombre_completo()} - {self.mensual.month.strftime('%B %Y')}"

    @property
    def actividades(self):
        """Retorna una lista con todas las actividades"""
        return [
            self.actividad_1, self.actividad_2, self.actividad_3, self.actividad_4,
            self.actividad_5, self.actividad_6, self.actividad_7, self.actividad_8,
            self.actividad_9, self.actividad_10, self.actividad_11, self.actividad_12,
            self.actividad_13, self.actividad_14
        ]

    @property
    def thp(self):
        """THP: Total de horas trabajadas por profesor (suma de todas las actividades)"""
        return sum(self.actividades)

    @property
    def hsp(self):
        """HSP: Horas de sobrecarga de cada profesor"""
        if self.empleado.es_cuadro:
            # Si es cuadro: HSP = (THP - 57h/mes) <= 190.6h/mes
            hsp_calculado = self.thp - 57
        else:
            # Si no es cuadro: HSP = (THP - 114h/mes) <= 190.6h/mes
            hsp_calculado = self.thp - 114
        
        # Si es negativo, HSP = 0
        hsp = max(hsp_calculado, 0)
        # Límite máximo: 190.6 horas
        # Esto asegura que si alguien tiene más de 190.6 horas de 
        #sobrecarga, se le calcula solo el máximo permitido.
        return min(hsp, Decimal('190.6'))

    @property
    def thc(self):
        """THC: Tarifa horaria por categoría"""
        # THC = (salario base / 24) / 8
        salario_base = self.empleado.rol_trabajo.salario_base
        return (salario_base / Decimal('24')) / Decimal('8')

    @classmethod
    def calcular_pfsn(cls, presupuesto_mensual):
        """PFSN: Porciento del fondo de salario necesario"""
        # PFSN = FSNE / FSN
        # FSNE: Fondo de salario no ejecutado (PresupuestoMensual.presupuesto_asignadoFSP)
        # FSN: Fondo de salario necesario
        fsne = presupuesto_mensual.presupuesto_asignadoFSP
        fsn = cls.calcular_fsn(presupuesto_mensual)
        
        if fsn == 0:
            return Decimal('0')
        return fsne / fsn

    @classmethod
    def calcular_fsn(cls, presupuesto_mensual):
        """FSN: Fondo de salario necesario"""
        # FSN = (sumatoria de HSPC) * THC
        # HSPC: Horas de sobrecarga de cada profesor por categoría (sumatoria de todos los HSP)
        sobrecargas = cls.objects.filter(mensual=presupuesto_mensual)
        fsn_total = Decimal('0')
        
        for sobrecarga in sobrecargas:
            hspc = sobrecarga.hsp
            thc = sobrecarga.thc
            fsn_total += hspc * thc
            
        return fsn_total

    @property
    def csc(self):
        """CSC: Coeficiente por sobrecarga por categoría"""
        # CSC = (PFSN * THC) < THC
        pfsn = self.calcular_pfsn(self.mensual)
        csc_calculado = pfsn * self.thc
        
        # Si CSC es mayor que THC, se limita a THC
        return min(csc_calculado, self.thc)

    @property
    def tpp(self):
        """TPP: Total a pagar a cada profesor"""
        # TPP = CSC * HSP
        return self.csc * Decimal(str(self.hsp))

    # Métodos para mostrar en el admin
    def thp_display(self):
        return f"{self.thp} h"
    thp_display.short_description = "THP (Total Horas)"

    def hsp_display(self):
        return f"{self.hsp} h"
    hsp_display.short_description = "HSP (Horas Sobrecarga)"

    def thc_display(self):
        return f"${self.thc:.2f}"
    thc_display.short_description = "THC (Tarifa Horaria)"

    def csc_display(self):
        return f"${self.csc:.2f}"
    csc_display.short_description = "CSC (Coeficiente)"

    def tpp_display(self):
        return f"${self.tpp:.2f}"
    tpp_display.short_description = "TPP (Total a Pagar)"

    # ============================================================
    # Helpers de fórmula: devuelven strings con la fórmula sustituida
    # con los valores reales. Usados por la Calculadora del Mes para
    # mostrar al usuario CÓMO se llegó al valor (transparencia).
    # ============================================================

    def thp_formula(self):
        partes = " + ".join(str(a) for a in self.actividades)
        return f"{partes} = {self.thp}"

    def hsp_formula(self):
        base = 57 if self.empleado.es_cuadro else 114
        tipo = "cuadro" if self.empleado.es_cuadro else "no cuadro"
        return (
            f"min(max(0, THP − {base}), 190.6) = "
            f"min(max(0, {self.thp} − {base}), 190.6) = {self.hsp} ({tipo})"
        )

    def thc_formula(self):
        sb = self.empleado.rol_trabajo.salario_base
        return f"salario_base ÷ 24 ÷ 8 = {sb} ÷ 24 ÷ 8 = ${self.thc:.2f}"

    def csc_formula(self):
        pfsn = self.calcular_pfsn(self.mensual)
        return (
            f"min(PFSN × THC, THC) = "
            f"min({pfsn:.4f} × {self.thc:.2f}, {self.thc:.2f}) = ${self.csc:.2f}"
        )

    def tpp_formula(self):
        return f"CSC × HSP = ${self.csc:.2f} × {self.hsp} = ${self.tpp:.2f}"

    def clean(self):
        super().clean()
        # Regla de negocio: la Sobrecarga es SOLO para empleados docentes.
        if self.empleado_id and self.empleado.rol_trabajo.tipo_empleado != 'DOCENTE':
            raise ValidationError(
                f'La sobrecarga solo se puede registrar para empleados docentes. '
                f'{self.empleado.nombre_completo()} es {self.empleado.rol_trabajo.get_tipo_empleado_display()}. '
                f'Usa "Sobresfuerzo" para no docentes.'
            )

        # Validaciones existentes
        if self.empleado.rol_trabajo.nombre == "Profesor Auxiliar":
            if any([
                self.actividad_11 > 0,
                self.actividad_12 > 0,
                self.actividad_13 > 0,
                self.actividad_14 > 0,
            ]):
                raise ValidationError(
                    "Los profesores auxiliares no pueden tener horas en las actividades 11 a 14."
                )

        elif self.empleado.rol_trabajo.nombre == "Instructor":
            if self.actividad_10 > 8:
                raise ValidationError(
                    "Los instructores solo pueden tener hasta 8 horas en la actividad 10."
                )

        elif self.empleado.rol_trabajo.nombre in ["Asistente", "Instructor"]:
            if any([
                self.actividad_11 > 16,
                self.actividad_12 > 16,
                self.actividad_13 > 16,
                self.actividad_14 > 16,
            ]):
                raise ValidationError(
                    "Asistentes e instructores solo pueden tener hasta 16 horas en las actividades 11 a 14."
                )

        # Nota: HSP ya está topado en min(hsp, Decimal('190.6')) por la property,
        # así que nunca puede ser > 190.6. La validación anterior comparaba
        # Decimal con float (190.6 en float es 190.59999...), lo que causaba
        # falsos positivos. La eliminamos porque es redundante con el cap del
        # property.

    class Meta:
        verbose_name = "Sobrecarga"
        verbose_name_plural = "Sobrecargas"        