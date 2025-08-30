"""
URL configuration for klinexia project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Redirect root to dashboard
    path('', RedirectView.as_view(url='/dashboard/', permanent=False), name='home'),
    
    # App URLs
    path('accounts/', include('accounts.urls')),
    path('dashboard/', include('core.urls')),
    path('clients/', include('clients_pets.urls')),
    path('clinical/', include('clinical_records.urls')),
    path('products/', include('products_services.urls')),
    path('daily-care/', include('daily_care.urls')),
    path('appointments/', include('appointments.urls')),
    path('reports/', include('reports_bi.urls')),
    path('admin-panel/', include('admin_panel.urls')),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Custom admin site configuration
admin.site.site_header = "KlinexIA - Administración"
admin.site.site_title = "KlinexIA Admin"
admin.site.index_title = "Panel de Administración KlinexIA"

