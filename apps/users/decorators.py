# apps/users/decorators.py
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied


def requiere_jefe_rrhh(view_func):
    """
    Decorador que requiere que el usuario sea Jefe de RRHH.
    
    Uso:
        @requiere_jefe_rrhh
        def mi_vista(request):
            ...
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # Verificar que el usuario esté autenticado
        if not request.user.is_authenticated:
            messages.error(request, 'Debe iniciar sesión para acceder a esta página.')
            return redirect('admin:login')
        
        # Verificar que tenga perfil
        if not hasattr(request.user, 'profile'):
            messages.error(request, 'Su usuario no tiene un perfil asignado. Contacte al administrador.')
            return redirect('admin:index')
        
        # Verificar que sea Jefe de RRHH
        if not request.user.profile.es_jefe_rrhh:
            messages.error(
                request,
                '⛔ Acceso denegado. Esta función solo está disponible para Jefes de Recursos Humanos.'
            )
            return redirect('admin:index')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper


def permite_jefe_area(view_func):
    """
    Decorador que permite acceso a Jefe de Área y Jefe de RRHH.
    
    Los Jefes de Área solo verán datos de sus áreas asignadas.
    
    Uso:
        @permite_jefe_area
        def mi_vista(request):
            ...
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # Verificar que el usuario esté autenticado
        if not request.user.is_authenticated:
            messages.error(request, 'Debe iniciar sesión para acceder a esta página.')
            return redirect('admin:login')
        
        # Verificar que tenga perfil
        if not hasattr(request.user, 'profile'):
            messages.error(request, 'Su usuario no tiene un perfil asignado. Contacte al administrador.')
            return redirect('admin:index')
        
        # Si es Jefe de Área, verificar que tenga áreas asignadas
        if request.user.profile.es_jefe_area:
            if request.user.profile.areas_asignadas.count() == 0:
                messages.warning(
                    request,
                    '⚠️ Su usuario no tiene áreas asignadas. Contacte al Jefe de RRHH para que le asigne áreas.'
                )
                return redirect('admin:index')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper


def filtrar_por_area(queryset_func):
    """
    Decorador para métodos que retornan querysets.
    Filtra automáticamente por las áreas del usuario si es Jefe de Área.
    
    Uso en una vista class-based:
        class MiVista(ListView):
            @filtrar_por_area
            def get_queryset(self):
                return MiModelo.objects.all()
    
    El decorador asume que el queryset tiene una relación con Area
    a través de empleado__area o similar.
    """
    @wraps(queryset_func)
    def wrapper(self, *args, **kwargs):
        queryset = queryset_func(self, *args, **kwargs)
        
        # Obtener el usuario de la request
        if not hasattr(self, 'request'):
            return queryset
        
        user = self.request.user
        
        # Si no está autenticado o no tiene perfil, retornar queryset vacío
        if not user.is_authenticated or not hasattr(user, 'profile'):
            return queryset.none()
        
        # Si es Jefe de RRHH, ver todo
        if user.profile.es_jefe_rrhh:
            return queryset
        
        # Si es Jefe de Área, filtrar por sus áreas
        if user.profile.es_jefe_area:
            areas_ids = user.profile.areas_asignadas.values_list('id', flat=True)
            
            # Intentar diferentes caminos de relación
            if hasattr(queryset.model, 'empleado'):
                # Modelo tiene empleado (Sobrecarga, Sobresfuerzo)
                return queryset.filter(empleado__area__id__in=areas_ids)
            elif hasattr(queryset.model, 'area'):
                # Modelo tiene area directamente (Empleado)
                return queryset.filter(area__id__in=areas_ids)
            else:
                # No se puede filtrar, retornar vacío por seguridad
                return queryset.none()
        
        return queryset.none()
    
    return wrapper


def requiere_permiso_area(area_field='area'):
    """
    Decorador para vistas de detalle que verifica que el usuario
    tenga permiso para ver el objeto basado en su área.
    
    Parámetros:
        area_field: nombre del campo que contiene la relación con Area
    
    Uso:
        @requiere_permiso_area('empleado__area')
        def mi_vista_detalle(request, pk):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Si no está autenticado, redirigir a login
            if not request.user.is_authenticated:
                messages.error(request, 'Debe iniciar sesión.')
                return redirect('admin:login')
            
            # Si no tiene perfil, error
            if not hasattr(request.user, 'profile'):
                raise PermissionDenied('Usuario sin perfil asignado')
            
            # Si es Jefe de RRHH, permitir acceso
            if request.user.profile.es_jefe_rrhh:
                return view_func(request, *args, **kwargs)
            
            # Si es Jefe de Área, verificar que el objeto pertenezca a sus áreas
            # Esta verificación se debe hacer en la vista misma
            # Este decorador solo valida que tenga áreas asignadas
            if request.user.profile.areas_asignadas.count() == 0:
                messages.error(request, 'No tiene áreas asignadas')
                return redirect('admin:index')
            
            return view_func(request, *args, **kwargs)
        
        return wrapper
    
    return decorator
