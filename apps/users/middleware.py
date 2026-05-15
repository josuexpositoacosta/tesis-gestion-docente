# apps/users/middleware.py
from django.utils.deprecation import MiddlewareMixin
from django.shortcuts import redirect
from django.contrib import messages
from django.urls import resolve


class ProfileMiddleware(MiddlewareMixin):
    """
    Middleware que agrega información del perfil del usuario a cada request.
    
    Esto permite acceder fácilmente al perfil en vistas y templates sin
    tener que verificar siempre si existe.
    
    Uso en vista:
        if request.es_jefe_rrhh:
            # hacer algo
    
    Uso en template:
        {% if request.es_jefe_rrhh %}
            <a href="...">Gestionar Presupuestos</a>
        {% endif %}
    """
    
    def process_request(self, request):
        """
        Agrega atributos de perfil al request.
        """
        # Inicializar valores por defecto
        request.es_jefe_rrhh = False
        request.es_jefe_area = False
        request.areas_permitidas = []
        request.user_profile = None
        
        # Si el usuario está autenticado y tiene perfil
        if request.user.is_authenticated:
            if hasattr(request.user, 'profile'):
                profile = request.user.profile
                request.user_profile = profile
                request.es_jefe_rrhh = profile.es_jefe_rrhh
                request.es_jefe_area = profile.es_jefe_area
                
                # Obtener áreas permitidas
                if profile.es_jefe_rrhh:
                    from apps.areas.models import Area
                    request.areas_permitidas = Area.objects.all()
                else:
                    request.areas_permitidas = profile.areas_asignadas.all()
        
        return None
    
    def process_template_response(self, request, response):
        """
        Agrega variables de contexto a los templates.
        """
        if hasattr(response, 'context_data'):
            if response.context_data is None:
                response.context_data = {}
            
            response.context_data['es_jefe_rrhh'] = request.es_jefe_rrhh
            response.context_data['es_jefe_area'] = request.es_jefe_area
            response.context_data['areas_permitidas'] = request.areas_permitidas
            response.context_data['user_profile'] = request.user_profile
        
        return response


class AreaFilterMiddleware(MiddlewareMixin):
    """
    Middleware que almacena filtros de área en la sesión.
    
    Permite que los filtros de área persistan entre requests.
    """
    
    def process_request(self, request):
        """
        Procesa filtros de área.
        """
        # Si hay un parámetro de área en la URL, guardarlo en sesión
        if 'area_filter' in request.GET:
            area_id = request.GET.get('area_filter')
            if area_id:
                request.session['area_filter'] = area_id
            else:
                # Si es vacío, limpiar el filtro
                request.session.pop('area_filter', None)
        
        # Hacer disponible el filtro actual
        request.area_filter = request.session.get('area_filter', None)
        
        return None


class AdminAccessMiddleware(MiddlewareMixin):
    """
    Middleware que restringe el acceso al admin de Django.
    
    Solo los superusuarios pueden acceder al panel de administración.
    Los Jefes de RRHH y Jefes de Área usan el sistema regular.
    
    Rutas protegidas:
    - /admin/* (excepto /admin/login/ y /admin/logout/)
    """
    
    def process_request(self, request):
        """
        Verifica el acceso al admin antes de procesar la request.
        """
        path = request.path
        
        # Si la ruta comienza con /admin/ (excepto login/logout)
        if path.startswith('/admin/') and not path.startswith('/admin/login/') and not path.startswith('/admin/logout/'):
            # Si no está autenticado, Django lo redirigirá al login automáticamente
            if request.user.is_authenticated:
                # Si está autenticado pero NO es superusuario, denegar acceso
                if not request.user.is_superuser:
                    messages.error(
                        request,
                        '⛔ Acceso denegado al Panel de Administración. '
                        'Esta área está reservada solo para Superusuarios. '
                        'Use el sistema regular de gestión.'
                    )
                    return redirect('sistema:dashboard')
        
        return None
