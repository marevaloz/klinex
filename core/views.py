from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

@login_required
def dashboard(request):
    """
    Vista principal del dashboard de KlinexIA
    """
    context = {
        'title': 'Dashboard - KlinexIA',
        'user': request.user,
    }
    return render(request, 'core/dashboard.html', context)

def home(request):
    """
    Vista de inicio que redirige al dashboard si está autenticado
    """
    if request.user.is_authenticated:
        return dashboard(request)
    else:
        return HttpResponse("Bienvenido a KlinexIA - Sistema de Gestión Veterinaria")

