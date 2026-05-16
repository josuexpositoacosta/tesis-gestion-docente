from django.urls import path

# Vistas genéricas para todas las secciones
from .views import (
    DashboardView,
    EmpleadosListView, EmpleadoDetailView, EmpleadoCreateView, EmpleadoEditView, eliminar_empleado,
    RolTrabajoListView, RolTrabajoCreateView, RolTrabajoUpdateView, RolTrabajoDeleteView,
    PeriodoListView, PeriodoCreateView, PeriodoUpdateView, PeriodoDeleteView,
    PresupuestoListView, PresupuestoCreateView, PresupuestoUpdateView, PresupuestoDeleteView,
    export_excel
)

# Vistas de Sobrecargas y Sobresfuerzos: usamos las de calculo_salarial
# (no las genéricas de core/views.py) porque renderizan templates
# específicos con todos los botones del flujo.
from apps.calculo_salarial.views import (
    SobrecargaListView, SobrecargaCreateView, SobrecargaDetailView, SobrecargaUpdateView, SobrecargaDeleteView,
    SobresfuerzoListView, SobresfuerzoCreateView, SobresfuerzoDetailView, SobresfuerzoUpdateView, SobresfuerzoDeleteView,
    CalcularSobrecargaMesActualView, CalcularSobresfuerzoMesActualView,
)

# Vistas de Áreas (con más funcionalidades)
from apps.areas.views import (
    AreaListView, AreaDetailView,
    AreaCreateView, AreaUpdateView, AreaDeleteView,
    exportar_areas_excel
)

# Vistas de Usuarios
from apps.users.views import (
    UsuarioListView, UsuarioDetailView, UsuarioCreateView, UsuarioUpdateView, UsuarioDeleteView,
    MiPerfilView,
)

app_name = 'sistema'

urlpatterns = [
    # Dashboard
    path('dashboard/', DashboardView.as_view(), name='dashboard'),

    # Mi Perfil (cualquier usuario autenticado puede ver su propio detalle)
    path('mi-perfil/', MiPerfilView.as_view(), name='mi_perfil'),
    
    # Empleados
    path('empleados/', EmpleadosListView.as_view(), name='empleados'),
    path('empleados/agregar/', EmpleadoCreateView.as_view(), name='agregar_Empleado'),
    path('empleados/<int:pk>/', EmpleadoDetailView.as_view(), name='detalle_Empleado'),
    path('empleados/editar/<int:pk>/', EmpleadoEditView.as_view(), name='editar_Empleado'),
    path('empleados/eliminar/<int:pk>/', eliminar_empleado, name='eliminar_Empleado'),
    
    # Roles de Trabajo
    path('roles/', RolTrabajoListView.as_view(), name='roles'),
    path('roles/agregar/', RolTrabajoCreateView.as_view(), name='agregar_Rol'),
    path('roles/editar/<int:pk>/', RolTrabajoUpdateView.as_view(), name='editar_Rol'),
    path('roles/eliminar/<int:pk>/', RolTrabajoDeleteView.as_view(), name='eliminar_Rol'),
    
    # Áreas
    path('areas/', AreaListView.as_view(), name='areas'),
    path('areas/<int:pk>/', AreaDetailView.as_view(), name='area_detail'),
    path('areas/agregar/', AreaCreateView.as_view(), name='agregar_Area'),
    path('areas/editar/<int:pk>/', AreaUpdateView.as_view(), name='editar_Area'),
    path('areas/eliminar/<int:pk>/', AreaDeleteView.as_view(), name='eliminar_Area'),
    path('areas/exportar/', exportar_areas_excel, name='exportar_areas'),
    
    # Períodos Académicos
    path('periodos/', PeriodoListView.as_view(), name='periodos'),
    path('periodos/agregar/', PeriodoCreateView.as_view(), name='agregar_Periodo'),
    path('periodos/editar/<int:pk>/', PeriodoUpdateView.as_view(), name='editar_Periodo'),
    path('periodos/eliminar/<int:pk>/', PeriodoDeleteView.as_view(), name='eliminar_Periodo'),
    
    # Presupuestos
    path('presupuestos/', PresupuestoListView.as_view(), name='presupuestos'),
    path('presupuestos/agregar/', PresupuestoCreateView.as_view(), name='agregar_Presupuesto'),
    path('presupuestos/editar/<int:pk>/', PresupuestoUpdateView.as_view(), name='editar_Presupuesto'),
    path('presupuestos/eliminar/<int:pk>/', PresupuestoDeleteView.as_view(), name='eliminar_Presupuesto'),
    
    # Sobrecargas (CRUD completo)
    path('sobrecargas/calcular-mes-actual/', CalcularSobrecargaMesActualView.as_view(), name='calcular_sobrecarga_mes_actual'),
    path('sobrecargas/', SobrecargaListView.as_view(), name='sobrecargas'),
    path('sobrecargas/crear/', SobrecargaCreateView.as_view(), name='agregar_Sobrecarga'),
    path('sobrecargas/<int:pk>/', SobrecargaDetailView.as_view(), name='detalle_Sobrecarga'),
    path('sobrecargas/<int:pk>/editar/', SobrecargaUpdateView.as_view(), name='editar_Sobrecarga'),
    path('sobrecargas/<int:pk>/eliminar/', SobrecargaDeleteView.as_view(), name='eliminar_Sobrecarga'),
    
    # Sobresfuerzos (CRUD completo)
    path('sobresfuerzos/calcular-mes-actual/', CalcularSobresfuerzoMesActualView.as_view(), name='calcular_sobresfuerzo_mes_actual'),
    path('sobresfuerzos/', SobresfuerzoListView.as_view(), name='sobresfuerzos'),
    path('sobresfuerzos/crear/', SobresfuerzoCreateView.as_view(), name='agregar_Sobresfuerzo'),
    path('sobresfuerzos/<int:pk>/', SobresfuerzoDetailView.as_view(), name='detalle_Sobresfuerzo'),
    path('sobresfuerzos/<int:pk>/editar/', SobresfuerzoUpdateView.as_view(), name='editar_Sobresfuerzo'),
    path('sobresfuerzos/<int:pk>/eliminar/', SobresfuerzoDeleteView.as_view(), name='eliminar_Sobresfuerzo'),
    
    # Usuarios
    path('usuarios/', UsuarioListView.as_view(), name='usuarios'),
    path('usuarios/agregar/', UsuarioCreateView.as_view(), name='agregar_usuario'),
    path('usuarios/<int:pk>/', UsuarioDetailView.as_view(), name='detalle_usuario'),
    path('usuarios/editar/<int:pk>/', UsuarioUpdateView.as_view(), name='editar_usuario'),
    path('usuarios/eliminar/<int:pk>/', UsuarioDeleteView.as_view(), name='eliminar_usuario'),

    # Exportar
    path('export/<str:model_name>/', export_excel, name='export'),
]