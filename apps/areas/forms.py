from django import forms
from apps.empleados.models import Empleado


class SeleccionarEmpleadoForm(forms.Form):
    def __init__(self, *args, **kwargs):
        area = kwargs.pop('area', None)
        super().__init__(*args, **kwargs)

        if area:
            # Filtramos solo empleados activos que no están en esta área
            empleados_sin_esta_area = Empleado.objects.filter(
                es_activo=True
            ).exclude(
                areas=area
            )
            
            self.fields['empleado'] = forms.ModelChoiceField(
                required=True,
                label="Seleccionar Empleado",
                queryset=empleados_sin_esta_area,
                widget=forms.Select(attrs={'class': 'form-control select2'})
            )
        else:
            # Si no hay área especificada, mostrar todos los empleados activos
            self.fields['empleado'] = forms.ModelChoiceField(
                required=True,
                label="Seleccionar Empleado",
                queryset=Empleado.objects.filter(es_activo=True),
                widget=forms.Select(attrs={'class': 'form-control select2'})
            )