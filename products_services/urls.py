from django.urls import path
from . import views

app_name = 'products_services'

urlpatterns = [
    # Dashboard principal
    path('', views.products_services_dashboard, name='dashboard'),
    
    # URLs para productos
    path('products/', views.products_list, name='products_list'),
    path('products/<int:pk>/', views.product_detail, name='product_detail'),
    path('products/new/', views.product_create, name='product_create'),
    path('products/<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),
    
    # URLs para servicios
    path('services/', views.services_list, name='services_list'),
    path('services/<int:pk>/', views.service_detail, name='service_detail'),
    path('services/new/', views.service_create, name='service_create'),
    path('services/<int:pk>/edit/', views.service_edit, name='service_edit'),
    path('services/<int:pk>/delete/', views.service_delete, name='service_delete'),
    
    # URLs para ventas
    path('sales/', views.sales_list, name='sales_list'),
    path('sales/<int:pk>/', views.sale_detail, name='sale_detail'),
    path('sales/new/', views.sale_create, name='sale_create'),
    
    # URLs para recetas
    path('prescriptions/new/', views.prescription_create, name='prescription_create'),
    path('prescriptions/<int:pk>/', views.prescription_detail, name='prescription_detail'),
    
    # APIs para búsquedas dinámicas
    path('api/products/', views.products_api, name='products_api'),
    path('api/services/', views.services_api, name='services_api'),
]

