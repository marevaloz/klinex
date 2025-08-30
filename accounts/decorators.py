from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages


def role_required(allowed_roles):
    """
    Decorador que requiere que el usuario tenga uno de los roles especificados
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, 'No tienes permisos para acceder a esta sección.')
                raise PermissionDenied("No tienes permisos para acceder a esta sección.")
        return _wrapped_view
    return decorator


def veterinarian_required(view_func):
    """
    Decorador que requiere que el usuario sea veterinario o administrador
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role in ['admin', 'veterinario']:
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'Solo veterinarios y administradores pueden acceder a esta función.')
            raise PermissionDenied("Solo veterinarios y administradores pueden acceder a esta función.")
    return _wrapped_view


def admin_required(view_func):
    """
    Decorador que requiere que el usuario sea administrador
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role == 'admin':
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'Solo administradores pueden acceder a esta función.')
            raise PermissionDenied("Solo administradores pueden acceder a esta función.")
    return _wrapped_view


class RoleRequiredMixin:
    """
    Mixin para vistas basadas en clases que requiere roles específicos
    """
    allowed_roles = []
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        
        if request.user.role not in self.allowed_roles:
            messages.error(request, 'No tienes permisos para acceder a esta sección.')
            raise PermissionDenied("No tienes permisos para acceder a esta sección.")
        
        return super().dispatch(request, *args, **kwargs)


class VeterinarianRequiredMixin:
    """
    Mixin para vistas basadas en clases que requiere veterinario o admin
    """
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        
        if request.user.role not in ['admin', 'veterinario']:
            messages.error(request, 'Solo veterinarios y administradores pueden acceder a esta función.')
            raise PermissionDenied("Solo veterinarios y administradores pueden acceder a esta función.")
        
        return super().dispatch(request, *args, **kwargs)


class AdminRequiredMixin:
    """
    Mixin para vistas basadas en clases que requiere administrador
    """
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        
        if request.user.role != 'admin':
            messages.error(request, 'Solo administradores pueden acceder a esta función.')
            raise PermissionDenied("Solo administradores pueden acceder a esta función.")
        
        return super().dispatch(request, *args, **kwargs)

