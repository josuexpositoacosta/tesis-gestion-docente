from django.shortcuts import render, redirect
from django.views.generic import TemplateView, ListView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import authenticate, login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.decorators.cache import never_cache
from django.urls import reverse_lazy

from apps.empleados.models import Empleado
from apps.calculo_salarial.models import Sobrecarga, Sobresfuerzo
from apps.academicos.models import AcademicPeriod
from apps.areas.models import Area
from .models import Profile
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
        
        # Presupuesto (visible para todos)
        periodo = AcademicPeriod.objects.last()
        if periodo:
            context['presupuesto_total'] = f"${periodo.presupuesto_total:,.2f}"
        else:
            context['presupuesto_total'] = "$0.00"
        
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
    except Exception as e:
        messages.error(request, "Ha ocurrido un error al cerrar sesión.")
    
    return redirect('login')


# ========== USUARIOS ==========
class UsuarioListView(SuperusuarioRequiredMixin, ListView):
    model = User
    template_name = 'users/usuario_list.html'
    context_object_name = 'object_list'

    def get_queryset(self):
        return User.objects.select_related('profile').order_by('username')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Usuarios del Sistema'
        context['icono'] = 'bi-people'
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
        response = super().form_valid(form)
        profile = self.object.profile
        profile.rol = self.request.POST.get('rol', 'JEFE_AREA')
        areas_ids = self.request.POST.getlist('areas_asignadas')
        profile.areas_asignadas.set(areas_ids)
        profile.save()
        messages.success(self.request, 'Usuario creado exitosamente')
        return response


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
        password = self.request.POST.get('password')
        if password:
            self.object.set_password(password)
            self.object.save()
        
        profile = self.object.profile
        profile.rol = self.request.POST.get('rol', 'JEFE_AREA')
        areas_ids = self.request.POST.getlist('areas_asignadas')
        profile.areas_asignadas.set(areas_ids)
        profile.save()
        
        messages.success(self.request, 'Usuario actualizado exitosamente')
        return super().form_valid(form)


class UsuarioDeleteView(SuperusuarioRequiredMixin, DeleteView):
    model = User
    template_name = 'users/confirm_delete.html'
    success_url = reverse_lazy('sistema:usuarios')

    def form_valid(self, form):
        messages.success(self.request, 'Usuario eliminado exitosamente')
        return super().form_valid(form)


# ========== PERFILES ==========
class PerfilListView(SuperusuarioRequiredMixin, ListView):
    model = Profile
    template_name = 'users/perfil_list.html'
    context_object_name = 'object_list'

    def get_queryset(self):
        return Profile.objects.select_related('user').order_by('user__username')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Perfiles de Usuarios'
        context['icono'] = 'bi-person-heart'
        return context


class PerfilUpdateView(SuperusuarioRequiredMixin, UpdateView):
    model = Profile
    template_name = 'users/perfil_form.html'
    success_url = reverse_lazy('sistema:perfiles')
    fields = []

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Perfil'
        context['areas'] = Area.objects.all()
        return context

    def form_valid(self, form):
        profile = self.object
        profile.rol = self.request.POST.get('rol', 'JEFE_AREA')
        areas_ids = self.request.POST.getlist('areas_asignadas')
        profile.areas_asignadas.set(areas_ids)
        profile.save()
        
        messages.success(self.request, 'Perfil actualizado exitosamente')
        return super().form_valid(form)


class PerfilDeleteView(SuperusuarioRequiredMixin, DeleteView):
    model = Profile
    template_name = 'users/confirm_delete.html'
    success_url = reverse_lazy('sistema:perfiles')

    def form_valid(self, form):
        messages.success(self.request, 'Perfil eliminado exitosamente')
        return super().form_valid(form)