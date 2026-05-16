# apps/academicos/admin.py
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import AcademicPeriod, PresupuestoMensual
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib import messages

@admin.register(AcademicPeriod)
class AcademicPeriodAdmin(admin.ModelAdmin):
    list_display = (
        'name', 
        'start_date', 
        'end_date', 
        'presupuesto_total_display',
        'cantidad_meses_display',
        'dias_restantes',
        'estado',        
        'edit_actions'
    )
    search_fields = ('name',)
    list_filter = ('start_date', 'end_date')
    list_per_page = 20
    readonly_fields = ['cantidad_meses_display', 'presupuesto_por_mes_display']

    fieldsets = (
        ('Información General', {
            'fields': ('name', 'start_date', 'end_date', 'presupuesto_total'),
            'description': '⚠️ IMPORTANTE: Las fechas deben ser el 1º de mes (inicio) y el último del mes (fin). Los períodos no pueden solaparse. El nombre no se puede modificar una vez creado.'
        }),
        ('Configuración de Meses', {
            'fields': ('cantidad_meses_manual',),
            'description': 'Deje vacío para calcular automáticamente los meses entre las fechas. Especifique un valor para períodos de duración fija (ej: 10 meses).'
        }),
        ('Información Calculada', {
            'fields': (
                'cantidad_meses_display',
                'presupuesto_por_mes_display',
            )
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        """
        Hacer el campo 'name' readonly cuando se edita un período existente.
        Permitir edición del nombre solo cuando se crea uno nuevo.
        """
        readonly = list(self.readonly_fields)
        if obj:  # Si es una edición (obj existe)
            readonly.append('name')
        return readonly

    def presupuesto_total_display(self, obj):
        """Formatea el presupuesto total con separadores de miles"""
        if obj.presupuesto_total:
            return f"${obj.presupuesto_total:,.2f}"
        return "$0.00"
    presupuesto_total_display.short_description = 'Presupuesto Total'
    presupuesto_total_display.admin_order_field = 'presupuesto_total'

    def cantidad_meses_display(self, obj):
        """Muestra la cantidad de meses en el período"""
        cantidad = obj.cantidad_meses()
        if obj.cantidad_meses_manual is not None:
            return format_html(
                '<span style="color: #007bff;">{} meses (manual)</span>',
                cantidad
            )
        return f"{cantidad} meses (automático)"
    cantidad_meses_display.short_description = 'Meses en el Período'

    def presupuesto_por_mes_display(self, obj):
        """Muestra el presupuesto por mes calculado"""
        if obj.presupuesto_total and obj.cantidad_meses() > 0:
            presupuesto_por_mes = obj.presupuesto_total / obj.cantidad_meses()
            return f"${presupuesto_por_mes:,.2f} por mes"
        return "No calculable"
    presupuesto_por_mes_display.short_description = 'Presupuesto Mensual Calculado'

    def dias_restantes(self, obj):
        """Calcula los días restantes del período académico"""
        today = timezone.now().date()
        if obj.end_date < today:
            return format_html('<span style="color: red;">Finalizado</span>')
        elif obj.start_date > today:
            dias = (obj.start_date - today).days
            return format_html('<span style="color: orange;">Inicia en {} días</span>', dias)
        else:
            dias = (obj.end_date - today).days
            return format_html('<span style="color: green;">{} días restantes</span>', dias)
    dias_restantes.short_description = 'Días Restantes'

    def estado(self, obj):
        """Indica el estado actual del período académico"""
        today = timezone.now().date()
        if obj.end_date < today:
            return format_html('<span style="color: red; font-weight: bold;">🔴 Finalizado</span>')
        elif obj.start_date > today:
            return format_html('<span style="color: orange; font-weight: bold;">🟡 Pendiente</span>')
        else:
            return format_html('<span style="color: green; font-weight: bold;">🟢 Activo</span>')
    estado.short_description = 'Estado'

    def edit_actions(self, obj):
        """Botones de acciones completos con todas las funcionalidades"""
        return format_html(
            '''
            <div class="btn-group" style="display: flex; flex-wrap: wrap; gap: 5px;">
                <a class="button" href="{}" title="Editar" style="background: #417690; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px;">
                    ✏️ Editar
                </a>
                <a class="button" href="{}" title="Redistribuir Presupuesto" style="background: #28a745; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px;">
                    💰 Redistribuir
                </a>
                <a class="button" href="{}" title="Ver Historial" style="background: #17a2b8; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px;">
                    📋 Historial
                </a>
                <a class="button" href="{}" title="Visualización Gráfica" style="background: #6f42c1; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px;">
                    📊 Gráficos
                </a>
                <a class="button" href="{}" title="Exportar a Excel" style="background: #ffc107; color: black; padding: 5px 10px; text-decoration: none; border-radius: 3px;">
                    📥 Excel
                </a>
                <a class="button" href="{}" title="Eliminar" 
                   onclick="return confirm('¿Está seguro de eliminar el período académico \\\"{}\\\"?');"
                   style="background: #ba2121; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px;">
                    🗑️ Eliminar
                </a>
            </div>
            ''',
            reverse('admin:academicos_academicperiod_change', args=[obj.id]),
            reverse('academicos:redistribuir_presupuesto', args=[obj.id]),
            reverse('academicos:historial_redistribucion', args=[obj.id]),
            reverse('academicos:visualizacion_presupuesto', args=[obj.id]),
            reverse('academicos:export_redistribucion_excel', args=[obj.id]),
            reverse('admin:academicos_academicperiod_delete', args=[obj.id]),
            obj.name
        )
    edit_actions.short_description = 'Acciones'

    def save_model(self, request, obj, form, change):
        """Manejo adicional al guardar desde el admin"""
        try:
            # Forzar validación completa
            obj.clean()
            super().save_model(request, obj, form, change)
            
            if change:
                messages.success(request, f"✅ Período académico '{obj.name}' actualizado correctamente.")
            else:
                messages.success(request, f"✅ Período académico '{obj.name}' creado correctamente.")
                messages.info(request, "ℹ️ Los presupuestos mensuales se han creado/actualizado automáticamente.")
                
        except ValidationError as e:
            # Mostrar errores de validación con formato amigable
            error_msg = "❌ ERROR DE VALIDACIÓN:\n\n"
            if hasattr(e, 'message_dict'):
                for field, field_errors in e.message_dict.items():
                    error_msg += f"• {field}:\n"
                    for error in field_errors:
                        error_msg += f"  - {error}\n"
            else:
                error_msg += str(e)
            
            messages.error(request, error_msg)
            raise

    def has_module_permission(self, request):
        return request.user.is_staff

    def has_view_permission(self, request, obj=None):
        return request.user.is_staff

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

@admin.register(PresupuestoMensual)
class PresupuestoMensualAdmin(admin.ModelAdmin):
    list_display = [
        'mes_en_letras_display', 
        'academic_period',
        'presupuesto_ejecutadoFSE',  # USAR EL CAMPO DIRECTAMENTE, NO EL MÉTODO
        'presupuesto_asignadoFSP_display',
        'presupuesto_disponible_display',
        'estado_presupuesto',
        'admin_actions'
    ]
    
    list_editable = ['presupuesto_ejecutadoFSE']  # Ahora sí está en list_display
    
    list_filter = ['academic_period', 'month']
    search_fields = ['academic_period__name']
    readonly_fields = ['mes_en_letras_display', 'academic_period_info']

    fieldsets = (
        ('Información del Mes', {
            'fields': ('academic_period', 'month', 'mes_en_letras_display')
        }),
        ('Presupuestos', {
            'fields': (
                'presupuesto_ejecutadoFSE',
                'presupuesto_asignadoFSP',
                'academic_period_info'
            )
        }),
    )

    def mes_en_letras_display(self, obj):
        return obj.mes_en_letras()
    mes_en_letras_display.short_description = 'Mes'

    # ELIMINAR presupuesto_ejecutadoFSE_display ya que usamos el campo directamente

    def presupuesto_asignadoFSP_display(self, obj):
        return f"${obj.presupuesto_asignadoFSP:,.2f}"
    presupuesto_asignadoFSP_display.short_description = 'Presupuesto Asignado (FSP)'

    def presupuesto_disponible_display(self, obj):
        """Muestra el presupuesto disponible usando la property calculada"""
        disponible = obj.presupuesto_disponible  # Usa la property que acabamos de crear
        return f"${disponible:,.2f}"
    presupuesto_disponible_display.short_description = 'Presupuesto Disponible'

    def estado_presupuesto(self, obj):
        """Indica el estado del presupuesto basado en el disponible"""
        disponible = float(obj.presupuesto_disponible) if obj.presupuesto_disponible else 0.0
        asignado = float(obj.presupuesto_asignadoFSP) if obj.presupuesto_asignadoFSP else 0.0
        ejecutado = float(obj.presupuesto_ejecutadoFSE) if obj.presupuesto_ejecutadoFSE else 0.0
        
        if asignado > 0:
            porcentaje_usado = (ejecutado / asignado) * 100
        else:
            porcentaje_usado = 0.0
        
        if disponible < 0:
            return format_html('<span style="color: red; font-weight: bold;">🔴 SOBREPASADO</span>')
        elif disponible == 0:
            return format_html('<span style="color: orange; font-weight: bold;">🟡 AGOTADO (100%)</span>')
        elif porcentaje_usado >= 80:
            return format_html(f'<span style="color: orange; font-weight: bold;">🟡 CASI AGOTADO ({int(porcentaje_usado)}%)</span>')
        else:
            return format_html(f'<span style="color: green; font-weight: bold;">🟢 DISPONIBLE ({int(porcentaje_usado)}%)</span>')
    estado_presupuesto.short_description = 'Estado'

    def academic_period_info(self, obj):
        """Muestra información del período académico"""
        if obj.academic_period:
            return format_html(
                '''
                <div style="background: #f8f8f8; padding: 10px; border-left: 4px solid #417690;">
                    <strong>Información del Período:</strong><br>
                    Presupuesto Total: <strong>${:,.2f}</strong><br>
                    Meses en período: <strong>{}</strong><br>
                    Presupuesto por mes: <strong>${:,.2f}</strong>
                </div>
                ''',
                obj.academic_period.presupuesto_total,
                obj.academic_period.cantidad_meses(),
                obj.academic_period.presupuesto_total / obj.academic_period.cantidad_meses() if obj.academic_period.cantidad_meses() > 0 else 0
            )
        return "Sin período académico asociado"
    academic_period_info.short_description = 'Información del Período Académico'

    def admin_actions(self, obj):
        """Botones de acciones para editar y eliminar"""
        return format_html(
            '''
            <div style="display: inline-block;">
                <a style="background: #ffc107; color: black; padding: 4px 8px; text-decoration: none; border-radius: 3px; margin-right: 5px; font-size: 11px;" 
                   href="{}" title="Editar">
                    ✏️
                </a>
                <a style="background: #dc3545; color: white; padding: 4px 8px; text-decoration: none; border-radius: 3px; font-size: 11px;" 
                   href="{}" title="Eliminar" 
                   onclick="return confirm('¿Está seguro de eliminar este presupuesto mensual?');">
                    🗑️
                </a>
            </div>
            ''',
            reverse('admin:academicos_presupuestomensual_change', args=[obj.id]),
            reverse('admin:academicos_presupuestomensual_delete', args=[obj.id])
        )
    admin_actions.short_description = 'Acciones'

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Cuando se edita un objeto existente
            return ['academic_period', 'month', 'mes_en_letras_display', 'academic_period_info'] + list(self.readonly_fields)
        return self.readonly_fields

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "academic_period":
            kwargs["queryset"] = AcademicPeriod.objects.all()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        """Manejo adicional al guardar desde el admin"""
        try:
            # Forzar validación completa
            obj.clean()
            super().save_model(request, obj, form, change)
            from django.contrib import messages
            messages.success(request, f"Presupuesto mensual de {obj.mes_en_letras()} guardado correctamente.")
        except Exception as e:
            from django.contrib import messages
            messages.error(request, f"ERROR: {e}")
            raise e

    # def has_add_permission(self, request):
    #     """No permitir agregar manualmente - se crean automáticamente"""
    #     return False

    # def has_delete_permission(self, request, obj=None):
    #     """No permitir eliminar individualmente"""
    #     return False