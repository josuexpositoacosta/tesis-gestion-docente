
from django.contrib import admin
from django.urls import path, include
from apps.users.views import login,logout

urlpatterns = [
    path('admin/', admin.site.urls),
    path('academicos/', include('apps.academicos.urls')),
]
