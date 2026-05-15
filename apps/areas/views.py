# apps/areas/views.py
from django.shortcuts import render, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.db.models import Count
from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Area
from apps.users.decorators import JefeAreaPermitidoMixin, FiltrarPorAreaMixin, JefeRRHHRequiredMixin
import pandas as pd
from django.http import HttpResponse
from io import BytesIO

class AreaListView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, ListView):
    model = Area
    template_name = 'areas/area_list.html'
    context_object_name = 'areas'
    paginate_by = 20
    
    def get_queryset(self):
        # El FiltrarPorAreaMixin ya filtra por áreas del usuario
        queryset = super().get_queryset()
        queryset = queryset.annotate(empleado_count=Count('empleados'))
        
        # Filtro por búsqueda
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(nombre_area__icontains=search)
        
        # Filtro por disponibilidad
        disponibilidad = self.request.GET.get('disponibilidad', '')
        if disponibilidad == 'disponibles':
            queryset = [a for a in queryset if a.max_empleados > 0 and a.empleado_count < a.max_empleados]
        elif disponibilidad == 'completas':
            queryset = [a for a in queryset if a.max_empleados > 0 and a.empleado_count >= a.max_empleados]
        elif disponibilidad == 'sin_limite':
            queryset = queryset.filter(max_empleados=0)
            
        return queryset.order_by('nombre_area')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Agregar disponibles a cada área
        areas_con_disponibles = []

        for area in context.get('areas', []):
      
            

            if area.max_empleados > 0:
                area.disponibles = area.max_empleados - area.empleado_count
            else:
                area.disponibles = None
            
            areas_con_disponibles.append(area)
        context['areas'] = areas_con_disponibles
       
        # Empleados activos en esta área
       
        if hasattr(user, 'profile'):
            if user.profile.es_jefe_rrhh:
                base_queryset = Area.objects.all()
            else:
                base_queryset = user.profile.areas_asignadas.all()
        else:
            base_queryset = Area.objects.none()
        
        total_areas = base_queryset.count()
        areas_con_limite = base_queryset.filter(max_empleados__gt=0).count()
        areas_sin_limite = base_queryset.filter(max_empleados=0).count()
        
        # Calcular áreas completas
        areas_completas = 0
        for area in base_queryset.filter(max_empleados__gt=0).annotate(empleado_count=Count('empleados')):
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

class AreaDetailView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, DetailView):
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

@login_required
def exportar_areas_excel(request):
    """Exporta todas las áreas a Excel"""
    # Filtrar áreas según permisos del usuario
    if hasattr(request.user, 'profile'):
        if request.user.profile.es_jefe_rrhh:
            areas = Area.objects.all()
        else:
            areas = request.user.profile.areas_asignadas.all()
    else:
        areas = Area.objects.none()
    
    areas = areas.annotate(empleado_count=Count('empleados'))
    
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


class AreaCreateView(JefeRRHHRequiredMixin, CreateView):
    model = Area
    fields = ['nombre_area', 'max_empleados']
    template_name = 'areas/area_form.html'
    success_url = reverse_lazy('sistema:areas')
    
    def form_valid(self, form):
        messages.success(self.request, 'Área creada exitosamente')
        return super().form_valid(form)


class AreaUpdateView(JefeRRHHRequiredMixin, UpdateView):
    model = Area
    fields = ['nombre_area', 'max_empleados']
    template_name = 'areas/area_form.html'
    success_url = reverse_lazy('sistema:areas')
    
    def form_valid(self, form):
        messages.success(self.request, 'Área actualizada exitosamente')
        return super().form_valid(form)


class AreaDeleteView(JefeRRHHRequiredMixin, DeleteView):
    model = Area
    template_name = 'areas/area_confirm_delete.html'
    success_url = reverse_lazy('sistema:areas')
    
    def form_valid(self, form):
        messages.success(self.request, 'Área eliminada exitosamente')
        return super().form_valid(form)