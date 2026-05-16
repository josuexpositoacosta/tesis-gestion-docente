# apps/empleados/admin.py
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django import forms
from .models import RolTrabajo, Empleado

# Form personalizado para RolTrabajo con validación
class RolTrabajoForm(forms.ModelForm):
    class Meta:
        model = RolTrabajo
        fields = '__all__'
    
    def clean_nombre(self):
        """Valida y limpia el nombre del rol"""
        nombre = self.cleaned_data.get('nombre', '').strip()
        
        if not nombre:
            raise forms.ValidationError("El nombre del rol no puede estar vacío.")
        
        # Validar que solo contenga letras, espacios y caracteres acentuados
        import re
        if not re.match(r'^[a-zA-Z\sáéíóúÁÉÍÓÚñÑ]+$', nombre):
            raise forms.ValidationError(
                'El nombre del rol solo puede contener letras y espacios (incluyendo acentos y ñ). No se permiten números ni caracteres especiales.'
            )
        
        # Convertir a Title Case
        return nombre.title()

# Personalización de RolTrabajo
@admin.register(RolTrabajo)
class RolTrabajoAdmin(admin.ModelAdmin):
    form = RolTrabajoForm
    list_display = (
        'nombre',
        'tipo_empleado_display',
        'cuadro_display',
        'salario_base_display',
        'total_empleados',
        'edit_actions'
    )
    search_fields = ('nombre',)
    list_filter = ('tipo_empleado', 'cuadro')
    list_per_page = 20
    
    def tipo_empleado_display(self, obj):
        """Muestra el tipo de empleado con badge de color"""
        if obj.tipo_empleado == "DOCENTE":
            return format_html('<span style="background: #007bff; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px;">Docente</span>')
        else:
            return format_html('<span style="background: #6c757d; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px;">No Docente</span>')
    tipo_empleado_display.short_description = 'Tipo Empleado'
    tipo_empleado_display.admin_order_field = 'tipo_empleado'
    
    def cuadro_display(self, obj):
        """Muestra si el rol es de cuadro"""
        if obj.cuadro:
            return format_html('<span style="background: #dc3545; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px;">🏢 CUADRO</span>')
        return format_html('<span style="color: #6c757d;">---</span>')
    cuadro_display.short_description = 'Es Cuadro'
    cuadro_display.admin_order_field = 'cuadro'
    
    def salario_base_display(self, obj):
        """Formatea el salario base"""
        return f"${obj.salario_base:,.2f}"
    salario_base_display.short_description = 'Salario Base'
    salario_base_display.admin_order_field = 'salario_base'
    
    def total_empleados(self, obj):
        """Muestra la cantidad de empleados con este rol"""
        count = obj.empleados_en_rol.filter(es_activo=True).count()
        return format_html(f'<strong>{count}</strong> empleados')
    total_empleados.short_description = 'Empleados Activos'
    
    def edit_actions(self, obj):
        """Botones de acciones para editar y eliminar"""
        empleados_count = obj.empleados_en_rol.count()
        delete_disabled = empleados_count > 0
        
        if delete_disabled:
            return format_html(
                '''
                <div style="display: inline-block;">
                    <a style="background: #ffc107; color: black; padding: 4px 8px; text-decoration: none; border-radius: 3px; margin-right: 5px; font-size: 12px;" href="{}" title="Editar">
                        ✏️
                    </a>
                    <button style="background: #dc3545; color: white; padding: 4px 8px; border: none; border-radius: 3px; cursor: not-allowed; opacity: 0.6; font-size: 12px;" disabled title="No se puede eliminar - tiene empleados asociados">
                        🗑️
                    </button>
                </div>
                ''',
                reverse('admin:empleados_roltrabajo_change', args=[obj.id])
            )
        else:
            return format_html(
                '''
                <div style="display: inline-block;">
                    <a style="background: #ffc107; color: black; padding: 4px 8px; text-decoration: none; border-radius: 3px; margin-right: 5px; font-size: 12px;" href="{}" title="Editar">
                        ✏️
                    </a>
                    <a style="background: #dc3545; color: white; padding: 4px 8px; text-decoration: none; border-radius: 3px; font-size: 12px;" href="{}" title="Eliminar" 
                       onclick="return confirm('¿Está seguro de eliminar el rol \\\"{}\\\"?');">
                        🗑️
                    </a>
                </div>
                ''',
                reverse('admin:empleados_roltrabajo_change', args=[obj.id]),
                reverse('admin:empleados_roltrabajo_delete', args=[obj.id]),
                obj.nombre
            )
    edit_actions.short_description = 'Acciones'

    fieldsets = (
        ('Información del Rol', {
            'fields': ('nombre', 'tipo_empleado', 'cuadro', 'salario_base'),
        }),
    )

# Filtro personalizado para empleados activos/inactivos
class EmpleadoActivoFilter(admin.SimpleListFilter):
    title = 'Estado del empleado'
    parameter_name = 'es_activo'
    
    def lookups(self, request, model_admin):
        return (
            ('activos', 'Empleados Activos'),
            ('inactivos', 'Empleados Inactivos'),
        )
    
    def queryset(self, request, queryset):
        if self.value() == 'activos':
            return queryset.filter(es_activo=True)
        if self.value() == 'inactivos':
            return queryset.filter(es_activo=False)

# Filtro personalizado para empleados cuadro
class EmpleadoCuadroFilter(admin.SimpleListFilter):
    title = 'Es Cuadro'
    parameter_name = 'es_cuadro'
    
    def lookups(self, request, model_admin):
        return (
            ('cuadro', 'Es Cuadro'),
            ('no_cuadro', 'No es Cuadro'),
        )
    
    def queryset(self, request, queryset):
        if self.value() == 'cuadro':
            return queryset.filter(rol_trabajo__cuadro=True)
        if self.value() == 'no_cuadro':
            return queryset.filter(rol_trabajo__cuadro=False)

# Personalización de Empleado
@admin.register(Empleado)
class EmpleadoAdmin(admin.ModelAdmin):
    list_display = (
        'id_expediente',
        'nombre_completo_display',
        'rol_trabajo',
        'tipo_empleado_display',
        'cuadro_display',
        'areas_display',
        'estado_empleado',
        'edit_actions'
    )
    search_fields = (
        'id_expediente',
        'nombre', 
        'apellido_1', 
        'apellido_2',
        'rol_trabajo__nombre'
    )
    list_filter = (EmpleadoActivoFilter, EmpleadoCuadroFilter, 'rol_trabajo__tipo_empleado', 'rol_trabajo', 'area')
    list_per_page = 25
    filter_horizontal = ('area',)
    
    def nombre_completo_display(self, obj):
        """Muestra el nombre completo formateado"""
        return obj.nombre_completo()
    nombre_completo_display.short_description = 'Nombre Completo'
    nombre_completo_display.admin_order_field = 'nombre'
    
    def tipo_empleado_display(self, obj):
        """Muestra el tipo de empleado del rol"""
        return obj.tipo_empleado
    tipo_empleado_display.short_description = 'Tipo Empleado'
    
    def cuadro_display(self, obj):
        """Muestra si el empleado es cuadro"""
        if obj.es_cuadro:
            return format_html('<span style="background: #dc3545; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px; font-weight: bold;">🏢 CUADRO</span>')
        return format_html('<span style="color: #6c757d;">---</span>')
    cuadro_display.short_description = 'Cuadro'
    
    def areas_display(self, obj):
        """Muestra las áreas del empleado"""
        areas = obj.area.all()
        if areas:
            return ", ".join([area.nombre_area for area in areas])
        return "Sin áreas asignadas"
    areas_display.short_description = 'Áreas'
    
    def estado_empleado(self, obj):
        """Indica si el empleado está activo o inactivo"""
        if obj.es_activo:
            return format_html('<span style="background: #28a745; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px;">Activo</span>')
        else:
            return format_html('<span style="background: #dc3545; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px;">Inactivo</span>')
    estado_empleado.short_description = 'Estado'
    estado_empleado.admin_order_field = 'es_activo'

    def edit_actions(self, obj):
        """Botones de acciones para editar y eliminar"""
        return format_html(
            '''
            <div style="display: inline-block;">
                <a style="background: #ffc107; color: black; padding: 4px 8px; text-decoration: none; border-radius: 3px; margin-right: 5px; font-size: 12px;" href="{}" title="Editar">
                    ✏️
                </a>
                <a style="background: #dc3545; color: white; padding: 4px 8px; text-decoration: none; border-radius: 3px; font-size: 12px;" href="{}" title="Eliminar" 
                   onclick="return confirm('¿Está seguro de eliminar al empleado {}?');">
                    🗑️
                </a>
            </div>
            ''',
            reverse('admin:empleados_empleado_change', args=[obj.id]),
            reverse('admin:empleados_empleado_delete', args=[obj.id]),
            obj.nombre_completo()
        )
    edit_actions.short_description = 'Acciones'

    fieldsets = (
        ('Información Personal', {
            'fields': (
                'id_expediente',
                'nombre',
                'apellido_1', 
                'apellido_2'
            )
        }),
        ('Información Laboral', {
            'fields': (
                'rol_trabajo',
                'area',
                'es_activo'
            )
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('rol_trabajo').prefetch_related('area')