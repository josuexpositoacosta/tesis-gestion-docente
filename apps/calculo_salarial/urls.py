# apps/sobrecargas/urls.py
from django.urls import path
from . import views

app_name = 'sobrecargas'

urlpatterns = [
    # URLs para Sobrecarga
    path('sobrecargas/', views.SobrecargaListView.as_view(), name='sobrecarga_list'),
    path('sobrecargas/crear/', views.SobrecargaCreateView.as_view(), name='sobrecarga_create'),
    path('sobrecargas/<int:pk>/', views.SobrecargaDetailView.as_view(), name='sobrecarga_detail'),
    path('sobrecargas/<int:pk>/editar/', views.SobrecargaUpdateView.as_view(), name='sobrecarga_update'),
    path('sobrecargas/<int:pk>/eliminar/', views.SobrecargaDeleteView.as_view(), name='sobrecarga_delete'),
    
    # URLs para Sobresfuerzo
    path('sobresfuerzos/', views.SobresfuerzoListView.as_view(), name='sobresfuerzo_list'),
    path('sobresfuerzos/crear/', views.SobresfuerzoCreateView.as_view(), name='sobresfuerzo_create'),
    path('sobresfuerzos/<int:pk>/', views.SobresfuerzoDetailView.as_view(), name='sobresfuerzo_detail'),
    path('sobresfuerzos/<int:pk>/editar/', views.SobresfuerzoUpdateView.as_view(), name='sobresfuerzo_update'),
    path('sobresfuerzos/<int:pk>/eliminar/', views.SobresfuerzoDeleteView.as_view(), name='sobresfuerzo_delete'),
]