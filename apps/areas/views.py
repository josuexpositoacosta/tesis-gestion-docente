# apps/areas/views.py
from django.shortcuts import render
from django.views.generic import ListView, DetailView
from django.db.models import Count
from .models import Area
import pandas as pd
from django.http import HttpResponse
from io import BytesIO

class AreaListView(ListView):
    model = Area
    template_name = 'areas/area_list.html'
    context_object_name = 'areas'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Area.objects.annotate(
            empleado_count=Count('empleados')
        )
        
        # Filtro por búsqueda
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(nombre_area__icontains=search)
            
        # Filtro por disponibilidad
        
            
        return queryset.order_by('nombre_area')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Estadísticas generales
        total_areas = Area.objects.count()
        areas_con_limite = Area.objects.filter(max_empleados__gt=0).count()
        areas_sin_limite = Area.objects.filter(max_empleados=0).count()
        
        # Calcular áreas completas
        areas_completas = 0
        for area in Area.objects.filter(max_empleados__gt=0).annotate(empleado_count=Count('empleados')):
            if area.empleado_count >= area.max_empleados:
                areas_completas += 1
        
        context.update({
            'total_areas': total_areas,
            'areas_con_limite': areas_con_limite,
            'areas_sin_limite': areas_sin_limite,
            'areas_completas': areas_completas,
            'search_query': self.request.GET.get('search', ''),
            'disponibilidad_filter': self.request.GET.get('disponibilidad', '')
        })
        
        return context

class AreaDetailView(DetailView):
    model = Area
    template_name = 'areas/area_detail.html'
    context_object_name = 'area'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        area = self.get_object()
        
        # Empleados activos en esta área
        empleados = area.empleados.filter(es_activo=True).select_related('rol_trabajo')
        
        # Estadísticas de la área
        total_empleados = empleados.count()
        max_empleados = area.max_empleados
        disponibles = max_empleados - total_empleados if max_empleados > 0 else None
        
        context.update({
            'empleados': empleados,
            'total_empleados': total_empleados,
            'max_empleados': max_empleados,
            'disponibles': disponibles,
            'porcentaje_ocupacion': (total_empleados / max_empleados * 100) if max_empleados > 0 else 0
        })
        
        return context

def exportar_areas_excel(request):
    """Exporta todas las áreas a Excel"""
    areas = Area.objects.annotate(
        empleado_count=Count('empleados')
    )
    
    data = []
    for area in areas:
        disponibles = area.max_empleados - area.empleado_count if area.max_empleados > 0 else 'Sin límite'
        porcentaje_ocupacion = (area.empleado_count / area.max_empleados * 100) if area.max_empleados > 0 else 0
        estado = 'Completa' if area.max_empleados > 0 and area.empleado_count >= area.max_empleados else 'Disponible' if area.max_empleados > 0 else 'Sin límite'
        
        data.append({
            'Nombre del Área': area.nombre_area,
            'Cantidad Máxima de Empleados': area.max_empleados if area.max_empleados > 0 else 'Sin límite',
            'Empleados Actuales': area.empleado_count,
            'Empleados Disponibles': disponibles,
            'Porcentaje de Ocupación': f"{porcentaje_ocupacion:.1f}%" if area.max_empleados > 0 else 'N/A',
            'Estado': estado
        })
    
    df = pd.DataFrame(data)
    
    # Crear el archivo Excel en memoria
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Áreas', index=False)
        
        # Agregar resumen
        resumen_data = {
            'Métrica': ['Total de Áreas', 'Áreas con Límite', 'Áreas sin Límite', 'Áreas Completas', 'Total Empleados'],
            'Valor': [
                len(areas),
                len([a for a in areas if a.max_empleados > 0]),
                len([a for a in areas if a.max_empleados == 0]),
                len([a for a in areas if a.max_empleados > 0 and a.empleado_count >= a.max_empleados]),
                sum(a.empleado_count for a in areas)
            ]
        }
        resumen_df = pd.DataFrame(resumen_data)
        resumen_df.to_excel(writer, sheet_name='Resumen', index=False)
    
    output.seek(0)
    
    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="areas.xlsx"'
    return response