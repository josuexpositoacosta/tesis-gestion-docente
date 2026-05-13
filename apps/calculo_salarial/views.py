# apps/sobrecargas/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q
from .models import Sobrecarga, Sobresfuerzo
from .forms import SobrecargaForm, SobresfuerzoForm
import pandas as pd
from django.http import HttpResponse
from io import BytesIO

# Vistas para Sobrecarga
class SobrecargaListView(ListView):
    model = Sobrecarga
    template_name = 'sobrecargas/sobrecarga_list.html'
    context_object_name = 'sobrecargas'
    paginate_by = 20

    def get_queryset(self):
        queryset = Sobrecarga.objects.select_related('empleado', 'mensual', 'empleado__rol_trabajo')
        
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
        from academicos.models import PresupuestoMensual
        
        context.update({
            'search_query': self.request.GET.get('search', ''),
            'mes_filter': self.request.GET.get('mes', ''),
            'meses': PresupuestoMensual.objects.all().order_by('-month')
        })
        return context

class SobrecargaDetailView(DetailView):
    model = Sobrecarga
    template_name = 'sobrecargas/sobrecarga_detail.html'
    context_object_name = 'sobrecarga'

    def get_queryset(self):
        return Sobrecarga.objects.select_related('empleado', 'mensual', 'empleado__rol_trabajo')

class SobrecargaCreateView(CreateView):
    model = Sobrecarga
    form_class = SobrecargaForm
    template_name = 'sobrecargas/sobrecarga_form.html'
    success_url = reverse_lazy('sobrecarga_list')

    def form_valid(self, form):
        messages.success(self.request, 'Sobrecarga creada exitosamente.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

class SobrecargaUpdateView(UpdateView):
    model = Sobrecarga
    form_class = SobrecargaForm
    template_name = 'sobrecargas/sobrecarga_form.html'
    success_url = reverse_lazy('sobrecarga_list')

    def form_valid(self, form):
        messages.success(self.request, 'Sobrecarga actualizada exitosamente.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

class SobrecargaDeleteView(DeleteView):
    model = Sobrecarga
    template_name = 'sobrecargas/sobrecarga_confirm_delete.html'
    success_url = reverse_lazy('sobrecarga_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Sobrecarga eliminada exitosamente.')
        return super().delete(request, *args, **kwargs)
    
    # Continuación de apps/sobrecargas/views.py
# Vistas para Sobresfuerzo
class SobresfuerzoListView(ListView):
    model = Sobresfuerzo
    template_name = 'sobrecargas/sobresfuerzo_list.html'
    context_object_name = 'sobresfuerzos'
    paginate_by = 20

    def get_queryset(self):
        queryset = Sobresfuerzo.objects.select_related('empleado', 'mensual', 'empleado__rol_trabajo')
        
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
        from academicos.models import PresupuestoMensual
        
        context.update({
            'search_query': self.request.GET.get('search', ''),
            'mes_filter': self.request.GET.get('mes', ''),
            'meses': PresupuestoMensual.objects.all().order_by('-month')
        })
        return context

class SobresfuerzoDetailView(DetailView):
    model = Sobresfuerzo
    template_name = 'sobrecargas/sobresfuerzo_detail.html'
    context_object_name = 'sobresfuerzo'

    def get_queryset(self):
        return Sobresfuerzo.objects.select_related('empleado', 'mensual', 'empleado__rol_trabajo')

class SobresfuerzoCreateView(CreateView):
    model = Sobresfuerzo
    form_class = SobresfuerzoForm
    template_name = 'sobrecargas/sobresfuerzo_form.html'
    success_url = reverse_lazy('sobresfuerzo_list')

    def form_valid(self, form):
        messages.success(self.request, 'Sobresfuerzo creado exitosamente.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

class SobresfuerzoUpdateView(UpdateView):
    model = Sobresfuerzo
    form_class = SobresfuerzoForm
    template_name = 'sobrecargas/sobresfuerzo_form.html'
    success_url = reverse_lazy('sobresfuerzo_list')

    def form_valid(self, form):
        messages.success(self.request, 'Sobresfuerzo actualizado exitosamente.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Por favor corrija los errores en el formulario.')
        return super().form_invalid(form)

class SobresfuerzoDeleteView(DeleteView):
    model = Sobresfuerzo
    template_name = 'sobrecargas/sobresfuerzo_confirm_delete.html'
    success_url = reverse_lazy('sobresfuerzo_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Sobresfuerzo eliminado exitosamente.')
        return super().delete(request, *args, **kwargs)