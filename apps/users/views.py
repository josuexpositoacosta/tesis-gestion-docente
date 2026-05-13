
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout, get_user_model

from django.views.decorators.cache import never_cache

User = get_user_model()



@never_cache
def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
             # Redirigir a la plantilla del administrador para superusuarios
            if request.user.is_superuser:
                print('pase por aca')
                return redirect('employed_list')

            else:
                # Redirigir a la plantilla del usuarios
                print('entre aqui')
                return redirect('employed_list')

                
        else:
            # Mostrar un mensaje de error si las credenciales son inválidas
            messages.warning(request, "Usuario o contraseña incorrecta.")
    else:
        if request.user.is_authenticated:
            # Redireccionar al usuario si ya ha iniciado sesión
            if request.user.is_superuser:
                return redirect('employed_list') 

            # Redirigir a la plantilla del administrador para superusuarios
            else:
                return redirect('employed_list') 

    return render(request, 'registration/login.html')
    


def logout_view(request):
    try:
        logout(request)
        message = "Has cerrado sesión exitosamente."

        messages.success(request, message, extra_tags='Éxito')
    except Exception as e:
        # Aquí puedes realizar acciones específicas en caso de que se produzca una excepción al llamar a logout
        message = "Ha ocurrido un error al cerrar sesión."
        messages.success(request, message, extra_tags='Error')

    # Redirigir a la página de inicio de sesión con el mensaje en la URL
    return redirect('login')
