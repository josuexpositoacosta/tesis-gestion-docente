# apps/areas/admin.py
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.db.models import Count
from .models import Area

@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = (
        'nombre_area', 
        'empleados_actuales',
        'max_empleados',
        'disponibilidad',
        'estado_ocupacion',
        'agregar_empleados_button'
    )
    search_fields = ('nombre_area',)
    list_filter = ('max_empleados',)
    list_per_page = 20
    
    def empleados_actuales(self, obj):
        """Muestra la cantidad actual de empleados en el área"""
        if hasattr(obj, 'empleado_count'):
            count = obj.empleado_count
        else:
            count = obj.empleados.count()
        
        return format_html('<strong>{}</strong> empleados', count)
    empleados_actuales.short_description = 'Empleados Actuales'
    empleados_actuales.admin_order_field = 'empleado_count'
    
    def disponibilidad(self, obj):
        """Muestra cuántos empleados más se pueden agregar"""
        if hasattr(obj, 'empleado_count'):
            actual = obj.empleado_count
        else:
            actual = obj.empleados.count()
            
        maximo = obj.max_empleados
        
        if maximo == 0:
            return format_html('<span style="color: #6c757d; font-weight: bold;">✓ Sin límite</span>')
        
        disponibles = maximo - actual
        
        if disponibles <= 0:
            return format_html(
                '<span style="color: #dc3545; font-weight: bold; background: #f8d7da; padding: 3px 8px; border-radius: 3px;">❌ Completo</span>'
            )
        elif disponibles <= 2:
            return format_html(
                '<span style="color: #856404; font-weight: bold; background: #fff3cd; padding: 3px 8px; border-radius: 3px;">⚠ {} cupo{}</span>',
                disponibles, 's' if disponibles != 1 else ''
            )
        else:
            return format_html(
                '<span style="color: #155724; font-weight: bold; background: #d4edda; padding: 3px 8px; border-radius: 3px;">✓ {} cupos</span>',
                disponibles
            )
    disponibilidad.short_description = 'Disponibilidad'
    
    def estado_ocupacion(self, obj):
        """Muestra una barra de progreso de la ocupación del área"""
        if hasattr(obj, 'empleado_count'):
            actual = obj.empleado_count
        else:
            actual = obj.empleados.count()
            
        maximo = obj.max_empleados
        
        if maximo == 0:
            return format_html(
                '<div style="display: flex; align-items: center; gap: 8px;">'
                '<span style="color: #6c757d;">Sin límite</span>'
                '</div>'
            )
        
        porcentaje = (actual / maximo) * 100 if maximo > 0 else 0
        
        if porcentaje >= 90:
            color = '#dc3545'
        elif porcentaje >= 70:
            color = '#ffc107'
        else:
            color = '#28a745'
            
        return format_html(
            '''
            <div style="display: flex; align-items: center; gap: 8px;">
                <div style="width: 80px; height: 16px; background: #e9ecef; border-radius: 8px; overflow: hidden;">
                    <div style="height: 100%; background: {}; width: {}%; 
                                transition: width 0.3s ease; border-radius: 8px;"></div>
                </div>
                <span style="font-size: 12px; font-weight: bold; color: {};">{}%</span>
            </div>
            ''',
            color, porcentaje, color, int(porcentaje)
        )
    estado_ocupacion.short_description = 'Ocupación'

    def agregar_empleados_button(self, obj):
        """Botón para agregar empleados al área"""
        url = reverse('admin:empleados_empleado_add')  # Ajusta según tu app de empleados
        actual = obj.empleados.count()
        maximo = obj.max_empleados
        
        # Deshabilitar botón si el área está llena
        if maximo > 0 and actual >= maximo:
            return format_html(
                '''
                <button style="background: #6c757d; color: white; padding: 5px 10px; border: none; border-radius: 3px; cursor: not-allowed; opacity: 0.6;" disabled title="Área llena">
                    🚫 Llena
                </button>
                '''
            )
        
        return format_html(
            '''
            <a href="{}" style="background: #28a745; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px; display: inline-block;" title="Agregar Empleado">
                ➕ Agregar
            </a>
            ''',
            url
        )
    agregar_empleados_button.short_description = 'Acciones'

    def get_queryset(self, request):
        """Optimizar la consulta para contar empleados"""
        return super().get_queryset(request).annotate(
            empleado_count=Count('empleados')
        )

    fieldsets = (
        ('Información del Área', {
            'fields': ('nombre_area', 'max_empleados'),
            'description': 'Configuración básica del área y límite de empleados'
        }),
    )