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
            return redirect('login')
        
        # Superusuarios tienen acceso total
        if request.user.is_superuser:
            return view_func(request, *args, **kwargs)
        
        # Verificar que tenga perfil
        if not hasattr(request.user, 'profile'):
            messages.error(request, 'Su usuario no tiene un perfil asignado. Contacte al administrador.')
            return redirect('sistema:dashboard')
        
        # Verificar que sea Jefe de RRHH
        if not request.user.profile.es_jefe_rrhh:
            messages.error(
                request,
                '⛔ Acceso denegado. Esta función solo está disponible para Jefes de Recursos Humanos.'
            )
            return redirect('sistema:dashboard')
        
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
            return redirect('login')
        
        # Superusuarios tienen acceso total
        if request.user.is_superuser:
            return view_func(request, *args, **kwargs)
        
        # Verificar que tenga perfil
        if not hasattr(request.user, 'profile'):
            messages.error(request, 'Su usuario no tiene un perfil asignado. Contacte al administrador.')
            return redirect('sistema:dashboard')
        
        # Si es Jefe de Área, verificar que tenga áreas asignadas
        if request.user.profile.es_jefe_area:
            if request.user.profile.areas_asignadas.count() == 0:
                messages.warning(
                    request,
                    '⚠️ Su usuario no tiene áreas asignadas. Contacte al Jefe de RRHH para que le asigne áreas.'
                )
                return redirect('sistema:dashboard')
        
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
                return redirect('login')
            
            # Si no tiene perfil, error
            if not hasattr(request.user, 'profile'):
                messages.error(request, 'Su usuario no tiene un perfil asignado.')
                return redirect('sistema:dashboard')
            
            # Si es Jefe de RRHH, permitir acceso
            if request.user.profile.es_jefe_rrhh:
                return view_func(request, *args, **kwargs)
            
            # Si es Jefe de Área, verificar permiso
            if request.user.profile.es_jefe_area:
                # Esta verificación se hace en el get_queryset de cada vista
                return view_func(request, *args, **kwargs)
            
            # Por defecto, denegar
            messages.error(request, '⛔ No tiene permisos para acceder a este recurso.')
            return redirect('sistema:dashboard')
        
        return wrapper
    return decorator


def requiere_superusuario(view_func):
    """
    Decorador que requiere que el usuario sea superusuario.
    
    Uso para vistas sensibles como gestión de usuarios.
    
    Uso:
        @requiere_superusuario
        def gestionar_usuarios(request):
            ...
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # Verificar que el usuario esté autenticado
        if not request.user.is_authenticated:
            messages.error(request, 'Debe iniciar sesión para acceder a esta página.')
            return redirect('login')
        
        # Verificar que sea superusuario
        if not request.user.is_superuser:
            messages.error(
                request,
                '⛔ Acceso denegado. Esta función solo está disponible para Superusuarios.'
            )
            return redirect('sistema:dashboard')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper


# ============================================================================
# MIXINS PARA CLASS-BASED VIEWS (CBVs)
# ============================================================================

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy


class JefeRRHHRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Mixin que requiere que el usuario sea Jefe de RRHH.
    
    Uso en CBVs:
        class MiVista(JefeRRHHRequiredMixin, ListView):
            model = MiModelo
            ...
    """
    login_url = reverse_lazy('login')
    permission_denied_message = '⛔ Acceso denegado. Esta función solo está disponible para Jefes de Recursos Humanos.'
    
    def test_func(self):
        """Verifica que el usuario sea Jefe de RRHH o Superusuario"""
        user = self.request.user
        # Superusuarios tienen acceso total
        if user.is_superuser:
            return True
        if not hasattr(user, 'profile'):
            return False
        return user.profile.es_jefe_rrhh
    
    def handle_no_permission(self):
        """Maneja el caso cuando no tiene permiso"""
        messages.error(self.request, self.permission_denied_message)
        return redirect('sistema:dashboard')


class JefeAreaPermitidoMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Mixin que permite acceso a Jefe de Área y Jefe de RRHH.
    
    Los Jefes de Área solo verán datos de sus áreas asignadas
    (el filtrado se hace en get_queryset).
    
    Uso en CBVs:
        class MiVista(JefeAreaPermitidoMixin, ListView):
            model = MiModelo
            ...
    """
    login_url = reverse_lazy('login')
    permission_denied_message = '⛔ No tiene permisos para acceder a esta sección.'
    
    def test_func(self):
        """Verifica que el usuario tenga perfil y rol válido o sea Superusuario"""
        user = self.request.user
        # Superusuarios tienen acceso total
        if user.is_superuser:
            return True
        if not hasattr(user, 'profile'):
            return False
        
        # Permitir a Jefe RRHH y Jefe de Área
        if user.profile.es_jefe_rrhh or user.profile.es_jefe_area:
            # Si es Jefe de Área, verificar que tenga áreas asignadas
            if user.profile.es_jefe_area:
                return user.profile.areas_asignadas.count() > 0
            return True
        
        return False
    
    def handle_no_permission(self):
        """Maneja el caso cuando no tiene permiso"""
        if self.request.user.is_authenticated and hasattr(self.request.user, 'profile'):
            if self.request.user.profile.es_jefe_area and self.request.user.profile.areas_asignadas.count() == 0:
                messages.warning(
                    self.request,
                    '⚠️ Su usuario no tiene áreas asignadas. Contacte al Jefe de RRHH.'
                )
            else:
                messages.error(self.request, self.permission_denied_message)
        else:
            messages.error(self.request, 'Debe iniciar sesión.')
        
        return redirect('sistema:dashboard')


class CalculadoraSobrecargaRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Mixin que permite acceso a la calculadora de sobrecarga del mes.

    Aceptan: superusuario, Jefe de RRHH (siempre), o cualquier usuario con
    profile.puede_calcular_sobrecarga = True (toggle del admin).
    """
    login_url = reverse_lazy('login')
    permission_denied_message = '⛔ No tienes permiso para usar la calculadora de sobrecarga.'

    def test_func(self):
        user = self.request.user
        if user.is_superuser:
            return True
        if not hasattr(user, 'profile'):
            return False
        return bool(user.profile.es_jefe_rrhh or user.profile.puede_calcular_sobrecarga)

    def handle_no_permission(self):
        messages.error(self.request, self.permission_denied_message)
        return redirect('sistema:dashboard')


class SuperusuarioRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Mixin que requiere que el usuario sea superusuario.
    
    Uso para vistas sensibles como gestión de usuarios.
    
    Uso en CBVs:
        class GestionarUsuariosView(SuperusuarioRequiredMixin, ListView):
            model = User
            ...
    """
    login_url = reverse_lazy('login')
    permission_denied_message = '⛔ Acceso denegado. Esta función solo está disponible para Superusuarios.'
    
    def test_func(self):
        """Verifica que el usuario sea superusuario"""
        return self.request.user.is_superuser
    
    def handle_no_permission(self):
        """Maneja el caso cuando no tiene permiso"""
        messages.error(self.request, self.permission_denied_message)
        return redirect('sistema:dashboard')


class FiltrarPorAreaMixin:
    """
    Mixin que filtra automáticamente querysets por área para Jefes de Área.
    Los Jefes de RRHH ven todo.
    
    IMPORTANTE: Debe usarse DESPUÉS de JefeAreaPermitidoMixin
    
    Uso en CBVs:
        class MiVista(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, ListView):
            model = Empleado
            area_filter_field = 'area'  # Campo que relaciona con Area
            ...
    
    Atributos opcionales:
        - area_filter_field: Campo para filtrar (default: detecta automáticamente)
        - area_through_empleado: Si True, filtra por empleado__area (default: False)
    """
    area_filter_field = None
    area_through_empleado = False
    
    def get_queryset(self):
        """Sobrescribe get_queryset para filtrar por área si es necesario"""
        queryset = super().get_queryset()
        user = self.request.user
        
        # Superusuarios ven todo sin filtros
        if user.is_superuser:
            return queryset
        
        # Si no está autenticado o no tiene perfil, retornar vacío
        if not user.is_authenticated or not hasattr(user, 'profile'):
            return queryset.none()
        
        # Si es Jefe de RRHH, ver todo
        if user.profile.es_jefe_rrhh:
            return queryset
        
        # Si es Jefe de Área, filtrar por sus áreas
        if user.profile.es_jefe_area:
            areas_ids = user.profile.areas_asignadas.values_list('id', flat=True)
            
            # Determinar el campo de filtro
            if self.area_through_empleado:
                # Filtrar a través de empleado (Sobrecarga, Sobresfuerzo)
                return queryset.filter(empleado__area__id__in=areas_ids).distinct()
            elif self.area_filter_field:
                # Usar el campo especificado
                filter_kwargs = {f'{self.area_filter_field}__id__in': areas_ids}
                return queryset.filter(**filter_kwargs).distinct()
            elif hasattr(queryset.model, 'empleado'):
                # Modelo tiene empleado (Sobrecarga, Sobresfuerzo)
                return queryset.filter(empleado__area__id__in=areas_ids).distinct()
            elif hasattr(queryset.model, 'area'):
                # Modelo tiene area directamente (Empleado)
                return queryset.filter(area__id__in=areas_ids).distinct()
            else:
                # Si es Area mismo, filtrar por IDs
                if queryset.model.__name__ == 'Area':
                    return queryset.filter(id__in=areas_ids)
                # No se puede filtrar, retornar vacío por seguridad
                return queryset.none()
        
        return queryset.none()
