# apps/sobrecargas/forms.py
from django import forms
from .models import Sobrecarga, Sobresfuerzo
from apps.empleados.models import Empleado
from apps.academicos.models import PresupuestoMensual

class SobrecargaForm(forms.ModelForm):
    empleado = forms.ModelChoiceField(
        queryset=Empleado.objects.filter(es_activo=True),
        label="Empleado",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    mensual = forms.ModelChoiceField(
        queryset=PresupuestoMensual.objects.all(),
        label="Mes",
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Sobrecarga
        fields = [
            'empleado', 'mensual', 'actividad_1', 'actividad_2', 'actividad_3', 
            'actividad_4', 'actividad_5', 'actividad_6', 'actividad_7', 
            'actividad_8', 'actividad_9', 'actividad_10', 'actividad_11', 
            'actividad_12', 'actividad_13', 'actividad_14'
        ]
        widgets = {
            'actividad_1': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_2': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_3': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_4': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_5': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_6': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_7': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_8': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_9': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_10': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_11': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_12': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_13': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'actividad_14': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Sobrecarga: SOLO empleados DOCENTES activos.
        self.fields['empleado'].queryset = (
            Empleado.objects
            .filter(es_activo=True, rol_trabajo__tipo_empleado='DOCENTE')
            .order_by('apellido_1', 'apellido_2', 'nombre')
        )
        # Ordenar meses por fecha descendente
        self.fields['mensual'].queryset = PresupuestoMensual.objects.all().order_by('-month')

class SobresfuerzoForm(forms.ModelForm):
    empleado = forms.ModelChoiceField(
        queryset=Empleado.objects.filter(es_activo=True),
        label="Empleado",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    mensual = forms.ModelChoiceField(
        queryset=PresupuestoMensual.objects.all(),
        label="Mes",
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Sobresfuerzo
        fields = ['empleado', 'mensual', 'indicador1', 'indicador2', 'indicador3', 'indicador4']
        widgets = {
            'indicador1': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '40'}),
            'indicador2': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '20'}),
            'indicador3': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '20'}),
            'indicador4': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'max': '20'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Sobresfuerzo: SOLO empleados NO DOCENTES activos.
        self.fields['empleado'].queryset = (
            Empleado.objects
            .filter(es_activo=True, rol_trabajo__tipo_empleado='NO_DOCENTE')
            .order_by('apellido_1', 'apellido_2', 'nombre')
        )
        self.fields['mensual'].queryset = PresupuestoMensual.objects.all().order_by('-month')