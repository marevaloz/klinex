from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from .models import User, UserProfile
from .forms import LoginForm, UserProfileForm, UserUpdateForm

def login_view(request):
    """
    Vista de login personalizada
    """
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            
            user = authenticate(request, username=username, password=password)
            if user is not None:
                if user.is_active:
                    login(request, user)
                    messages.success(request, f'Bienvenido, {user.get_full_name()}')
                    
                    # Redirigir a la página solicitada o al dashboard
                    next_url = request.GET.get('next', 'core:dashboard')
                    return redirect(next_url)
                else:
                    messages.error(request, 'Tu cuenta está desactivada.')
            else:
                messages.error(request, 'Usuario o contraseña incorrectos.')
    else:
        form = LoginForm()
    
    context = {
        'form': form,
        'title': 'Iniciar Sesión - KlinexIA'
    }
    return render(request, 'accounts/login.html', context)

def logout_view(request):
    """
    Vista de logout
    """
    if request.user.is_authenticated:
        messages.success(request, f'Hasta luego, {request.user.get_full_name()}')
        logout(request)
    return redirect('accounts:login')

@login_required
def profile_view(request):
    """
    Vista del perfil del usuario
    """
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
    
    context = {
        'title': 'Mi Perfil - KlinexIA',
        'user': request.user,
        'profile': profile
    }
    return render(request, 'accounts/profile.html', context)

@login_required
def edit_profile_view(request):
    """
    Vista para editar el perfil del usuario
    """
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)
    
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Tu perfil ha sido actualizado exitosamente.')
            return redirect('accounts:profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = UserProfileForm(instance=profile)
    
    context = {
        'title': 'Editar Perfil - KlinexIA',
        'user_form': user_form,
        'profile_form': profile_form
    }
    return render(request, 'accounts/edit_profile.html', context)

@login_required
def change_password_view(request):
    """
    Vista para cambiar la contraseña
    """
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Mantener la sesión activa
            messages.success(request, 'Tu contraseña ha sido cambiada exitosamente.')
            return redirect('accounts:profile')
        else:
            messages.error(request, 'Por favor corrige los errores a continuación.')
    else:
        form = PasswordChangeForm(request.user)
    
    context = {
        'title': 'Cambiar Contraseña - KlinexIA',
        'form': form
    }
    return render(request, 'accounts/change_password.html', context)

@login_required
@require_http_methods(["GET"])
def user_info_api(request):
    """
    API para obtener información del usuario actual
    """
    user = request.user
    data = {
        'id': user.id,
        'username': user.username,
        'full_name': user.get_full_name(),
        'email': user.email,
        'role': user.role,
        'role_display': user.get_role_display(),
        'is_veterinarian': user.is_veterinarian(),
        'is_admin': user.is_admin(),
        'can_access_clinical_records': user.can_access_clinical_records(),
        'can_manage_products': user.can_manage_products(),
    }
    return JsonResponse(data)

# Decoradores personalizados para control de acceso
from functools import wraps
from django.core.exceptions import PermissionDenied

def role_required(allowed_roles):
    """
    Decorador para requerir roles específicos
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            
            if request.user.role not in allowed_roles and not request.user.is_superuser:
                raise PermissionDenied("No tienes permisos para acceder a esta página.")
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator

def veterinarian_required(view_func):
    """
    Decorador para requerir rol de veterinario
    """
    return role_required(['veterinarian', 'admin'])(view_func)

def admin_required(view_func):
    """
    Decorador para requerir rol de administrador
    """
    return role_required(['admin'])(view_func)

def clinical_access_required(view_func):
    """
    Decorador para requerir acceso a registros clínicos
    """
    return role_required(['veterinarian', 'technician', 'admin'])(view_func)

# Mixins para vistas basadas en clases
from django.contrib.auth.mixins import UserPassesTestMixin

class RoleRequiredMixin(UserPassesTestMixin):
    """
    Mixin para requerir roles específicos en vistas basadas en clases
    """
    allowed_roles = []
    
    def test_func(self):
        if not self.request.user.is_authenticated:
            return False
        return (self.request.user.role in self.allowed_roles or 
                self.request.user.is_superuser)

class VeterinarianRequiredMixin(RoleRequiredMixin):
    """
    Mixin para requerir rol de veterinario
    """
    allowed_roles = ['veterinarian', 'admin']

class AdminRequiredMixin(RoleRequiredMixin):
    """
    Mixin para requerir rol de administrador
    """
    allowed_roles = ['admin']

class ClinicalAccessRequiredMixin(RoleRequiredMixin):
    """
    Mixin para requerir acceso a registros clínicos
    """
    allowed_roles = ['veterinarian', 'technician', 'admin']

