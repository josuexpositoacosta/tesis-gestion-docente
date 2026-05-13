from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.generic import View, ListView, TemplateView
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from decimal import Decimal
from .models import AcademicPeriod, PresupuestoMensual
from apps.users.decorators import requiere_jefe_rrhh
from django.utils.decorators import method_decorator
from apps.seguimiento.models import ActionLog
import pandas as pd
from datetime import datetime


@method_decorator(requiere_jefe_rrhh, name='dispatch')
class RedistribuirPresupuestoView(View):
    """
    Vista para redistribuir el presupuesto entre los meses de un período académico.
    
    Permite a JEFE_RRHH editar manualmente la distribución presupuestaria,
    con validación estricta de que la suma total sea exacta al presupuesto total.
    
    Requisito del cliente (Audio 3, 5):
    - Editar presupuestos mensuales (mover dinero de un mes a otro)
    - Validar que no haya "dinero en el aire"
    - Solo accesible para JEFE_RRHH
    """
    
    template_name = 'academicos/redistribuir_presupuesto.html'
    
    def get(self, request, pk):
        """Muestra el formulario de redistribución"""
        periodo = get_object_or_404(AcademicPeriod, pk=pk)
        presupuestos = PresupuestoMensual.objects.filter(
            academic_period=periodo
        ).order_by('month')
        
        context = {
            'periodo': periodo,
            'presupuestos': presupuestos,
            'presupuesto_total': periodo.presupuesto_total,
        }
        return render(request, self.template_name, context)
    
    def post(self, request, pk):
        """Procesa la redistribución del presupuesto"""
        periodo = get_object_or_404(AcademicPeriod, pk=pk)
        presupuestos = PresupuestoMensual.objects.filter(
            academic_period=periodo
        ).order_by('month')
        
        # Recolectar valores del formulario
        nuevos_valores = {}
        errores = []
        
        for pm in presupuestos:
            campo = f'presupuesto_{pm.id}'
            valor_str = request.POST.get(campo, '').strip()
            
            if not valor_str:
                errores.append(f'Falta el presupuesto para {pm.month.strftime("%B %Y")}')
                continue
            
            try:
                valor = Decimal(valor_str)
                if valor < 0:
                    errores.append(
                        f'{pm.month.strftime("%B %Y")}: el presupuesto no puede ser negativo'
                    )
                    continue
                nuevos_valores[pm.id] = valor
            except Exception as e:
                errores.append(
                    f'{pm.month.strftime("%B %Y")}: valor inválido "{valor_str}"'
                )
        
        # Validar que todos los presupuestos tengan valor
        if len(nuevos_valores) != presupuestos.count():
            messages.error(request, 'Faltan valores en el formulario.')
            return redirect('academicos:redistribuir_presupuesto', pk=pk)
        
        # Validación CRÍTICA: Σ(presupuestos) = presupuesto_total
        suma_total = sum(nuevos_valores.values())
        
        if suma_total != periodo.presupuesto_total:
            diferencia = suma_total - periodo.presupuesto_total
            messages.error(
                request,
                f'⚠️ VALIDACIÓN FALLÓ: La suma de los presupuestos mensuales (${suma_total}) '
                f'NO coincide con el presupuesto total del período (${periodo.presupuesto_total}). '
                f'Diferencia: ${diferencia}. '
                f'No se permite "dinero en el aire" según requisitos del cliente.'
            )
            return redirect('academicos:redistribuir_presupuesto', pk=pk)
        
        # Si hay errores, mostrarlos
        if errores:
            for error in errores:
                messages.error(request, error)
            return redirect('academicos:redistribuir_presupuesto', pk=pk)
        
        # Guardar cambios con transacción atómica (todo o nada)
        try:
            with transaction.atomic():
                # Registrar cambios para el log
                cambios = []
                
                for pm_id, nuevo_valor in nuevos_valores.items():
                    pm = PresupuestoMensual.objects.get(id=pm_id)
                    valor_anterior = pm.presupuesto_asignadoFSP
                    diferencia = nuevo_valor - valor_anterior
                    
                    # Registrar cambio si es diferente
                    if diferencia != 0:
                        cambios.append({
                            'mes': pm.month.strftime('%B %Y'),
                            'antes': str(valor_anterior),
                            'despues': str(nuevo_valor),
                            'diferencia': str(diferencia)
                        })
                    
                    # Guardar nuevo valor
                    pm.presupuesto_asignadoFSP = nuevo_valor
                    pm.save()
                
                # Registrar en log de auditoría
                if cambios:
                    ActionLog.log_redistribucion(
                        user=request.user,
                        periodo=periodo,
                        cambios=cambios
                    )
                
                messages.success(
                    request,
                    f'✅ Presupuesto redistribuido exitosamente. '
                    f'Total verificado: ${suma_total}. '
                    f'Se modificaron {len(cambios)} meses.'
                )
                
        except Exception as e:
            messages.error(
                request,
                f'Error al guardar los cambios: {str(e)}'
            )
            return redirect('academicos:redistribuir_presupuesto', pk=pk)
        
        return redirect('admin:academicos_academicperiod_change', pk)


@method_decorator(requiere_jefe_rrhh, name='dispatch')
class HistorialRedistribucionView(ListView):
    """
    Vista para mostrar el historial de redistribuciones de un período académico.
    
    Muestra todos los logs de redistribución con detalles de cambios.
    """
    
    model = ActionLog
    template_name = 'academicos/historial_redistribucion.html'
    context_object_name = 'logs'
    paginate_by = 10
    
    def get_queryset(self):
        """Obtener solo logs de redistribución del período especificado"""
        periodo_id = self.kwargs.get('pk')
        return ActionLog.objects.filter(
            action_type='REDISTRIBUCION',
            model_name='AcademicPeriod',
            object_id=periodo_id
        ).select_related('user').order_by('-timestamp')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        periodo_id = self.kwargs.get('pk')
        context['periodo'] = get_object_or_404(AcademicPeriod, pk=periodo_id)
        return context


@requiere_jefe_rrhh
def export_redistribucion_excel(request, pk):
    """
    Exporta la distribución presupuestal actual y el historial a Excel.
    
    Genera un archivo Excel con 2 hojas:
    - Distribución Actual: Presupuestos actuales de cada mes
    - Historial: Todos los cambios realizados
    """
    periodo = get_object_or_404(AcademicPeriod, pk=pk)
    
    # Crear archivo Excel en memoria
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f"Redistribucion_{periodo.name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Crear DataFrames
    
    # Hoja 1: Distribución Actual
    presupuestos = PresupuestoMensual.objects.filter(
        academic_period=periodo
    ).order_by('month')
    
    df_distribucion = pd.DataFrame([
        {
            'Mes': pm.month.strftime('%B %Y'),
            'Presupuesto Asignado (FSP)': float(pm.presupuesto_asignadoFSP),
            'Presupuesto Ejecutado (FSE)': float(pm.presupuesto_ejecutadoFSE),
            'Presupuesto Disponible': float(pm.presupuesto_disponible),
            'Porcentaje Ejecutado': f"{(float(pm.presupuesto_ejecutadoFSE) / float(pm.presupuesto_asignadoFSP) * 100):.2f}%" if pm.presupuesto_asignadoFSP > 0 else "0%"
        }
        for pm in presupuestos
    ])
    
    # Agregar totales
    total_row = pd.DataFrame([{
        'Mes': 'TOTAL',
        'Presupuesto Asignado (FSP)': df_distribucion['Presupuesto Asignado (FSP)'].sum(),
        'Presupuesto Ejecutado (FSE)': df_distribucion['Presupuesto Ejecutado (FSE)'].sum(),
        'Presupuesto Disponible': df_distribucion['Presupuesto Disponible'].sum(),
        'Porcentaje Ejecutado': ''
    }])
    df_distribucion = pd.concat([df_distribucion, total_row], ignore_index=True)
    
    # Hoja 2: Historial de Redistribuciones
    logs = ActionLog.objects.filter(
        action_type='REDISTRIBUCION',
        model_name='AcademicPeriod',
        object_id=pk
    ).select_related('user').order_by('-timestamp')
    
    historial_data = []
    for log in logs:
        if log.details and 'cambios' in log.details:
            for cambio in log.details['cambios']:
                historial_data.append({
                    'Fecha': log.timestamp.strftime('%d/%m/%Y %H:%M'),
                    'Usuario': log.user.get_full_name() or log.user.username,
                    'Mes': cambio['mes'],
                    'Valor Anterior': float(cambio['antes']),
                    'Valor Nuevo': float(cambio['despues']),
                    'Diferencia': float(cambio['diferencia'])
                })
    
    df_historial = pd.DataFrame(historial_data) if historial_data else pd.DataFrame({
        'Mensaje': ['No hay historial de redistribuciones para este período']
    })
    
    # Escribir a Excel
    with pd.ExcelWriter(response, engine='openpyxl') as writer:
        df_distribucion.to_excel(writer, sheet_name='Distribución Actual', index=False)
        df_historial.to_excel(writer, sheet_name='Historial', index=False)
        
        # Formatear hojas
        workbook = writer.book
        
        # Formatear Hoja 1
        worksheet1 = writer.sheets['Distribución Actual']
        worksheet1.column_dimensions['A'].width = 20
        worksheet1.column_dimensions['B'].width = 25
        worksheet1.column_dimensions['C'].width = 25
        worksheet1.column_dimensions['D'].width = 25
        worksheet1.column_dimensions['E'].width = 20
        
        # Formatear Hoja 2
        if 'Historial' in writer.sheets:
            worksheet2 = writer.sheets['Historial']
            worksheet2.column_dimensions['A'].width = 18
            worksheet2.column_dimensions['B'].width = 25
            worksheet2.column_dimensions['C'].width = 20
            worksheet2.column_dimensions['D'].width = 18
            worksheet2.column_dimensions['E'].width = 18
            worksheet2.column_dimensions['F'].width = 15
    
    # Registrar exportación en log
    ActionLog.objects.create(
        user=request.user,
        action_type='EXPORT',
        model_name='AcademicPeriod',
        object_id=pk,
        change_message=f'Exportación a Excel de distribución presupuestal del período "{periodo.name}"'
    )
    
    return response


@method_decorator(requiere_jefe_rrhh, name='dispatch')
class VisualizacionPresupuestoView(TemplateView):
    """
    Vista para visualizar gráficamente la distribución presupuestal.
    
    Muestra:
    - Gráfico de barras: Distribución actual por mes
    - Gráfico de pastel: Presupuesto ejecutado vs disponible
    - Tabla resumen con estadísticas
    """
    
    template_name = 'academicos/visualizacion_presupuesto.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        periodo_id = self.kwargs.get('pk')
        periodo = get_object_or_404(AcademicPeriod, pk=periodo_id)
        
        # Obtener presupuestos
        presupuestos = PresupuestoMensual.objects.filter(
            academic_period=periodo
        ).order_by('month')
        
        # Preparar datos para gráficos
        labels = [pm.month.strftime('%b %Y') for pm in presupuestos]
        datos_asignado = [float(pm.presupuesto_asignadoFSP) for pm in presupuestos]
        datos_ejecutado = [float(pm.presupuesto_ejecutadoFSE) for pm in presupuestos]
        datos_disponible = [float(pm.presupuesto_disponible) for pm in presupuestos]
        
        # Calcular estadísticas
        total_asignado = sum(datos_asignado)
        total_ejecutado = sum(datos_ejecutado)
        total_disponible = sum(datos_disponible)
        porcentaje_ejecutado = (total_ejecutado / total_asignado * 100) if total_asignado > 0 else 0
        
        context.update({
            'periodo': periodo,
            'presupuestos': presupuestos,
            'labels': labels,
            'datos_asignado': datos_asignado,
            'datos_ejecutado': datos_ejecutado,
            'datos_disponible': datos_disponible,
            'total_asignado': total_asignado,
            'total_ejecutado': total_ejecutado,
            'total_disponible': total_disponible,
            'porcentaje_ejecutado': porcentaje_ejecutado,
        })
        
        return context
