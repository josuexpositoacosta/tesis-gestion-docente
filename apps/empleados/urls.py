from django.urls import path
from .views import EmpleadoListView

app_name = 'empleados'

urlpatterns = [
    path('lista/', EmpleadoListView.as_view(), name='empleado_list'),
]