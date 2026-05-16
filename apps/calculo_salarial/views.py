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
    paginate_by = 20
    area_through_empleado = True  # Filtrar por empleado__area
    
    def get_queryset(self):
        # El FiltrarPorAreaMixin ya aplica el filtro base
        queryset = super().get_queryset()
        queryset = queryset.select_related('empleado', 'mensual', 'empleado__rol_trabajo')
        
        # Filtros
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(empleado__nombre__icontains=search) |
                Q(empleado__apellido_1__icontains=search) |
                Q(empleado__id_expediente__icontains=search)
            )
        
        mes_id = self.request.GET.get('mes', '')
        if mes_id:
            queryset = queryset.filter(mensual_id=mes_id)
        
        return queryset.order_by('-mensual__month', 'empleado__apellido_1')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from apps.academicos.models import PresupuestoMensual
        
        context.update({
            'search_query': self.request.GET.get('search', ''),
            'mes_filter': self.request.GET.get('mes', ''),
            'meses': PresupuestoMensual.objects.all().order_by('-month')
        })
        return context

class SobrecargaDetailView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, DetailView):
    model = Sobrecarga
    template_name = 'sobrecargas/sobrecarga_detail.html'
    context_object_name = 'sobrecarga'
    area_through_empleado = True

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.select_related('empleado', 'mensual', 'empleado__rol_trabajo')

class SobrecargaCreateView(JefeAreaPermitidoMixin, CreateView):
    model = Sobrecarga
    form_class = SobrecargaForm
    template_name = 'sobrecargas/sobrecarga_form.html'
    success_url = reverse_lazy('sistema:sobrecargas')

    def form_valid(self, form):
        messages.success(self.request, 'Sobrecarga creada exitosamente.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

class SobrecargaUpdateView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, UpdateView):
    model = Sobrecarga
    form_class = SobrecargaForm
    template_name = 'sobrecargas/sobrecarga_form.html'
    success_url = reverse_lazy('sistema:sobrecargas')
    area_through_empleado = True

    def form_valid(self, form):
        messages.success(self.request, 'Sobrecarga actualizada exitosamente.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

class SobrecargaDeleteView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, DeleteView):
    model = Sobrecarga
    template_name = 'sobrecargas/sobrecarga_confirm_delete.html'
    success_url = reverse_lazy('sistema:sobrecargas')
    area_through_empleado = True

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Sobrecarga eliminada exitosamente.')
        return super().delete(request, *args, **kwargs)
    
    # Continuación de apps/sobrecargas/views.py
# Vistas para Sobresfuerzo
class SobresfuerzoListView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, ListView):
    model = Sobresfuerzo
    template_name = 'sobrecargas/sobresfuerzo_list.html'
    context_object_name = 'sobresfuerzos'
    paginate_by = 20
    area_through_empleado = True  # Filtrar por empleado__area

    def get_queryset(self):
        # El FiltrarPorAreaMixin ya aplica el filtro base
        queryset = super().get_queryset()
        queryset = queryset.select_related('empleado', 'mensual', 'empleado__rol_trabajo')
        
        search = self.request.GET.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(empleado__nombre__icontains=search) |
                Q(empleado__apellido_1__icontains=search) |
                Q(empleado__id_expediente__icontains=search)
            )
        
        mes_id = self.request.GET.get('mes', '')
        if mes_id:
            queryset = queryset.filter(mensual_id=mes_id)
        
        return queryset.order_by('-mensual__month', 'empleado__apellido_1')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from apps.academicos.models import PresupuestoMensual
        
        context.update({
            'search_query': self.request.GET.get('search', ''),
            'mes_filter': self.request.GET.get('mes', ''),
            'meses': PresupuestoMensual.objects.all().order_by('-month')
        })
        return context

class SobresfuerzoDetailView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, DetailView):
    model = Sobresfuerzo
    template_name = 'sobrecargas/sobresfuerzo_detail.html'
    context_object_name = 'sobresfuerzo'
    area_through_empleado = True

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.select_related('empleado', 'mensual', 'empleado__rol_trabajo')

class SobresfuerzoCreateView(JefeAreaPermitidoMixin, CreateView):
    model = Sobresfuerzo
    form_class = SobresfuerzoForm
    template_name = 'sobrecargas/sobresfuerzo_form.html'
    success_url = reverse_lazy('sistema:sobresfuerzos')

    def form_valid(self, form):
        messages.success(self.request, 'Sobresfuerzo creado exitosamente.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

class SobresfuerzoUpdateView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, UpdateView):
    model = Sobresfuerzo
    form_class = SobresfuerzoForm
    template_name = 'sobrecargas/sobresfuerzo_form.html'
    success_url = reverse_lazy('sistema:sobresfuerzos')
    area_through_empleado = True

    def form_valid(self, form):
        messages.success(self.request, 'Sobresfuerzo actualizado exitosamente.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

class SobresfuerzoDeleteView(JefeAreaPermitidoMixin, FiltrarPorAreaMixin, DeleteView):
    model = Sobresfuerzo
    template_name = 'sobrecargas/sobresfuerzo_confirm_delete.html'
    success_url = reverse_lazy('sistema:sobresfuerzos')
    area_through_empleado = True

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Sobresfuerzo eliminado exitosamente.')
        return super().delete(request, *args, **kwargs)


# ===========================================================
# CALCULADORA DE SOBRECARGA DEL MES
# ===========================================================

def _empleados_sin_sobrecarga_para_usuario(user, mes):
    """Devuelve el queryset de empleados activos que NO tienen Sobrecarga
    para el mes dado, filtrado por las áreas que el usuario puede ver."""
    if mes is None:
        return Empleado.objects.none()
    ids_con_sobrecarga = Sobrecarga.objects.filter(mensual=mes).values_list(
        'empleado_id', flat=True
    )
    qs = (
        Empleado.objects
        .filter(es_activo=True)
        .exclude(id__in=ids_con_sobrecarga)
        .select_related('rol_trabajo')
    )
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