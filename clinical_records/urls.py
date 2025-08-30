from django.urls import path, include
from . import views
from . import views_discharge
from . import urls_prescription

app_name = 'clinical_records'

urlpatterns = [
    # Dashboard clínico
    path('', views.clinical_dashboard, name='dashboard'),
    
    # Gestión de atenciones médicas
    path('attentions/', views.attentions_list, name='attentions_list'),
    path('attentions/new/', views.attention_create, name='attention_create'),
    path('attentions/new/<int:pet_id>/', views.attention_create, name='attention_create_for_pet'),
    path('attentions/<int:pk>/', views.attention_detail, name='attention_detail'),
    path('attentions/<int:pk>/edit/', views.attention_update, name='attention_update'),
    
    # Signos vitales dinámicos para atenciones
    path('attentions/<int:attention_id>/vital-signs/', views.attention_vital_signs, name='attention_vital_signs'),
    path('attentions/<int:attention_id>/vital-signs/view/', views.attention_vital_signs_view, name='attention_vital_signs_view'),
    path('attentions/<int:attention_id>/vital-signs/history/', views.attention_vital_signs_history, name='attention_vital_signs_history'),
    
    # Gestión de parámetros de signos vitales
    path('vital-signs/parameters/', views.vital_signs_parameters_list, name='vital_signs_parameters_list'),
    path('vital-signs/parameters/new/', views.vital_signs_parameter_create, name='vital_signs_parameter_create'),
    path('vital-signs/parameters/<int:parameter_id>/edit/', views.vital_signs_parameter_edit, name='vital_signs_parameter_edit'),
    path('vital-signs/parameters/<int:parameter_id>/delete/', views.vital_signs_parameter_delete, name='vital_signs_parameter_delete'),
    path('vital-signs/parameters/<int:parameter_id>/toggle/', views.vital_signs_parameter_toggle_active, name='vital_signs_parameter_toggle_active'),
    
    # Gestión de categorías de signos vitales
    path('vital-signs/categories/', views.vital_signs_categories_list, name='vital_signs_categories_list'),
    path('vital-signs/categories/new/', views.vital_signs_category_create, name='vital_signs_category_create'),
    
    # Historial médico por mascota
    path('pets/<int:pet_id>/history/new/', views.medical_history_create, name='medical_history_create'),
    path("pets/<int:pet_id>/history/edit/", views.medical_history_update, name="medical_history_edit"),
    
    # Archivos adjuntos
    path('attentions/<int:attention_id>/attachments/add/', views.file_attachment_create, name='file_attachment_create'),
    
    # Plantillas de signos vitales (nuevas)
    path('vital-signs-templates/', views.vital_signs_templates_list, name='vital_signs_templates_list'),
    path('vital-signs-templates/new/', views.vital_signs_template_create, name='vital_signs_template_create'),
    
    # APIs para signos vitales
    path('api/vital-signs-template/<str:species>/', views.get_vital_signs_template, name='get_vital_signs_template'),
    path('api/parameters-by-species/', views.get_parameters_by_species, name='get_parameters_by_species'),
    
    # Planes de tratamiento
    path('attentions/<int:attention_id>/treatment-plan/add/', views.treatment_plan_create, name='treatment_plan_create'),
    
    # Alta del paciente
    path('attentions/<int:attention_id>/discharge/', views_discharge.patient_discharge, name='patient_discharge'),
    path('discharge/<int:discharge_id>/', views_discharge.discharge_detail, name='discharge_detail'),
    path('discharge/<int:discharge_id>/pdf/', views_discharge.discharge_summary_pdf, name='discharge_summary_pdf'),
    path('discharges/', views_discharge.discharge_list, name='discharge_list'),
    path('discharge/<int:discharge_id>/upload-document/', views_discharge.upload_discharge_document, name='upload_discharge_document'),
    path('api/discharge-stats/', views_discharge.discharge_stats_api, name='discharge_stats_api'),
    
    # Recetas médicas
    path('prescriptions/', include(urls_prescription.urlpatterns)),
]

