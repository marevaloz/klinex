from django.urls import path
from . import views_discharge

app_name = 'discharge'

urlpatterns = [
    # Alta del paciente
    path('attention/<int:attention_id>/discharge/', views_discharge.patient_discharge, name='patient_discharge'),
    path('discharge/<int:discharge_id>/', views_discharge.discharge_detail, name='discharge_detail'),
    path('discharge/<int:discharge_id>/pdf/', views_discharge.discharge_summary_pdf, name='discharge_summary_pdf'),
    
    # Lista y búsqueda de altas
    path('discharges/', views_discharge.discharge_list, name='discharge_list'),
    
    # APIs
    path('discharge/<int:discharge_id>/upload-document/', views_discharge.upload_discharge_document, name='upload_discharge_document'),
    path('api/discharge-stats/', views_discharge.discharge_stats_api, name='discharge_stats_api'),
]

