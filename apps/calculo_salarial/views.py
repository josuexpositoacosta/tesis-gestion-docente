# apps/sobrecargas/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import (
    ListView, DetailView, CreateView, UpdateView, DeleteView, View,
)
from django.urls import reverse_lazy, reverse
from django.contrib import messages
from django.db.models import Q
from .models import Sobrecarga, Sobresfuerzo
from .forms import SobrecargaForm, SobresfuerzoForm
from apps.empleados.models import Empleado
from apps.users.decorators import (
    JefeAreaPermitidoMixin,
    FiltrarPorAreaMixin,
    CalculadoraSobrecargaRequiredMixin,
)

# Vistas para Sobrecarga
class SobrecargaListView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, ListView):
    model = Sobrecarga
    template_name = 'sobrecargas/sobrecarga_list.html'
    context_object_name = 'sobrecargas'
    paginate_by = 10
    area_through_empleado = True  # Filtrar por empleado__area
    
    def get_queryset(self):
        # El FiltrarPorAreaMixin ya aplica el filtro base
        queryset = super().get_queryset()
        queryset = queryset.select_related('empleado', 'mensual', 'empleado__rol_trabajo')

        # Solo sobrecargas de empleados DOCENTES (regla de negocio).
        queryset = queryset.filter(empleado__rol_trabajo__tipo_empleado='DOCENTE')

        # Búsqueda
        search = (self.request.GET.get('search') or '').strip()
        if search:
            queryset = queryset.filter(
                Q(empleado__nombre__icontains=search)
                | Q(empleado__apellido_1__icontains=search)
                | Q(empleado__apellido_2__icontains=search)
                | Q(empleado__id_expediente__icontains=search)
                | Q(empleado__rol_trabajo__nombre__icontains=search)
            )

        # Filtro: mes
        mes_id = (self.request.GET.get('mes') or '').strip()
        if mes_id.isdigit():
            queryset = queryset.filter(mensual_id=int(mes_id))

        # Filtro: área
        area_id = (self.request.GET.get('area') or '').strip()
        if area_id.isdigit():
            queryset = queryset.filter(empleado__area__id=int(area_id))

        # Filtro: rol de trabajo
        rol_id = (self.request.GET.get('rol') or '').strip()
        if rol_id.isdigit():
            queryset = queryset.filter(empleado__rol_trabajo_id=int(rol_id))

        # Filtro: estado (con/sin sobrecarga). Como hsp es @property, no se
        # puede usar en .filter() — pero podemos aproximarlo por THP.
        # THP > 114 (no cuadro) o THP > 57 (cuadro) garantiza HSP > 0.
        estado = (self.request.GET.get('estado') or '').strip()
        if estado in ('con', 'sin'):
            # Resolveremos en Python después porque depende de es_cuadro por fila.
            queryset = list(queryset.distinct().order_by(
                '-mensual__month', 'empleado__apellido_1'
            ))
            if estado == 'con':
                queryset = [s for s in queryset if s.hsp > 0]
            else:
                queryset = [s for s in queryset if s.hsp == 0]
            return queryset

        return queryset.distinct().order_by('-mensual__month', 'empleado__apellido_1')

    def get_context_data(self, **kwargs):
        from apps.academicos.models import PresupuestoMensual
        from apps.empleados.models import RolTrabajo
        from apps.areas.models import Area

        context = super().get_context_data(**kwargs)
        # Áreas disponibles para el usuario
        user = self.request.user
        if user.is_superuser or (hasattr(user, 'profile') and user.profile.es_jefe_rrhh):
            areas_filtro = Area.objects.all().order_by('nombre_area')
        elif hasattr(user, 'profile') and user.profile.es_jefe_area:
            areas_filtro = user.profile.areas_asignadas.all().order_by('nombre_area')
        else:
            areas_filtro = Area.objects.none()

        context.update({
            'search_query': self.request.GET.get('search', ''),
            'mes_filter': self.request.GET.get('mes', ''),
            'area_filter': self.request.GET.get('area', ''),
            'rol_filter': self.request.GET.get('rol', ''),
            'estado_filter': self.request.GET.get('estado', ''),
            'meses': PresupuestoMensual.objects.all().order_by('-month'),
            'areas': areas_filtro,
            'roles': RolTrabajo.objects.filter(tipo_empleado='DOCENTE').order_by('nombre'),
        })
        return context

class SobrecargaDetailView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, DetailView):
    model = Sobrecarga
    template_name = 'sobrecargas/sobrecarga_detail.html'
    context_object_name = 'sobrecarga'
    area_through_empleado = True

    def get_queryset(self):
        queryset = super().get_queryset()
        return (
            queryset
            .select_related('empleado', 'mensual', 'empleado__rol_trabajo')
            .filter(empleado__rol_trabajo__tipo_empleado='DOCENTE')
        )

def _mensaje_recalculo_sobrecarga(request, sobrecarga, accion='actualizada'):
    """Después de crear/actualizar una sobrecarga, informa al usuario que TODOS
    los TPP del mes se recalcularon automáticamente (porque dependen del FSN
    que suma a todos los empleados del mes)."""
    mes = sobrecarga.mensual
    nombre_mes = mes.month.strftime('%B %Y').capitalize()
    total_mes = Sobrecarga.objects.filter(
        mensual=mes,
        empleado__rol_trabajo__tipo_empleado='DOCENTE',
    ).count()
    messages.success(
        request,
        f'✅ Sobrecarga de {sobrecarga.empleado.nombre_completo()} {accion}. '
        f'Los TPP de los {total_mes} docentes con sobrecarga en {nombre_mes} '
        f'se han recalculado automáticamente.'
    )


class SobrecargaCreateView(JefeAreaPermitidoMixin, CreateView):
    model = Sobrecarga
    form_class = SobrecargaForm
    template_name = 'sobrecargas/sobrecarga_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        _mensaje_recalculo_sobrecarga(self.request, self.object, accion='creada')
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

    def get_success_url(self):
        # Redirige al listado filtrado por el mes para que el usuario vea
        # cómo se actualizaron los demás empleados.
        return f"{reverse('sistema:sobrecargas')}?mes={self.object.mensual_id}"

class SobrecargaUpdateView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, UpdateView):
    model = Sobrecarga
    form_class = SobrecargaForm
    template_name = 'sobrecargas/sobrecarga_form.html'
    area_through_empleado = True

    def test_func(self):
        user = self.request.user
        if user.is_superuser:
            return True
        if not hasattr(user, 'profile'):
            return False
        if user.profile.es_jefe_area:
            return user.profile.areas_asignadas.count() > 0
        return False

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_queryset(self):
        # Solo permite editar sobrecargas de docentes.
        return super().get_queryset().filter(empleado__rol_trabajo__tipo_empleado='DOCENTE')

    def form_valid(self, form):
        response = super().form_valid(form)
        _mensaje_recalculo_sobrecarga(self.request, self.object, accion='actualizada')
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

    def get_success_url(self):
        return f"{reverse('sistema:sobrecargas')}?mes={self.object.mensual_id}"

class SobrecargaDeleteView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, DeleteView):
    model = Sobrecarga
    template_name = 'sobrecargas/sobrecarga_confirm_delete.html'
    success_url = reverse_lazy('sistema:sobrecargas')
    area_through_empleado = True

    def test_func(self):
        user = self.request.user
        if user.is_superuser:
            return True
        if not hasattr(user, 'profile'):
            return False
        return user.profile.es_jefe_rrhh

    def get_queryset(self):
        return super().get_queryset().filter(empleado__rol_trabajo__tipo_empleado='DOCENTE')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Sobrecarga eliminada exitosamente.')
        return super().delete(request, *args, **kwargs)
    
    # Continuación de apps/sobrecargas/views.py
# Vistas para Sobresfuerzo
class SobresfuerzoListView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, ListView):
    model = Sobresfuerzo
    template_name = 'sobrecargas/sobresfuerzo_list.html'
    context_object_name = 'sobresfuerzos'
    paginate_by = 10
    area_through_empleado = True  # Filtrar por empleado__area

    def get_queryset(self):
        # El FiltrarPorAreaMixin ya aplica el filtro base
        queryset = super().get_queryset()
        queryset = queryset.select_related('empleado', 'mensual', 'empleado__rol_trabajo')

        # Solo sobresfuerzos de empleados NO DOCENTES (regla de negocio).
        queryset = queryset.filter(empleado__rol_trabajo__tipo_empleado='NO_DOCENTE')

        # Búsqueda
        search = (self.request.GET.get('search') or '').strip()
        if search:
            queryset = queryset.filter(
                Q(empleado__nombre__icontains=search)
                | Q(empleado__apellido_1__icontains=search)
                | Q(empleado__apellido_2__icontains=search)
                | Q(empleado__id_expediente__icontains=search)
                | Q(empleado__rol_trabajo__nombre__icontains=search)
            )

        # Filtro: mes
        mes_id = (self.request.GET.get('mes') or '').strip()
        if mes_id.isdigit():
            queryset = queryset.filter(mensual_id=int(mes_id))

        # Filtro: área
        area_id = (self.request.GET.get('area') or '').strip()
        if area_id.isdigit():
            queryset = queryset.filter(empleado__area__id=int(area_id))

        # Filtro: rol
        rol_id = (self.request.GET.get('rol') or '').strip()
        if rol_id.isdigit():
            queryset = queryset.filter(empleado__rol_trabajo_id=int(rol_id))

        # Filtro: rango de puntos (suma de los 4 indicadores)
        from django.db.models import F
        puntos = (self.request.GET.get('puntos') or '').strip()
        if puntos:
            # 'sin' (0), 'bajo' (1-59), 'medio' (60-79), 'alto' (80+)
            queryset = queryset.annotate(
                _total_pts=F('indicador1') + F('indicador2') + F('indicador3') + F('indicador4')
            )
            if puntos == 'sin':
                queryset = queryset.filter(_total_pts=0)
            elif puntos == 'bajo':
                queryset = queryset.filter(_total_pts__gt=0, _total_pts__lt=60)
            elif puntos == 'medio':
                queryset = queryset.filter(_total_pts__gte=60, _total_pts__lt=80)
            elif puntos == 'alto':
                queryset = queryset.filter(_total_pts__gte=80)

        return queryset.distinct().order_by('-mensual__month', 'empleado__apellido_1')

    def get_context_data(self, **kwargs):
        from apps.academicos.models import PresupuestoMensual
        from apps.empleados.models import RolTrabajo
        from apps.areas.models import Area

        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_superuser or (hasattr(user, 'profile') and user.profile.es_jefe_rrhh):
            areas_filtro = Area.objects.all().order_by('nombre_area')
        elif hasattr(user, 'profile') and user.profile.es_jefe_area:
            areas_filtro = user.profile.areas_asignadas.all().order_by('nombre_area')
        else:
            areas_filtro = Area.objects.none()

        context.update({
            'search_query': self.request.GET.get('search', ''),
            'mes_filter': self.request.GET.get('mes', ''),
            'area_filter': self.request.GET.get('area', ''),
            'rol_filter': self.request.GET.get('rol', ''),
            'puntos_filter': self.request.GET.get('puntos', ''),
            'meses': PresupuestoMensual.objects.all().order_by('-month'),
            'areas': areas_filtro,
            'roles': RolTrabajo.objects.filter(tipo_empleado='NO_DOCENTE').order_by('nombre'),
        })
        return context

class SobresfuerzoDetailView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, DetailView):
    model = Sobresfuerzo
    template_name = 'sobrecargas/sobresfuerzo_detail.html'
    context_object_name = 'sobresfuerzo'
    area_through_empleado = True

    def get_queryset(self):
        queryset = super().get_queryset()
        return (
            queryset
            .select_related('empleado', 'mensual', 'empleado__rol_trabajo')
            .filter(empleado__rol_trabajo__tipo_empleado='NO_DOCENTE')
        )

def _mensaje_recalculo_sobresfuerzo(request, sobresfuerzo, accion='actualizado'):
    """Después de crear/actualizar un sobresfuerzo, informa al usuario que TODOS
    los CA del mes se recalcularon automáticamente (porque dependen del PA que
    se calcula sobre el conjunto del mes)."""
    mes = sobresfuerzo.mensual
    nombre_mes = mes.month.strftime('%B %Y').capitalize()
    total_mes = Sobresfuerzo.objects.filter(
        mensual=mes,
        empleado__rol_trabajo__tipo_empleado='NO_DOCENTE',
    ).count()
    messages.success(
        request,
        f'✅ Sobresfuerzo de {sobresfuerzo.empleado.nombre_completo()} {accion}. '
        f'Las cuantías ajustadas (CA) de los {total_mes} no docentes con '
        f'sobresfuerzo en {nombre_mes} se han recalculado automáticamente.'
    )


class SobresfuerzoCreateView(JefeAreaPermitidoMixin, CreateView):
    model = Sobresfuerzo
    form_class = SobresfuerzoForm
    template_name = 'sobrecargas/sobresfuerzo_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        _mensaje_recalculo_sobresfuerzo(self.request, self.object, accion='creado')
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

    def get_success_url(self):
        return f"{reverse('sistema:sobresfuerzos')}?mes={self.object.mensual_id}"

class SobresfuerzoUpdateView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, UpdateView):
    model = Sobresfuerzo
    form_class = SobresfuerzoForm
    template_name = 'sobrecargas/sobresfuerzo_form.html'
    area_through_empleado = True

    def test_func(self):
        user = self.request.user
        if user.is_superuser:
            return True
        if not hasattr(user, 'profile'):
            return False
        if user.profile.es_jefe_area:
            return user.profile.areas_asignadas.count() > 0
        return False

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_queryset(self):
        return super().get_queryset().filter(empleado__rol_trabajo__tipo_empleado='NO_DOCENTE')

    def form_valid(self, form):
        response = super().form_valid(form)
        _mensaje_recalculo_sobresfuerzo(self.request, self.object, accion='actualizado')
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

    def get_success_url(self):
        return f"{reverse('sistema:sobresfuerzos')}?mes={self.object.mensual_id}"

class SobresfuerzoDeleteView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, DeleteView):
    model = Sobresfuerzo
    template_name = 'sobrecargas/sobresfuerzo_confirm_delete.html'
    success_url = reverse_lazy('sistema:sobresfuerzos')
    area_through_empleado = True

    def test_func(self):
        user = self.request.user
        if user.is_superuser:
            return True
        if not hasattr(user, 'profile'):
            return False
        return user.profile.es_jefe_rrhh

    def get_queryset(self):
        return super().get_queryset().filter(empleado__rol_trabajo__tipo_empleado='NO_DOCENTE')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Sobresfuerzo eliminado exitosamente.')
        return super().delete(request, *args, **kwargs)


# ===========================================================
# CALCULADORA DE SOBRECARGA DEL MES
# ===========================================================

def _empleados_sin_modelo_para_usuario(user, mes, ModeloClase, tipo_empleado=None):
    """Versión genérica: empleados activos del área permitida que NO tienen
    aún un registro del modelo dado (Sobrecarga o Sobresfuerzo) para el mes.

    Si se pasa `tipo_empleado` ('DOCENTE' o 'NO_DOCENTE'), filtra adicionalmente
    por ese tipo de rol — útil para que sobrecarga solo aplique a docentes y
    sobresfuerzo solo a no docentes (regla de negocio del cliente)."""
    if mes is None:
        return Empleado.objects.none()
    ids_con_registro = ModeloClase.objects.filter(mensual=mes).values_list(
        'empleado_id', flat=True
    )
    qs = (
        Empleado.objects
        .filter(es_activo=True)
        .exclude(id__in=ids_con_registro)
        .select_related('rol_trabajo')
    )
    if tipo_empleado in ('DOCENTE', 'NO_DOCENTE'):
        qs = qs.filter(rol_trabajo__tipo_empleado=tipo_empleado)
    if user.is_superuser:
        return qs.order_by('apellido_1', 'apellido_2', 'nombre')
    if hasattr(user, 'profile'):
        if user.profile.es_jefe_rrhh:
            return qs.order_by('apellido_1', 'apellido_2', 'nombre')
        if user.profile.es_jefe_area:
            areas_ids = user.profile.areas_asignadas.values_list('id', flat=True)
            return qs.filter(area__id__in=areas_ids).distinct().order_by(
                'apellido_1', 'apellido_2', 'nombre'
            )
    return qs.order_by('apellido_1', 'apellido_2', 'nombre')


def _empleados_sin_sobrecarga_para_usuario(user, mes):
    """Empleados DOCENTES activos sin Sobrecarga para el mes dado."""
    return _empleados_sin_modelo_para_usuario(user, mes, Sobrecarga, 'DOCENTE')


class CalcularSobrecargaMesActualView(CalculadoraSobrecargaRequiredMixin, View):
    """POST: calcula la sobrecarga del MES CALENDARIO ACTUAL para todos los
    empleados activos del área permitida.

    - Si un empleado NO tiene Sobrecarga del mes actual → se le crea una con
      todas las actividades en 0.
    - Si TODOS ya tienen sobrecarga → no crea nada, pero igual muestra un
      mensaje informativo (los TPP, CSC, etc. son @property en tiempo real
      y reflejan cualquier cambio automáticamente).

    Siempre redirige al listado de sobrecargas con el filtro del mes actual.
    """

    def post(self, request, *args, **kwargs):
        from apps.academicos.models import PresupuestoMensual
        from datetime import date

        today = date.today()
        mes = PresupuestoMensual.objects.filter(
            month__year=today.year, month__month=today.month
        ).first()

        if mes is None:
            messages.error(
                request,
                f'No existe un presupuesto mensual para el mes actual '
                f'({today.strftime("%B %Y").capitalize()}). '
                f'Crea primero el período académico que lo incluya.'
            )
            return redirect('sistema:sobrecargas')

        nombre_mes = mes.month.strftime('%B %Y').capitalize()

        empleados = _empleados_sin_sobrecarga_para_usuario(request.user, mes)
        nuevos = [Sobrecarga(empleado=e, mensual=mes) for e in empleados]
        total_existentes = Sobrecarga.objects.filter(mensual=mes).count()

        if nuevos:
            Sobrecarga.objects.bulk_create(nuevos)
            messages.success(
                request,
                f'✅ Sobrecarga calculada para {nombre_mes}: se crearon '
                f'{len(nuevos)} sobrecarga{"s" if len(nuevos) != 1 else ""} '
                f'nueva{"s" if len(nuevos) != 1 else ""} en 0 horas '
                f'(total del mes: {total_existentes + len(nuevos)}). '
                f'Edita cada una para registrar las horas trabajadas.'
            )
        else:
            messages.info(
                request,
                f'🔄 Recálculo completado para {nombre_mes}: todos los '
                f'{total_existentes} empleados activos ya tenían sobrecarga. '
                f'Los valores (THP, HSP, TPP, etc.) se han actualizado con '
                f'los datos actuales del mes.'
            )

        return redirect(f"{reverse('sistema:sobrecargas')}?mes={mes.pk}")


class CalcularSobresfuerzoMesActualView(CalculadoraSobrecargaRequiredMixin, View):
    """POST: calcula el sobresfuerzo del MES CALENDARIO ACTUAL para todos los
    empleados activos del área permitida.

    - Si un empleado NO tiene Sobresfuerzo del mes actual → se le crea uno con
      todos los indicadores en 0.
    - Si TODOS ya tienen sobresfuerzo → no crea nada, pero igual muestra un
      mensaje informativo (los CA, PA, etc. son @property en tiempo real y
      reflejan cualquier cambio automáticamente).
    """

    def post(self, request, *args, **kwargs):
        from apps.academicos.models import PresupuestoMensual
        from datetime import date

        today = date.today()
        mes = PresupuestoMensual.objects.filter(
            month__year=today.year, month__month=today.month
        ).first()

        if mes is None:
            messages.error(
                request,
                f'No existe un presupuesto mensual para el mes actual '
                f'({today.strftime("%B %Y").capitalize()}). '
                f'Crea primero el período académico que lo incluya.'
            )
            return redirect('sistema:sobresfuerzos')

        nombre_mes = mes.month.strftime('%B %Y').capitalize()

        empleados = _empleados_sin_modelo_para_usuario(
            request.user, mes, Sobresfuerzo, tipo_empleado='NO_DOCENTE'
        )
        nuevos = [Sobresfuerzo(empleado=e, mensual=mes) for e in empleados]
        total_existentes = Sobresfuerzo.objects.filter(
            mensual=mes, empleado__rol_trabajo__tipo_empleado='NO_DOCENTE'
        ).count()

        if nuevos:
            Sobresfuerzo.objects.bulk_create(nuevos)
            messages.success(
                request,
                f'✅ Sobresfuerzo calculado para {nombre_mes}: se crearon '
                f'{len(nuevos)} sobresfuerzo{"s" if len(nuevos) != 1 else ""} '
                f'nuevo{"s" if len(nuevos) != 1 else ""} en 0 puntos '
                f'(total del mes: {total_existentes + len(nuevos)}). '
                f'Edita cada uno para registrar los indicadores.'
            )
        else:
            messages.info(
                request,
                f'🔄 Recálculo completado para {nombre_mes}: todos los '
                f'{total_existentes} empleados activos ya tenían sobresfuerzo. '
                f'Los valores (TP, C Máxima, CA, etc.) se han actualizado con '
                f'los datos actuales del mes.'
            )

        return redirect(f"{reverse('sistema:sobresfuerzos')}?mes={mes.pk}")