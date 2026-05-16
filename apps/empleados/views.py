# apps/empleados/views.py
from django.shortcuts import render
from django.views.generic import ListView, DetailView
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from .models import Empleado, RolTrabajo
from apps.areas.models import Area
from apps.users.decorators import JefeAreaPermitidoMixin, FiltrarPorAreaMixin
import pandas as pd
from django.http import HttpResponse
from io import BytesIO


class EmpleadoListView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, ListView):
    model = Empleado
    template_name = 'empleados/empleado_list.html'
    context_object_name = 'empleados'
    paginate_by = 10
    area_filter_field = 'area'  # Campo para filtrar por área
    
    def get_queryset(self):
        # El FiltrarPorAreaMixin ya aplica el filtro base
        queryset = super().get_queryset()
        queryset = queryset.select_related('rol_trabajo').prefetch_related('area')
        
        # Filtro por búsqueda
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(nombre__icontains=search) |
                Q(apellido_1__icontains=search) |
                Q(apellido_2__icontains=search) |
                Q(id_expediente__icontains=search) |
                Q(rol_trabajo__nombre__icontains=search)
            )
        
        # Filtro por estado
        estado = self.request.GET.get('estado', 'activos')
        if estado == 'activos':
            queryset = queryset.filter(es_activo=True)
        elif estado == 'inactivos':
            queryset = queryset.filter(es_activo=False)
        
        # Filtro por tipo de empleado (Docente/No Docente)
        tipo_empleado = self.request.GET.get('tipo_empleado', '')
        if tipo_empleado:
            queryset = queryset.filter(rol_trabajo__tipo_empleado=tipo_empleado)
        
        # Filtro por área
        area_id = self.request.GET.get('area', '')
        if area_id:
            queryset = queryset.filter(area__id=area_id)
        
        return queryset.distinct().order_by('apellido_1', 'apellido_2', 'nombre')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Obtener queryset base filtrado según permisos
        if hasattr(user, 'profile'):
            if user.profile.es_jefe_rrhh:
                # Jefe RRHH ve todas las estadísticas
                base_queryset = Empleado.objects.all()
                areas_disponibles = Area.objects.all()
            else:
                # Jefe de Área solo ve su área
                areas_ids = user.profile.areas_asignadas.values_list('id', flat=True)
                base_queryset = Empleado.objects.filter(area__id__in=areas_ids).distinct()
                areas_disponibles = user.profile.areas_asignadas.all()
        else:
            base_queryset = Empleado.objects.none()
            areas_disponibles = Area.objects.none()
        
        # Estadísticas filtradas según permisos
        total_empleados = base_queryset.count()
        empleados_activos = base_queryset.filter(es_activo=True).count()
        empleados_inactivos = base_queryset.filter(es_activo=False).count()
        
        # Distribución por tipo
        docentes = base_queryset.filter(rol_trabajo__tipo_empleado='DOCENTE', es_activo=True).count()
        no_docentes = base_queryset.filter(rol_trabajo__tipo_empleado='NO_DOCENTE', es_activo=True).count()
        
        context.update({
            'total_empleados': total_empleados,
            'empleados_activos': empleados_activos,
            'empleados_inactivos': empleados_inactivos,
            'docentes': docentes,
            'no_docentes': no_docentes,
            'search_query': self.request.GET.get('search', ''),
            'estado_filter': self.request.GET.get('estado', 'activos'),
            'tipo_empleado_filter': self.request.GET.get('tipo_empleado', ''),
            'area_filter': self.request.GET.get('area', ''),
            'areas': areas_disponibles,
            'tipos_empleado': RolTrabajo.TIPO_EMPLEADO_CHOICES
        })
        
        return context

@login_required
def exportar_empleados_excel(request):
    """Exporta todos los empleados a Excel con los campos específicos"""
    # Filtrar empleados según permisos del usuario
    if hasattr(request.user, 'profile'):
        if request.user.profile.es_jefe_rrhh:
            empleados = Empleado.objects.all()
        else:
            areas_ids = request.user.profile.areas_asignadas.values_list('id', flat=True)
            empleados = Empleado.objects.filter(area__id__in=areas_ids).distinct()
    else:
        empleados = Empleado.objects.none()
    
    empleados = empleados.select_related('rol_trabajo').prefetch_related('area')
    
    data = []
    for empleado in empleados:
        # Obtener todas las áreas como string
        areas = ", ".join([area.nombre_area for area in empleado.area.all()])
        
        data.append({
            'Expediente': empleado.id_expediente,
            'Nombre': empleado.nombre,
            'Primer Apellido': empleado.apellido_1,
            'Segundo Apellido': empleado.apellido_2 or '',
            'Cargo': empleado.rol_trabajo.nombre,  # AGREGADO: Cargo del trabajador
            'Área(s)': areas,
            'Tipo': empleado.tipo_empleado,
            'Estado': 'Activo' if empleado.es_activo else 'Inactivo'
        })
    
    df = pd.DataFrame(data)
    
    # Crear el archivo Excel en memoria
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Empleados', index=False)
        
        # Agregar resumen
        resumen_data = {
            'Métrica': ['Total Empleados', 'Empleados Activos', 'Empleados Inactivos', 'Docentes', 'No Docentes'],
            'Valor': [
                len(empleados),
                len([e for e in empleados if e.es_activo]),
                len([e for e in empleados if not e.es_activo]),
                len([e for e in empleados if e.rol_trabajo.tipo_empleado == 'DOCENTE']),
                len([e for e in empleados if e.rol_trabajo.tipo_empleado == 'NO_DOCENTE'])
            ]
        }
        resumen_df = pd.DataFrame(resumen_data)
        resumen_df.to_excel(writer, sheet_name='Resumen', index=False)
    
    output.seek(0)
    
    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="empleados.xlsx"'
    return response