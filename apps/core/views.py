from django.shortcuts import render, redirect
from django.views.generic import ListView, TemplateView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.http import HttpResponse
from django.contrib import messages
from datetime import datetime
import calendar
import pandas as pd

from apps.empleados.models import Empleado, RolTrabajo
from apps.areas.models import Area
from apps.academicos.models import AcademicPeriod, PresupuestoMensual
from apps.calculo_salarial.models import Sobrecarga, Sobresfuerzo
from apps.users.decorators import JefeRRHHRequiredMixin, JefeAreaPermitidoMixin, FiltrarPorAreaMixin


class DashboardView(TemplateView):
    template_name = 'core/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_empleados'] = Empleado.objects.count()
        context['total_roles'] = RolTrabajo.objects.count()
        context['total_areas'] = Area.objects.count()
        context['total_periodos'] = AcademicPeriod.objects.count()
        context['total_presupuestos'] = PresupuestoMensual.objects.count()
        context['total_sobrecargas'] = Sobrecarga.objects.count()
        context['total_sobresfuerzos'] = Sobresfuerzo.objects.count()
        
        periodo = AcademicPeriod.objects.last()
        context['presupuesto_total'] = f"${periodo.presupuesto_total:,.2f}" if periodo else "$0.00"
        return context


def export_excel(request, model_name):
    """Exportar a Excel"""
    if model_name == 'Empleado':
        datos = Empleado.objects.select_related('rol_trabajo').all()
        df = pd.DataFrame([{
            'ID Expediente': e.id_expediente,
            'Nombre': e.nombre,
            'Apellido 1': e.apellido_1,
            'Apellido 2': e.apellido_2 or '',
            'Rol': e.rol_trabajo.nombre if e.rol_trabajo else '',
            'Tipo': e.rol_trabajo.get_tipo_empleado_display() if e.rol_trabajo else '',
            'Estado': 'Activo' if e.es_activo else 'Inactivo',
            'Áreas': ', '.join([a.nombre_area for a in e.area.all()])
        } for e in datos])
    elif model_name == 'RolTrabajo':
        datos = RolTrabajo.objects.all()
        df = pd.DataFrame([{
            'Nombre': r.nombre, 'Salario Base': str(r.salario_base),
            'Tipo': r.get_tipo_empleado_display(), 'Es Cuadro': 'Sí' if r.cuadro else 'No'
        } for r in datos])
    elif model_name == 'Area':
        datos = Area.objects.all()
        df = pd.DataFrame([{
            'Nombre': a.nombre_area,
            'Máximo Empleados': a.max_empleados if a.max_empleados > 0 else 'Ilimitado',
            'Empleados Asignados': a.empleados.count()
        } for a in datos])
    elif model_name == 'AcademicPeriod':
        datos = AcademicPeriod.objects.all()
        df = pd.DataFrame([{
            'Nombre': p.name,
            'Mes Inicio': p.start_date.strftime('%B %Y').capitalize(),
            'Mes Fin': p.end_date.strftime('%B %Y').capitalize(),
            'Presupuesto': str(p.presupuesto_total),
        } for p in datos])
    elif model_name == 'PresupuestoMensual':
        datos = PresupuestoMensual.objects.select_related('academic_period').all()
        df = pd.DataFrame([{
            'Período': p.academic_period.name, 'Mes': p.mes.strftime('%B %Y'),
            'Asignado': str(p.presupuesto_asignadoFSP), 'Ejecutado': str(p.presupuesto_ejecutadoFSE)
        } for p in datos])
    elif model_name == 'Sobrecarga':
        datos = Sobrecarga.objects.select_related('empleado').all()
        df = pd.DataFrame([{
            'Empleado': s.empleado.nombre_completo() if s.empleado else '',
            'Total Horas': s.thp, 'Horas Sobrecarga': s.hsp, 'Total a Pagar': str(s.tpp)
        } for s in datos])
    elif model_name == 'Sobresfuerzo':
        datos = Sobresfuerzo.objects.select_related('empleado').all()
        df = pd.DataFrame([{
            'Empleado': s.empleado.nombre_completo() if s.empleado else '',
            'Indicador 1': s.indicador1, 'Indicador 2': s.indicador2,
            'Indicador 3': s.indicador3, 'Indicador 4': s.indicador4,
            'Total Puntos': s.tp, 'Cuantía Ajustada': str(s.ca)
        } for s in datos])
    else:
        df = pd.DataFrame()
    
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename={model_name}_{datetime.now().strftime("%Y%m%d")}.xlsx'
    with pd.ExcelWriter(response, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name=model_name)
    return response


# ========== EMPLEADOS ==========
class EmpleadosListView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, ListView):
    model = Empleado
    template_name = 'empleados/empleado_list.html'
    context_object_name = 'object_list'
    paginate_by = 25
    ordering = ['nombre']
    area_filter_field = 'area'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Empleados', 'icono': 'bi-people', 'model_name': 'Empleado',
            'export_url': '/export/Empleado/', 'agregar_url': '/empleados/agregar/',
            'campos': ['id_expediente', 'nombre', 'apellido_1', 'rol', 'tipo', 'estado']
        })
        return context


class EmpleadoCreateView(JefeAreaPermitidoMixin, TemplateView):
    template_name = 'core/form.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Nuevo Empleado', 'model_name': 'Empleado',
            'roles': RolTrabajo.objects.all(), 'areas': Area.objects.all()
        })
        return context
    
    def post(self, request):
        try:
            rol = RolTrabajo.objects.get(id=request.POST.get('rol_trabajo'))
            empleado = Empleado.objects.create(
                id_expediente=request.POST.get('id_expediente'),
                nombre=request.POST.get('nombre'),
                apellido_1=request.POST.get('apellido_1'),
                apellido_2=request.POST.get('apellido_2') or None,
                rol_trabajo=rol,
                es_activo=True
            )
            areas_ids = request.POST.getlist('areas')
            empleado.area.set(Area.objects.filter(id__in=areas_ids))
            messages.success(request, "Empleado creado exitosamente")
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
        return redirect('sistema:empleados')


class EmpleadoEditView(JefeAreaPermitidoMixin, TemplateView):
    template_name = 'core/form_edit.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        empleado = Empleado.objects.get(id=self.kwargs['pk'])
        context.update({
            'titulo': 'Editar Empleado', 'model_name': 'Empleado',
            'obj': empleado, 'roles': RolTrabajo.objects.all(), 'areas': Area.objects.all()
        })
        return context
    
    def post(self, request, pk):
        try:
            empleado = Empleado.objects.get(id=pk)
            empleado.nombre = request.POST.get('nombre')
            empleado.apellido_1 = request.POST.get('apellido_1')
            empleado.apellido_2 = request.POST.get('apellido_2') or None
            empleado.rol_trabajo = RolTrabajo.objects.get(id=request.POST.get('rol_trabajo'))
            areas_ids = request.POST.getlist('areas')
            empleado.area.set(Area.objects.filter(id__in=areas_ids))
            empleado.save()
            messages.success(request, "Empleado actualizado exitosamente")
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
        return redirect('sistema:empleados')


def eliminar_empleado(request, pk):
    try:
        empleado = Empleado.objects.get(id=pk)
        empleado.delete()
        messages.success(request, "Empleado eliminado exitosamente")
    except Exception as e:
        messages.error(request, f"Error al eliminar: {str(e)}")
    return redirect('sistema:empleados')


# ========== ROLES ==========
class RolTrabajoListView(JefeRRHHRequiredMixin, ListView):
    model = RolTrabajo
    template_name = 'core/lista.html'
    context_object_name = 'object_list'
    ordering = ['nombre']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Roles de Trabajo', 'icono': 'bi-briefcase', 'model_name': 'RolTrabajo',
            'export_url': '/export/RolTrabajo/', 'agregar_url': '/roles/agregar/',
            'campos': ['nombre', 'salario_base', 'tipo_empleado', 'cuadro']
        })
        return context


class RolTrabajoCreateView(JefeRRHHRequiredMixin, CreateView):
    model = RolTrabajo
    fields = ['nombre', 'salario_base', 'tipo_empleado', 'cuadro']
    template_name = 'core/form.html'
    success_url = reverse_lazy('sistema:roles')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Nuevo Rol de Trabajo'
        context['model_name'] = 'RolTrabajo'
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Rol creado exitosamente')
        return super().form_valid(form)


class RolTrabajoUpdateView(JefeRRHHRequiredMixin, UpdateView):
    model = RolTrabajo
    fields = ['nombre', 'salario_base', 'tipo_empleado', 'cuadro']
    template_name = 'core/form_edit.html'
    success_url = reverse_lazy('sistema:roles')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Rol de Trabajo'
        context['model_name'] = 'RolTrabajo'
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Rol actualizado exitosamente')
        return super().form_valid(form)


class RolTrabajoDeleteView(JefeRRHHRequiredMixin, DeleteView):
    model = RolTrabajo
    template_name = 'core/confirm_delete.html'
    success_url = reverse_lazy('sistema:roles')
    
    def form_valid(self, form):
        messages.success(self.request, 'Rol eliminado exitosamente')
        return super().form_valid(form)


# ========== ÁREAS ==========
class AreaListView(ListView):
    model = Area
    template_name = 'core/lista.html'
    context_object_name = 'object_list'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Áreas / Departamentos', 'icono': 'bi-building', 'model_name': 'Area',
            'export_url': '/export/Area/', 'agregar_url': '/areas/agregar/',
            'campos': ['nombre_area', 'max_empleados']
        })
        return context


# ========== PERÍODOS ==========
class PeriodoListView(JefeRRHHRequiredMixin, ListView):
    model = AcademicPeriod
    template_name = 'core/lista.html'
    context_object_name = 'object_list'
    ordering = ['-start_date']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Períodos Académicos', 'icono': 'bi-calendar', 'model_name': 'AcademicPeriod',
            'export_url': '/export/AcademicPeriod/', 'agregar_url': '/periodos/agregar/',
            'campos': ['name', 'start_date', 'end_date', 'presupuesto_total']
        })
        return context


class _NormalizarMesPeriodoMixin:
    """Convierte inputs <input type="month"> (YYYY-MM) enviados como
    start_date/end_date en fechas completas antes de que el ModelForm valide:
    start_date → día 1 del mes; end_date → último día del mes."""

    def post(self, request, *args, **kwargs):
        post = request.POST.copy()
        for field, usar_ultimo_dia in (('start_date', False), ('end_date', True)):
            raw = (post.get(field) or '').strip()
            if len(raw) == 7 and raw[4] == '-':
                try:
                    año, mes = int(raw[:4]), int(raw[5:7])
                    dia = calendar.monthrange(año, mes)[1] if usar_ultimo_dia else 1
                    post[field] = f"{año:04d}-{mes:02d}-{dia:02d}"
                except ValueError:
                    pass
        request.POST = post
        return super().post(request, *args, **kwargs)


class PeriodoCreateView(_NormalizarMesPeriodoMixin, JefeRRHHRequiredMixin, CreateView):
    model = AcademicPeriod
    fields = ['name', 'start_date', 'end_date', 'presupuesto_total']
    template_name = 'core/form.html'
    success_url = reverse_lazy('sistema:periodos')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Nuevo Período Académico'
        context['model_name'] = 'AcademicPeriod'
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Período creado exitosamente')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(
            self.request,
            'No se pudo crear el período. Revisa los errores resaltados en el formulario.'
        )
        return super().form_invalid(form)


class PeriodoUpdateView(_NormalizarMesPeriodoMixin, JefeRRHHRequiredMixin, UpdateView):
    model = AcademicPeriod
    fields = ['name', 'start_date', 'end_date', 'presupuesto_total']
    template_name = 'core/form_edit.html'
    success_url = reverse_lazy('sistema:periodos')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Período Académico'
        context['model_name'] = 'AcademicPeriod'
        context['obj'] = self.object
        return context

    def form_valid(self, form):
        messages.success(self.request, 'Período actualizado exitosamente')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(
            self.request,
            'No se pudo actualizar el período. Revisa los errores resaltados en el formulario.'
        )
        return super().form_invalid(form)


class PeriodoDeleteView(JefeRRHHRequiredMixin, DeleteView):
    model = AcademicPeriod
    template_name = 'core/confirm_delete.html'
    success_url = reverse_lazy('sistema:periodos')
    
    def form_valid(self, form):
        messages.success(self.request, 'Período eliminado exitosamente')
        return super().form_valid(form)


# ========== PRESUPUESTOS ==========
class PresupuestoListView(JefeRRHHRequiredMixin, ListView):
    model = PresupuestoMensual
    template_name = 'core/lista.html'
    context_object_name = 'object_list'
    paginate_by = 25
    ordering = ['-academic_period', '-month']

    MESES_ES = [
        (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'),
        (5, 'Mayo'), (6, 'Junio'), (7, 'Julio'), (8, 'Agosto'),
        (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre'),
    ]

    def get_queryset(self):
        qs = super().get_queryset().select_related('academic_period')
        periodo_id = self.request.GET.get('periodo') or ''
        año = self.request.GET.get('año') or ''
        mes = self.request.GET.get('mes') or ''

        if periodo_id.isdigit():
            qs = qs.filter(academic_period_id=int(periodo_id))
        if año.isdigit():
            qs = qs.filter(month__year=int(año))
        if mes.isdigit() and 1 <= int(mes) <= 12:
            qs = qs.filter(month__month=int(mes))
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        años_disponibles = sorted(
            {d.year for d in PresupuestoMensual.objects.dates('month', 'year')},
            reverse=True,
        )
        context.update({
            'titulo': 'Presupuestos Mensuales',
            'icono': 'bi-currency-dollar',
            'model_name': 'PresupuestoMensual',
            'export_url': '/export/PresupuestoMensual/',
            'campos': ['academic_period', 'mes', 'presupuesto_asignadoFSP', 'presupuesto_ejecutadoFSE'],
            'periodos_disponibles': AcademicPeriod.objects.order_by('-start_date'),
            'años_disponibles': años_disponibles,
            'meses_disponibles': self.MESES_ES,
            'filtro_periodo': self.request.GET.get('periodo', ''),
            'filtro_año': self.request.GET.get('año', ''),
            'filtro_mes': self.request.GET.get('mes', ''),
        })
        return context


class PresupuestoCreateView(JefeRRHHRequiredMixin, CreateView):
    model = PresupuestoMensual
    fields = ['academic_period', 'month', 'presupuesto_asignadoFSP', 'presupuesto_ejecutadoFSE']
    template_name = 'core/form.html'
    success_url = reverse_lazy('sistema:presupuestos')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Nuevo Presupuesto Mensual'
        context['model_name'] = 'PresupuestoMensual'
        context['periodos'] = AcademicPeriod.objects.all()
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Presupuesto creado exitosamente')
        return super().form_valid(form)


class PresupuestoUpdateView(JefeRRHHRequiredMixin, UpdateView):
    model = PresupuestoMensual
    fields = ['academic_period', 'month', 'presupuesto_asignadoFSP', 'presupuesto_ejecutadoFSE']
    template_name = 'core/form_edit.html'
    success_url = reverse_lazy('sistema:presupuestos')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Presupuesto Mensual'
        context['model_name'] = 'PresupuestoMensual'
        context['periodos'] = AcademicPeriod.objects.all()
        context['obj'] = self.object
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Presupuesto actualizado exitosamente')
        return super().form_valid(form)


class PresupuestoDeleteView(JefeRRHHRequiredMixin, DeleteView):
    model = PresupuestoMensual
    template_name = 'core/confirm_delete.html'
    success_url = reverse_lazy('sistema:presupuestos')
    
    def form_valid(self, form):
        messages.success(self.request, 'Presupuesto eliminado exitosamente')
        return super().form_valid(form)


# ========== SOBRECARGAS ==========
class SobrecargaListView(ListView):
    model = Sobrecarga
    template_name = 'core/lista.html'
    context_object_name = 'object_list'
    paginate_by = 25

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Sobrecargas', 'icono': 'bi-clock-history', 'model_name': 'Sobrecarga',
            'export_url': '/export/Sobrecarga/',
            'campos': ['empleado', 'thp', 'hsp']
        })
        return context


# ========== SOBRESFUERZOS ==========
class SobresfuerzoListView(ListView):
    model = Sobresfuerzo
    template_name = 'core/lista.html'
    context_object_name = 'object_list'
    paginate_by = 25

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Sobresfuerzos', 'icono': 'bi-star', 'model_name': 'Sobresfuerzo',
            'export_url': '/export/Sobresfuerzo/',
            'campos': ['empleado', 'tp', 'ca']
        })
        return context