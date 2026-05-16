from django.shortcuts import render, redirect
from django.views.generic import ListView, DetailView, TemplateView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.http import HttpResponse
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.core.exceptions import ValidationError
from datetime import datetime
from decimal import Decimal, InvalidOperation
import calendar
import pandas as pd

from apps.empleados.models import Empleado, RolTrabajo
from apps.areas.models import Area
from apps.academicos.models import AcademicPeriod, PresupuestoMensual
from apps.calculo_salarial.models import Sobrecarga, Sobresfuerzo
from apps.users.decorators import JefeRRHHRequiredMixin, JefeAreaPermitidoMixin, FiltrarPorAreaMixin, requiere_jefe_rrhh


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
        # Solo sobrecargas de empleados DOCENTES (regla de negocio).
        datos = (
            Sobrecarga.objects
            .select_related('empleado', 'empleado__rol_trabajo', 'mensual')
            .filter(empleado__rol_trabajo__tipo_empleado='DOCENTE')
        )
        df = pd.DataFrame([{
            'Empleado': s.empleado.nombre_completo() if s.empleado else '',
            'Expediente': s.empleado.id_expediente if s.empleado else '',
            'Rol': s.empleado.rol_trabajo.nombre if s.empleado else '',
            'Mes': s.mensual.month.strftime('%B %Y').capitalize() if s.mensual else '',
            'Total Horas (THP)': float(s.thp),
            'Horas Sobrecarga (HSP)': float(s.hsp),
            'Tarifa Horaria (THC)': float(s.thc),
            'Salario a Cobrar (TPP)': float(s.tpp),
        } for s in datos])
    elif model_name == 'Sobresfuerzo':
        # Solo sobresfuerzos de empleados NO DOCENTES (regla de negocio).
        datos = (
            Sobresfuerzo.objects
            .select_related('empleado', 'empleado__rol_trabajo', 'mensual')
            .filter(empleado__rol_trabajo__tipo_empleado='NO_DOCENTE')
        )
        df = pd.DataFrame([{
            'Empleado': s.empleado.nombre_completo() if s.empleado else '',
            'Expediente': s.empleado.id_expediente if s.empleado else '',
            'Rol': s.empleado.rol_trabajo.nombre if s.empleado else '',
            'Mes': s.mensual.month.strftime('%B %Y').capitalize() if s.mensual else '',
            'Indicador 1': s.indicador1,
            'Indicador 2': s.indicador2,
            'Indicador 3': s.indicador3,
            'Indicador 4': s.indicador4,
            'Total Puntos (TP)': s.tp,
            'Cuantía Máxima': float(s.c_maxima),
            'Salario a Cobrar (CA)': float(s.ca),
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
    context_object_name = 'empleados'
    paginate_by = 10
    ordering = ['apellido_1', 'apellido_2', 'nombre']
    area_filter_field = 'area'

    def get_queryset(self):
        # FiltrarPorAreaMixin ya restringe a las áreas del usuario si es jefe de área.
        qs = super().get_queryset().select_related('rol_trabajo').prefetch_related('area')

        search = self.request.GET.get('search', '').strip()
        if search:
            qs = qs.filter(
                Q(nombre__icontains=search)
                | Q(apellido_1__icontains=search)
                | Q(apellido_2__icontains=search)
                | Q(id_expediente__icontains=search)
                | Q(rol_trabajo__nombre__icontains=search)
            )

        estado = self.request.GET.get('estado', 'activos')
        if estado == 'activos':
            qs = qs.filter(es_activo=True)
        elif estado == 'inactivos':
            qs = qs.filter(es_activo=False)
        # estado == '' (Todos) → no filtra por activo/inactivo

        tipo = self.request.GET.get('tipo_empleado', '').strip()
        if tipo in ('DOCENTE', 'NO_DOCENTE'):
            qs = qs.filter(rol_trabajo__tipo_empleado=tipo)

        area_id = self.request.GET.get('area', '').strip()
        if area_id.isdigit():
            qs = qs.filter(area__id=int(area_id))

        return qs.distinct().order_by('apellido_1', 'apellido_2', 'nombre')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Flags de permisos (mismo patrón que AreaListView).
        es_superuser = user.is_superuser
        es_jefe_rrhh = False
        es_jefe_area = False
        areas_permitidas = Area.objects.none()
        if hasattr(user, 'profile'):
            es_jefe_rrhh = bool(user.profile.es_jefe_rrhh)
            es_jefe_area = bool(user.profile.es_jefe_area)
            if es_jefe_area and not es_jefe_rrhh:
                areas_permitidas = user.profile.areas_asignadas.all()

        # Opciones del filtro "Área": jefes RRHH/super ven todas, jefes de área solo las suyas.
        if es_superuser or es_jefe_rrhh:
            areas_filtro = Area.objects.all().order_by('nombre_area')
        else:
            areas_filtro = areas_permitidas.order_by('nombre_area')

        context.update({
            'titulo': 'Empleados',
            'icono': 'bi-people',
            'model_name': 'Empleado',
            # Flags de permisos para el template
            'es_jefe_rrhh': es_superuser or es_jefe_rrhh,
            'es_jefe_area': es_jefe_area and not (es_superuser or es_jefe_rrhh),
            'areas_permitidas': areas_permitidas,
            # Datos para los selects de filtro
            'areas': areas_filtro,
            'tipos_empleado': RolTrabajo.TIPO_EMPLEADO_CHOICES,
            # Valores actuales de los filtros (para mantener seleccionados)
            'search_query': self.request.GET.get('search', ''),
            'estado_filter': self.request.GET.get('estado', 'activos'),
            'tipo_empleado_filter': self.request.GET.get('tipo_empleado', ''),
            'area_filter': self.request.GET.get('area', ''),
        })
        return context


class EmpleadoDetailView(JefeAreaPermitidoMixin, DetailView):
    """Detalle de un empleado (lectura). Restringe el acceso por área:
    si el usuario es Jefe de Área solo puede abrir empleados de sus áreas
    asignadas; en caso contrario, 404."""
    model = Empleado
    template_name = 'empleados/empleado_detail.html'
    context_object_name = 'empleado'

    def get_queryset(self):
        qs = (
            Empleado.objects
            .select_related('rol_trabajo')
            .prefetch_related('area')
        )
        user = self.request.user
        if user.is_superuser:
            return qs
        if not hasattr(user, 'profile'):
            return qs.none()
        if user.profile.es_jefe_rrhh:
            return qs
        if user.profile.es_jefe_area:
            areas_ids = user.profile.areas_asignadas.values_list('id', flat=True)
            return qs.filter(area__id__in=areas_ids).distinct()
        return qs.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        es_superuser = user.is_superuser
        es_jefe_rrhh = hasattr(user, 'profile') and user.profile.es_jefe_rrhh
        es_jefe_area = hasattr(user, 'profile') and user.profile.es_jefe_area
        context.update({
            'es_jefe_rrhh': es_superuser or es_jefe_rrhh,
            'es_jefe_area': es_jefe_area and not (es_superuser or es_jefe_rrhh),
        })
        return context


class EmpleadoCreateView(JefeRRHHRequiredMixin, TemplateView):
    template_name = 'core/form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Nuevo Empleado', 'model_name': 'Empleado',
            'roles': RolTrabajo.objects.all(), 'areas': Area.objects.all()
        })
        return context

    def post(self, request):
        id_expediente = (request.POST.get('id_expediente') or '').strip()
        nombre = (request.POST.get('nombre') or '').strip()
        apellido_1 = (request.POST.get('apellido_1') or '').strip()
        apellido_2 = (request.POST.get('apellido_2') or '').strip() or None
        rol_id = (request.POST.get('rol_trabajo') or '').strip()

        if not id_expediente or not nombre or not apellido_1:
            messages.error(request, "Faltan campos obligatorios: ID Expediente, Nombre y Primer Apellido.")
            return redirect('sistema:agregar_Empleado')

        if not rol_id.isdigit():
            messages.error(request, "Debes seleccionar un Rol de Trabajo.")
            return redirect('sistema:agregar_Empleado')

        if Empleado.objects.filter(id_expediente=id_expediente).exists():
            messages.error(request, f"Ya existe un empleado con el ID Expediente '{id_expediente}'.")
            return redirect('sistema:agregar_Empleado')

        rol = RolTrabajo.objects.filter(id=int(rol_id)).first()
        if rol is None:
            messages.error(request, "El rol seleccionado no existe.")
            return redirect('sistema:agregar_Empleado')

        try:
            empleado = Empleado.objects.create(
                id_expediente=id_expediente,
                nombre=nombre,
                apellido_1=apellido_1,
                apellido_2=apellido_2,
                rol_trabajo=rol,
                es_activo=True,
            )
            areas_ids = [int(a) for a in request.POST.getlist('areas') if a.isdigit()]
            if areas_ids:
                empleado.area.set(Area.objects.filter(id__in=areas_ids))
            messages.success(request, "Empleado creado exitosamente.")
        except Exception as e:
            messages.error(request, f"Error al crear el empleado: {e}")
            return redirect('sistema:agregar_Empleado')
        return redirect('sistema:empleados')


class EmpleadoEditView(JefeRRHHRequiredMixin, TemplateView):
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
        empleado = Empleado.objects.filter(id=pk).first()
        if empleado is None:
            messages.error(request, "El empleado no existe.")
            return redirect('sistema:empleados')

        nombre = (request.POST.get('nombre') or '').strip()
        apellido_1 = (request.POST.get('apellido_1') or '').strip()
        rol_id = (request.POST.get('rol_trabajo') or '').strip()

        if not nombre or not apellido_1:
            messages.error(request, "Nombre y Primer Apellido son obligatorios.")
            return redirect('sistema:editar_Empleado', pk=pk)

        if not rol_id.isdigit():
            messages.error(request, "Debes seleccionar un Rol de Trabajo.")
            return redirect('sistema:editar_Empleado', pk=pk)

        rol = RolTrabajo.objects.filter(id=int(rol_id)).first()
        if rol is None:
            messages.error(request, "El rol seleccionado no existe.")
            return redirect('sistema:editar_Empleado', pk=pk)

        try:
            empleado.nombre = nombre
            empleado.apellido_1 = apellido_1
            empleado.apellido_2 = (request.POST.get('apellido_2') or '').strip() or None
            empleado.rol_trabajo = rol
            empleado.save()
            areas_ids = [int(a) for a in request.POST.getlist('areas') if a.isdigit()]
            empleado.area.set(Area.objects.filter(id__in=areas_ids))
            messages.success(request, "Empleado actualizado exitosamente.")
        except Exception as e:
            messages.error(request, f"Error al actualizar: {e}")
            return redirect('sistema:editar_Empleado', pk=pk)
        return redirect('sistema:empleados')


@requiere_jefe_rrhh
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
    paginate_by = 10
    ordering = ['nombre']

    def get_queryset(self):
        qs = super().get_queryset()
        search = (self.request.GET.get('search') or '').strip()
        if search:
            qs = qs.filter(nombre__icontains=search)
        tipo = (self.request.GET.get('tipo_empleado') or '').strip()
        if tipo in ('DOCENTE', 'NO_DOCENTE'):
            qs = qs.filter(tipo_empleado=tipo)
        cuadro = (self.request.GET.get('cuadro') or '').strip()
        if cuadro == 'si':
            qs = qs.filter(cuadro=True)
        elif cuadro == 'no':
            qs = qs.filter(cuadro=False)
        return qs.order_by('nombre')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Roles de Trabajo',
            'icono': 'bi-briefcase',
            'model_name': 'RolTrabajo',
            'export_url': '/export/RolTrabajo/',
            'agregar_url': '/roles/agregar/',
            'campos': ['nombre', 'salario_base', 'tipo_empleado', 'cuadro'],
            'search_query': self.request.GET.get('search', ''),
            'tipo_empleado_filter': self.request.GET.get('tipo_empleado', ''),
            'cuadro_filter': self.request.GET.get('cuadro', ''),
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
    paginate_by = 10
    ordering = ['-start_date']

    def get_queryset(self):
        from datetime import date
        qs = super().get_queryset()

        search = (self.request.GET.get('search') or '').strip()
        if search:
            qs = qs.filter(name__icontains=search)

        estado = (self.request.GET.get('estado') or '').strip()
        today = date.today()
        if estado == 'activo':
            qs = qs.filter(start_date__lte=today, end_date__gte=today)
        elif estado == 'pendiente':
            qs = qs.filter(start_date__gt=today)
        elif estado == 'finalizado':
            qs = qs.filter(end_date__lt=today)

        return qs.order_by('-start_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Períodos Académicos',
            'icono': 'bi-calendar',
            'model_name': 'AcademicPeriod',
            'export_url': '/export/AcademicPeriod/',
            'agregar_url': '/periodos/agregar/',
            'campos': ['name', 'start_date', 'end_date', 'presupuesto_total'],
            'search_query': self.request.GET.get('search', ''),
            'estado_filter': self.request.GET.get('estado', ''),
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
        try:
            with transaction.atomic():
                response = super().form_valid(form)
            messages.success(self.request, 'Período creado exitosamente')
            return response
        except ValidationError as e:
            for field, errors in e.message_dict.items():
                for error in errors:
                    form.add_error(field, error)
                    messages.error(self.request, error)
            return self.form_invalid(form)

    def form_invalid(self, form):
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
        try:
            with transaction.atomic():
                response = super().form_valid(form)
            messages.success(self.request, 'Período actualizado exitosamente')
            return response
        except ValidationError as e:
            for field, errors in e.message_dict.items():
                for error in errors:
                    form.add_error(field, error)
                    messages.error(self.request, error)
            return self.form_invalid(form)

    def form_invalid(self, form):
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
    paginate_by = 10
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
    # academic_period y month se excluyen a propósito: el usuario no puede
    # cambiarlos al editar (es un editar, no un crear).
    fields = ['presupuesto_asignadoFSP', 'presupuesto_ejecutadoFSE']
    template_name = 'core/form_edit.html'
    success_url = reverse_lazy('sistema:presupuestos')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        otros_meses = (
            PresupuestoMensual.objects
            .filter(academic_period=self.object.academic_period)
            .exclude(pk=self.object.pk)
            .order_by('month')
        )
        context.update({
            'titulo': 'Editar Presupuesto Mensual',
            'model_name': 'PresupuestoMensual',
            'obj': self.object,
            'meses_compensables': otros_meses,
        })
        # Si venimos de un POST con error, conservar los valores que el usuario
        # acababa de introducir (el form de Django no los preserva bien en este flujo).
        if self.request.method == 'POST':
            context['valor_fsp_post'] = self.request.POST.get('presupuesto_asignadoFSP') or None
            context['valor_fse_post'] = self.request.POST.get('presupuesto_ejecutadoFSE') or None
            context['mes_compensador_post'] = self.request.POST.get('mes_compensador') or None
        return context

    def _parse_decimal(self, raw):
        try:
            return Decimal(str(raw).strip())
        except (InvalidOperation, AttributeError, TypeError):
            return None

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        fsp_anterior = self.object.presupuesto_asignadoFSP

        fsp_nuevo = self._parse_decimal(request.POST.get('presupuesto_asignadoFSP'))
        fse_nuevo = self._parse_decimal(request.POST.get('presupuesto_ejecutadoFSE'))

        if fsp_nuevo is None or fse_nuevo is None:
            messages.error(request, 'Los valores de presupuesto deben ser numéricos.')
            return self.render_to_response(self.get_context_data())

        fsp_nuevo = fsp_nuevo.quantize(Decimal('0.01'))
        fse_nuevo = fse_nuevo.quantize(Decimal('0.01'))
        delta = fsp_nuevo - fsp_anterior

        # Caso simple: el FSP no cambió → flujo normal de UpdateView.
        if delta == 0:
            return super().post(request, *args, **kwargs)

        # FSP cambió → requiere compensación en otro mes del mismo período.
        mes_comp_id = (request.POST.get('mes_compensador') or '').strip()
        if not mes_comp_id.isdigit():
            messages.error(
                request,
                'El FSP cambió: debes seleccionar un mes compensador para mantener '
                'el presupuesto total del período intacto.'
            )
            return self.render_to_response(self.get_context_data())

        try:
            compensador = PresupuestoMensual.objects.get(
                pk=int(mes_comp_id),
                academic_period=self.object.academic_period,
            )
        except PresupuestoMensual.DoesNotExist:
            messages.error(
                request,
                'El mes compensador no pertenece a este período académico.'
            )
            return self.render_to_response(self.get_context_data())

        if compensador.pk == self.object.pk:
            messages.error(request, 'El mes compensador debe ser distinto al mes editado.')
            return self.render_to_response(self.get_context_data())

        fsp_comp_nuevo = (compensador.presupuesto_asignadoFSP - delta).quantize(Decimal('0.01'))

        if fsp_comp_nuevo < 0:
            messages.error(
                request,
                f'No se puede aplicar la transferencia: el FSP del mes compensador '
                f'quedaría negativo (${fsp_comp_nuevo:,.2f}). Reduce el cambio o elige otro mes.'
            )
            return self.render_to_response(self.get_context_data())

        if fsp_comp_nuevo < compensador.presupuesto_ejecutadoFSE:
            messages.error(
                request,
                f'No se puede aplicar la transferencia: el mes compensador '
                f'"{compensador.month.strftime("%B %Y").capitalize()}" tiene un FSE '
                f'de ${compensador.presupuesto_ejecutadoFSE:,.2f} y su FSP quedaría '
                f'en ${fsp_comp_nuevo:,.2f} (rompería la regla FSE ≤ FSP). '
                f'Elige otro mes con más holgura.'
            )
            return self.render_to_response(self.get_context_data())

        # Aplicar ambos cambios en una transacción atómica.
        # Usamos save() (no update()) para que se ejecuten las validaciones del modelo
        # (FSE ≤ FSP por mes y Σ(FSE) ≤ presupuesto_total a nivel agregado).
        try:
            with transaction.atomic():
                self.object.presupuesto_asignadoFSP = fsp_nuevo
                self.object.presupuesto_ejecutadoFSE = fse_nuevo
                self.object.save()

                compensador.presupuesto_asignadoFSP = fsp_comp_nuevo
                compensador.save()
        except Exception as e:
            messages.error(request, f'No se pudo guardar la transferencia: {e}')
            return self.render_to_response(self.get_context_data())

        signo = '+' if delta > 0 else '−'
        messages.success(
            request,
            f'Transferencia aplicada: {signo}${abs(delta):,.2f} del mes '
            f'"{compensador.month.strftime("%B %Y").capitalize()}" hacia '
            f'"{self.object.month.strftime("%B %Y").capitalize()}".'
        )
        return redirect(self.success_url)

    def form_valid(self, form):
        messages.success(self.request, 'Presupuesto actualizado exitosamente')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(
            self.request,
            'No se pudo actualizar el presupuesto. Revisa los errores resaltados.'
        )
        return super().form_invalid(form)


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
    paginate_by = 10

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
    paginate_by = 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Sobresfuerzos', 'icono': 'bi-star', 'model_name': 'Sobresfuerzo',
            'export_url': '/export/Sobresfuerzo/',
            'campos': ['empleado', 'tp', 'ca']
        })
        return context