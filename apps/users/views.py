from django.shortcuts import render, redirect
from django.views.generic import TemplateView, ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import authenticate, login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.decorators.cache import never_cache
from django.urls import reverse_lazy
from django.db.models import Q

from apps.empleados.models import Empleado
from apps.calculo_salarial.models import Sobrecarga, Sobresfuerzo
from apps.academicos.models import AcademicPeriod
from apps.areas.models import Area
from .decorators import SuperusuarioRequiredMixin


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'base/dashboard.html'
    login_url = '/login/'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Estadísticas básicas según permisos del usuario
        if hasattr(user, 'profile'):
            profile = user.profile
            
            # Si es Jefe de RRHH, ver todo
            if profile.es_jefe_rrhh:
                context['total_empleados'] = Empleado.objects.count()
                context['total_sobrecargas'] = Sobrecarga.objects.count()
                context['total_sobresfuerzos'] = Sobresfuerzo.objects.count()
            
            # Si es Jefe de Área, solo su área
            elif profile.es_jefe_area:
                areas_ids = profile.areas_asignadas.values_list('id', flat=True)
                context['total_empleados'] = Empleado.objects.filter(area__id__in=areas_ids).distinct().count()
                context['total_sobrecargas'] = Sobrecarga.objects.filter(empleado__area__id__in=areas_ids).distinct().count()
                context['total_sobresfuerzos'] = Sobresfuerzo.objects.filter(empleado__area__id__in=areas_ids).distinct().count()
        else:
            # Sin perfil, mostrar ceros
            context['total_empleados'] = 0
            context['total_sobrecargas'] = 0
            context['total_sobresfuerzos'] = 0
        
        # Presupuesto: período activo (hoy dentro del rango) o el último agregado.
        from django.utils import timezone
        hoy = timezone.now().date()
        periodo = (
            AcademicPeriod.objects
            .filter(start_date__lte=hoy, end_date__gte=hoy)
            .order_by('-start_date')
            .first()
        )
        if periodo is None:
            periodo = AcademicPeriod.objects.order_by('-start_date').first()

        if periodo:
            context['presupuesto_total'] = f"${periodo.presupuesto_total:,.2f}"
            context['presupuesto_periodo_nombre'] = periodo.name
        else:
            context['presupuesto_total'] = "$0.00"
            context['presupuesto_periodo_nombre'] = None

        return context


@never_cache
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('sistema:dashboard')
        else:
            messages.warning(request, "Usuario o contraseña incorrecta.")
    else:
        if request.user.is_authenticated:
            return redirect('sistema:dashboard')
    
    return render(request, 'registration/login.html')


def logout_view(request):
    try:
        auth_logout(request)
        messages.success(request, "Has cerrado sesión exitosamente.")
    except Exception:
        messages.error(request, "Ha ocurrido un error al cerrar sesión.")
    
    return redirect('login')


# ========== USUARIOS ==========
class UsuarioListView(SuperusuarioRequiredMixin, ListView):
    model = User
    template_name = 'users/usuario_list.html'
    context_object_name = 'object_list'
    paginate_by = 10

    def get_queryset(self):
        qs = User.objects.select_related('profile').prefetch_related(
            'profile__areas_asignadas'
        )

        search = self.request.GET.get('search', '').strip()
        if search:
            qs = qs.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
            )

        rol = self.request.GET.get('rol', '').strip()
        if rol == 'SUPERUSER':
            qs = qs.filter(is_superuser=True)
        elif rol == 'JEFE_RRHH':
            qs = qs.filter(profile__rol='JEFE_RRHH', is_superuser=False)
        elif rol == 'JEFE_AREA':
            qs = qs.filter(profile__rol='JEFE_AREA', is_superuser=False)

        estado = self.request.GET.get('estado', '').strip()
        if estado == 'activos':
            qs = qs.filter(is_active=True)
        elif estado == 'inactivos':
            qs = qs.filter(is_active=False)

        return qs.order_by('username')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'titulo': 'Usuarios del Sistema',
            'icono': 'bi-people',
            'search_query': self.request.GET.get('search', ''),
            'rol_filter': self.request.GET.get('rol', ''),
            'estado_filter': self.request.GET.get('estado', ''),
        })
        return context


class UsuarioDetailView(SuperusuarioRequiredMixin, DetailView):
    """Detalle de un usuario en formato de solo lectura (solo superusuario)."""
    model = User
    template_name = 'users/usuario_detail.html'
    context_object_name = 'usuario'

    def get_queryset(self):
        return User.objects.select_related('profile').prefetch_related(
            'profile__areas_asignadas'
        )


class MiPerfilView(LoginRequiredMixin, TemplateView):
    """Vista de 'Mi Perfil': cualquier usuario autenticado ve su propio detalle.

    Reusa el mismo template que UsuarioDetailView pero el objeto mostrado
    es siempre request.user, independiente del rol.
    """
    template_name = 'users/usuario_detail.html'
    login_url = '/login/'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['usuario'] = self.request.user
        context['es_mi_perfil'] = True
        return context


class UsuarioCreateView(SuperusuarioRequiredMixin, CreateView):
    model = User
    template_name = 'users/usuario_form.html'
    success_url = reverse_lazy('sistema:usuarios')
    fields = ['username', 'email', 'first_name', 'last_name', 'is_active']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Nuevo Usuario'
        context['areas'] = Area.objects.all()
        return context

    def form_valid(self, form):
        # Validar contraseña ANTES de guardar.
        password = (self.request.POST.get('password') or '').strip()
        if not password:
            form.add_error(None, 'La contraseña es obligatoria al crear un usuario.')
            return self.form_invalid(form)
        if len(password) < 4:
            form.add_error(None, 'La contraseña debe tener al menos 4 caracteres.')
            return self.form_invalid(form)

        # Crear el user pero sin guardar todavía, para hashear la contraseña.
        user = form.save(commit=False)
        user.set_password(password)
        user.save()
        self.object = user

        # Configurar el perfil (creado automáticamente por signal).
        profile = user.profile
        profile.rol = self.request.POST.get('rol', 'JEFE_AREA')
        areas_ids = [a for a in self.request.POST.getlist('areas_asignadas') if a]
        profile.areas_asignadas.set(areas_ids)
        profile.save()

        messages.success(self.request, f'Usuario "{user.username}" creado exitosamente.')
        return redirect(self.success_url)

    def form_invalid(self, form):
        messages.error(self.request, 'No se pudo crear el usuario. Revisa los errores resaltados.')
        return super().form_invalid(form)


class UsuarioUpdateView(SuperusuarioRequiredMixin, UpdateView):
    model = User
    template_name = 'users/usuario_form.html'
    success_url = reverse_lazy('sistema:usuarios')
    fields = ['username', 'email', 'first_name', 'last_name', 'is_active']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Usuario'
        context['areas'] = Area.objects.all()
        context['es_edicion'] = True
        return context

    def form_valid(self, form):
        password = (self.request.POST.get('password') or '').strip()
        if password and len(password) < 4:
            form.add_error(None, 'La nueva contraseña debe tener al menos 4 caracteres.')
            return self.form_invalid(form)

        response = super().form_valid(form)
        if password:
            self.object.set_password(password)
            self.object.save()

        profile = self.object.profile
        profile.rol = self.request.POST.get('rol', 'JEFE_AREA')
        areas_ids = [a for a in self.request.POST.getlist('areas_asignadas') if a]
        profile.areas_asignadas.set(areas_ids)
        profile.save()

        messages.success(self.request, f'Usuario "{self.object.username}" actualizado exitosamente.')
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'No se pudo actualizar el usuario. Revisa los errores resaltados.')
        return super().form_invalid(form)


class UsuarioDeleteView(SuperusuarioRequiredMixin, DeleteView):
    model = User
    template_name = 'users/confirm_delete.html'
    success_url = reverse_lazy('sistema:usuarios')

    def form_valid(self, form):
        # Proteger al propio superusuario de borrarse a sí mismo.
        if self.object == self.request.user:
            messages.error(self.request, 'No puedes eliminar tu propio usuario.')
            return redirect(self.success_url)
        messages.success(self.request, f'Usuario "{self.object.username}" eliminado exitosamente.')
        return super().form_valid(form)