from django.urls import path
from . import views_prescription

app_name = 'prescriptions'

urlpatterns = [
    # Crear receta desde atención
    path('attention/<int:attention_id>/prescription/new/', 
         views_prescription.create_prescription, 
         name='create_prescription'),
    
    # Detalle de receta
    path('prescription/<int:prescription_id>/', 
         views_prescription.prescription_detail, 
         name='prescription_detail'),
    
    # Listado de recetas
    path('prescriptions/', 
         views_prescription.prescription_list, 
         name='prescription_list'),
    
    # Imprimir receta
    path('prescription/<int:prescription_id>/print/', 
         views_prescription.prescription_print, 
         name='prescription_print'),
    
    # Recetas de una mascota
    path('pet/<int:pet_id>/prescriptions/', 
         views_prescription.pet_prescriptions, 
         name='pet_prescriptions'),
    
    # Validar receta
    path('prescription/validate/', 
         views_prescription.validate_prescription, 
         name='validate_prescription'),
    
    # Actualizar estado de receta
    path('prescription/<int:prescription_id>/status/', 
         views_prescription.update_prescription_status, 
         name='update_prescription_status'),
]

