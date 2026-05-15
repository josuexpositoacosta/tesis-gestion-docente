from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from apps.users.views import login_view, logout_view

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.core.urls')),
    path('accounts/login/', login_view, name='login'),
    path('login/', login_view, name='login_view'),
    path('logout/', logout_view, name='logout'),
    path('', RedirectView.as_view(url='/accounts/login/', permanent=False), name='home'),
]