# apps/users/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from .models import Profile


class ProfileInline(admin.StackedInline):
    """
    Inline para editar el Profile desde el admin de User.
    """
    model = Profile
    can_delete = False
    verbose_name = 'Perfil de Usuario'
    verbose_name_plural = 'Perfil de Usuario'
    
    fieldsets = (
        ('Rol y Permisos', {
            'fields': ('rol',)
        }),
        ('Áreas Asignadas', {
            'fields': ('areas_asignadas',),
            'description': 'Solo para Jefe de Área: seleccione las áreas que puede gestionar. Deje vacío para Jefe de RRHH (ve todas las áreas).'
        }),
    )
    
    filter_horizontal = ('areas_asignadas',)


class UserAdmin(BaseUserAdmin):
    """
    Admin personalizado para User que incluye el Profile inline.
    """
    inlines = (ProfileInline,)
    
    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'rol_display',
        'areas_display',
        'is_active',
        'is_staff',
        'ultimo_login'
    )
    
    list_filter = (
        'is_staff',
        'is_superuser',
        'is_active',
        'profile__rol',
    )
    
    def rol_display(self, obj):
        """Muestra el rol del usuario con badge de color"""
        if hasattr(obj, 'profile'):
            if obj.profile.es_jefe_rrhh:
                return format_html(
                    '<span style="background-color: #28a745; color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold;">🔑 JEFE RRHH</span>'
                )
            else:
                return format_html(
                    '<span style="background-color: #17a2b8; color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold;">👤 JEFE ÁREA</span>'
                )
        return format_html('<span style="color: gray;">Sin perfil</span>')
    rol_display.short_description = 'Rol'
    
    def areas_display(self, obj):
        """Muestra las áreas asignadas"""
        if hasattr(obj, 'profile'):
            if obj.profile.es_jefe_rrhh:
                return format_html('<span style="color: green;">✅ Todas las áreas</span>')
            else:
                areas = obj.profile.areas_asignadas.all()
                if areas.count() > 0:
                    areas_list = ', '.join([area.nombre_area for area in areas[:3]])
                    if areas.count() > 3:
                        areas_list += f' (+{areas.count() - 3} más)'
                    return areas_list
                else:
                    return format_html('<span style="color: red;">⚠️ Sin áreas asignadas</span>')
        return '-'
    areas_display.short_description = 'Áreas'
    
    def ultimo_login(self, obj):
        """Muestra el último login formateado"""
        if obj.last_login:
            return obj.last_login.strftime('%d/%m/%Y %H:%M')
        return 'Nunca'
    ultimo_login.short_description = 'Último Acceso'


# Re-registrar UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """
    Admin independiente para Profile (opcional, por si se quiere acceder directamente).
    """
    list_display = (
        'user',
        'rol_badge',
        'cantidad_areas',
        'fecha_creacion'
    )
    
    list_filter = ('rol',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    filter_horizontal = ('areas_asignadas',)
    
    fieldsets = (
        ('Usuario', {
            'fields': ('user',)
        }),
        ('Rol y Permisos', {
            'fields': ('rol',)
        }),
        ('Áreas Asignadas', {
            'fields': ('areas_asignadas',),
            'description': 'Solo aplica para Jefe de Área'
        }),
    )
    
    def rol_badge(self, obj):
        """Badge de rol con color"""
        if obj.es_jefe_rrhh:
            return format_html(
                '<span style="background-color: #28a745; color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold;">JEFE RRHH</span>'
            )
        return format_html(
            '<span style="background-color: #17a2b8; color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold;">JEFE ÁREA</span>'
        )
    rol_badge.short_description = 'Rol'
    
    def cantidad_areas(self, obj):
        """Muestra cuántas áreas tiene asignadas"""
        if obj.es_jefe_rrhh:
            return 'Todas'
        count = obj.areas_asignadas.count()
        if count == 0:
            return format_html('<span style="color: red;">⚠️ 0 áreas</span>')
        return f"{count} área(s)"
    cantidad_areas.short_description = 'Áreas Asignadas'
    
    def fecha_creacion(self, obj):
        """Fecha de registro del usuario"""
        return obj.user.date_joined.strftime('%d/%m/%Y')
    fecha_creacion.short_description = 'Fecha Registro'
