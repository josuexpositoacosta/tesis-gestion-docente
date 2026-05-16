# apps/sobrecargas/admin.py
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import Sobrecarga, Sobresfuerzo

@admin.register(Sobrecarga)
class SobrecargaAdmin(admin.ModelAdmin):
    list_display = (
        'empleado_display',
        'mes_display',
        'thp_display',
        'hsp_display', 
        'tpp_display',
        'es_cuadro_display',
        'admin_actions'
    )
    
    list_filter = ('mensual__month', 'empleado__rol_trabajo__cuadro')
    search_fields = (
        'empleado__nombre',
        'empleado__apellido_1', 
        'empleado__apellido_2',
        'empleado__id_expediente'
    )
    list_per_page = 20
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('empleado', 'mensual')
        }),
        ('Horas por Actividad', {
            'fields': (
                ('actividad_1', 'actividad_2', 'actividad_3', 'actividad_4'),
                ('actividad_5', 'actividad_6', 'actividad_7', 'actividad_8'),
                ('actividad_9', 'actividad_10', 'actividad_11', 'actividad_12'),
                ('actividad_13', 'actividad_14'),
            )
        }),
        ('Cálculos Automáticos (Solo lectura)', {
            'fields': (
                'thp_display',
                'hsp_display', 
                'thc_display',
                'csc_display',
                'tpp_display'
            ),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = (
        'thp_display', 'hsp_display', 'thc_display', 
        'csc_display', 'tpp_display'
    )

    def empleado_display(self, obj):
        return f"{obj.empleado.nombre_completo()} ({obj.empleado.id_expediente})"
    empleado_display.short_description = 'Empleado'
    empleado_display.admin_order_field = 'empleado__apellido_1'

    def mes_display(self, obj):
        return obj.mensual.mes_en_letras()
    mes_display.short_description = 'Mes'
    mes_display.admin_order_field = 'mensual__month'

    def thp_display(self, obj):
        return f"{obj.thp} h"
    thp_display.short_description = 'THP (Horas Totales)'

    def hsp_display(self, obj):
        return f"{obj.hsp} h"
    hsp_display.short_description = 'HSP (Sobrecarga)'

    def thc_display(self, obj):
        return f"${obj.thc:.2f}"
    thc_display.short_description = 'THC (Tarifa Horaria)'

    def csc_display(self, obj):
        return f"${obj.csc:.2f}"
    csc_display.short_description = 'CSC (Coeficiente)'

    def tpp_display(self, obj):
        return f"${obj.tpp:.2f}"
    tpp_display.short_description = 'TPP (Total a Pagar)'

    def es_cuadro_display(self, obj):
        if obj.empleado.es_cuadro:
            return format_html(
                '<span style="background: #dc3545; color: white; padding: 4px 8px; border-radius: 3px; font-size: 11px;">CUADRO</span>'
            )
        return format_html('<span style="color: #6c757d;">---</span>')
    es_cuadro_display.short_description = 'Es Cuadro'

    def admin_actions(self, obj):
        return format_html(
            '''
            <div style="display: inline-block;">
                <a style="background: #ffc107; color: black; padding: 4px 8px; text-decoration: none; border-radius: 3px; margin-right: 5px; font-size: 11px;" 
                   href="{}" title="Editar">
                    ✏️
                </a>
                <a style="background: #dc3545; color: white; padding: 4px 8px; text-decoration: none; border-radius: 3px; font-size: 11px;" 
                   href="{}" title="Eliminar" 
                   onclick="return confirm('¿Está seguro de eliminar esta sobrecarga?');">
                    🗑️
                </a>
            </div>
            ''',
            reverse('admin:sobrecargas_sobrecarga_change', args=[obj.id]),
            reverse('admin:sobrecargas_sobrecarga_delete', args=[obj.id])
        )
    admin_actions.short_description = 'Acciones'

    def get_queryset(self, request):
        """
        Filtra las sobrecargas según el rol del usuario:
        - Jefe RRHH: ve todas las sobrecargas
        - Jefe de Área: solo ve las de sus áreas asignadas
        """
        qs = super().get_queryset(request).select_related(
            'empleado', 'mensual', 'empleado__rol_trabajo'
        )
        
        # Si el usuario no tiene perfil, no mostrar nada
        if not hasattr(request.user, 'profile'):
            return qs.none()
        
        # Si es Jefe de RRHH, ver todo
        if request.user.profile.es_jefe_rrhh:
            return qs
        
        # Si es Jefe de Área, filtrar por sus áreas
        if request.user.profile.es_jefe_area:
            areas_ids = request.user.profile.areas_asignadas.values_list('id', flat=True)
            return qs.filter(empleado__area__id__in=areas_ids).distinct()
        
        # Por defecto, no mostrar nada
        return qs.none()

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Cuando se edita un objeto existente
            return self.readonly_fields + ('empleado', 'mensual')
        return self.readonly_fields

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if not obj:  # Cuando se crea un nuevo objeto
            # Remover la sección de cálculos en creación
            fieldsets = fieldsets[:2]
        return fieldsets


@admin.register(Sobresfuerzo)
class SobresfuerzoAdmin(admin.ModelAdmin):
        list_display = (
            'empleado_display',
            'mes_display',
            'tp_display',
            'c_maxima_display',
            'ca_display',
            'es_cuadro_display',
            'admin_actions'
        )

        list_filter = ('mensual__month', 'empleado__rol_trabajo__cuadro')
        search_fields = (
            'empleado__nombre',
            'empleado__apellido_1',
            'empleado__apellido_2', 
            'empleado__id_expediente'
        )
        list_per_page = 20

        fieldsets = (
            ('Información Básica', {
                'fields': ('empleado', 'mensual')
            }),
            ('Indicadores de Evaluación', {
                'fields': (
                    ('indicador1', 'indicador2'),
                    ('indicador3', 'indicador4'),
                )
            }),
            ('Cálculos Automáticos (Solo lectura)', {
                'fields': (
                    'tp_display',
                    'sb_display',
                    'c_maxima_display',
                    'pa_display',
                    'ca_display'
                ),
                'classes': ('collapse',)
            }),
        )

        readonly_fields = (
            'tp_display', 'sb_display', 'c_maxima_display',
            'pa_display', 'ca_display'
        )

        def empleado_display(self, obj):
            return f"{obj.empleado.nombre_completo()} ({obj.empleado.id_expediente})"
        empleado_display.short_description = 'Empleado'
        empleado_display.admin_order_field = 'empleado__apellido_1'

        def mes_display(self, obj):
            return obj.mensual.mes_en_letras()
        mes_display.short_description = 'Mes'
        mes_display.admin_order_field = 'mensual__month'

        def tp_display(self, obj):
            return f"{obj.tp} pts"
        tp_display.short_description = 'TP (Total Puntos)'

        def sb_display(self, obj):
            return f"${obj.sb:,.2f}"
        sb_display.short_description = 'SB (Salario Base)'

        def c_maxima_display(self, obj):
            return f"${obj.c_maxima:,.2f}"
        c_maxima_display.short_description = 'C Máxima'

        def pa_display(self, obj):
            pa = obj.calcular_pa(obj.mensual)
            return f"{pa * 100:.2f}%"
        pa_display.short_description = 'PA (%)'

        def ca_display(self, obj):
            return f"${obj.ca:,.2f}"
        ca_display.short_description = 'CA (Cuantía Ajustada)'

        def es_cuadro_display(self, obj):
            if obj.empleado.es_cuadro:
                return format_html(
                    '<span style="background: #dc3545; color: white; padding: 4px 8px; border-radius: 3px; font-size: 11px;">CUADRO</span>'
                )
            return format_html('<span style="color: #6c757d;">---</span>')
        es_cuadro_display.short_description = 'Es Cuadro'

        def admin_actions(self, obj):
            return format_html(
                '''
                <div style="display: inline-block;">
                    <a style="background: #ffc107; color: black; padding: 4px 8px; text-decoration: none; border-radius: 3px; margin-right: 5px; font-size: 11px;" 
                       href="{}" title="Editar">
                        ✏️
                    </a>
                    <a style="background: #dc3545; color: white; padding: 4px 8px; text-decoration: none; border-radius: 3px; font-size: 11px;" 
                       href="{}" title="Eliminar" 
                       onclick="return confirm('¿Está seguro de eliminar este sobresfuerzo?');">
                        🗑️
                    </a>
                </div>
                ''',
                reverse('admin:sobrecargas_sobresfuerzo_change', args=[obj.id]),
                reverse('admin:sobrecargas_sobresfuerzo_delete', args=[obj.id])
            )
        admin_actions.short_description = 'Acciones'

        def get_queryset(self, request):
            """
            Filtra los sobresfuerzos según el rol del usuario:
            - Jefe RRHH: ve todos los sobresfuerzos
            - Jefe de Área: solo ve los de sus áreas asignadas
            """
            qs = super().get_queryset(request).select_related(
                'empleado', 'mensual', 'empleado__rol_trabajo'
            )
            
            # Si el usuario no tiene perfil, no mostrar nada
            if not hasattr(request.user, 'profile'):
                return qs.none()
            
            # Si es Jefe de RRHH, ver todo
            if request.user.profile.es_jefe_rrhh:
                return qs
            
            # Si es Jefe de Área, filtrar por sus áreas
            if request.user.profile.es_jefe_area:
                areas_ids = request.user.profile.areas_asignadas.values_list('id', flat=True)
                return qs.filter(empleado__area__id__in=areas_ids).distinct()
            
            # Por defecto, no mostrar nada
            return qs.none()

        def get_readonly_fields(self, request, obj=None):
            if obj:  # Cuando se edita un objeto existente
                return self.readonly_fields + ('empleado', 'mensual')
            return self.readonly_fields

        def get_fieldsets(self, request, obj=None):
            fieldsets = super().get_fieldsets(request, obj)
            if not obj:  # Cuando se crea un nuevo objeto
                # Remover la sección de cálculos en creación
                fieldsets = fieldsets[:2]
            return fieldsets

        def clean_indicador1(self):
            data = self.cleaned_data['indicador1']
            if data > 40:
                from django.core.exceptions import ValidationError
                raise ValidationError('El indicador 1 no puede exceder 40 puntos.')
            return data

        def clean_indicador2(self):
            data = self.cleaned_data['indicador2']
            if data > 20:
                from django.core.exceptions import ValidationError
                raise ValidationError('El indicador 2 no puede exceder 20 puntos.')
            return data

        def clean_indicador3(self):
            data = self.cleaned_data['indicador3']
            if data > 20:
                from django.core.exceptions import ValidationError
                raise ValidationError('El indicador 3 no puede exceder 20 puntos.')
            return data

        def clean_indicador4(self):
            data = self.cleaned_data['indicador4']
            if data > 20:
                from django.core.exceptions import ValidationError
                raise ValidationError('El indicador 4 no puede exceder 20 puntos.')
            return data