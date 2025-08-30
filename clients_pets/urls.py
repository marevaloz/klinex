from django.urls import path
from . import views

app_name = 'clients_pets'

urlpatterns = [
    # Dashboard principal
    path('', views.clients_pets_dashboard, name='dashboard'),
    
    # URLs para dueños
    path('owners/', views.owners_list, name='owners_list'),
    path('owners/new/', views.owner_create, name='owner_create'),
    path('owners/<int:pk>/', views.owner_detail, name='owner_detail'),
    path('owners/<int:pk>/edit/', views.owner_edit, name='owner_edit'),
    path('owners/<int:pk>/delete/', views.owner_delete, name='owner_delete'),
    
    # URLs para mascotas
    path('pets/', views.pets_list, name='pets_list'),
    path('pets/new/', views.pet_create, name='pet_create'),
    path('pets/<int:pk>/', views.pet_detail, name='pet_detail'),
    path('pets/<int:pk>/edit/', views.pet_edit, name='pet_edit'),
    path('pets/<int:pk>/delete/', views.pet_delete, name='pet_delete'),
    
    # URLs para gestión de relaciones dueño-mascota
    path('pets/<int:pet_pk>/add-owner/', views.pet_add_owner, name='pet_add_owner'),
    path('pets/<int:pet_pk>/remove-owner/<int:owner_pk>/', views.pet_remove_owner, name='pet_remove_owner'),
    
    # APIs para búsquedas
    path('api/owners/', views.owners_api, name='owners_api'),
    path('api/pets/', views.pets_api, name='pets_api'),
]

