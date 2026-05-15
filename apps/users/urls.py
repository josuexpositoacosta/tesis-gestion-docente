from django.urls import path
from .views import UsuarioListView, UsuarioCreateView, UsuarioUpdateView, UsuarioDeleteView

app_name = 'users'

urlpatterns = [
    path('usuarios/', UsuarioListView.as_view(), name='usuarios'),
    path('usuarios/agregar/', UsuarioCreateView.as_view(), name='agregar_usuario'),
    path('usuarios/editar/<int:pk>/', UsuarioUpdateView.as_view(), name='editar_usuario'),
    path('usuarios/eliminar/<int:pk>/', UsuarioDeleteView.as_view(), name='eliminar_usuario'),
]