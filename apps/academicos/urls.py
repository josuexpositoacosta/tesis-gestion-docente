from django.urls import path
from .views import (
    RedistribuirPresupuestoView, 
    HistorialRedistribucionView,
    export_redistribucion_excel,
    VisualizacionPresupuestoView
)

app_name = 'academicos'

urlpatterns = [
    path(
        'periodo/<int:pk>/redistribuir/',
        RedistribuirPresupuestoView.as_view(),
        name='redistribuir_presupuesto'
    ),
    path(
        'periodo/<int:pk>/historial/',
        HistorialRedistribucionView.as_view(),
        name='historial_redistribucion'
    ),
    path(
        'periodo/<int:pk>/export-excel/',
        export_redistribucion_excel,
        name='export_redistribucion_excel'
    ),
    path(
        'periodo/<int:pk>/visualizacion/',
        VisualizacionPresupuestoView.as_view(),
        name='visualizacion_presupuesto'
    ),
]
