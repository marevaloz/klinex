from django.urls import path
from . import views
from . import views_tasks
from . import views_api
from . import views_reports

app_name = 'daily_care'

urlpatterns = [
    # Dashboard y agenda
    path('', views.dashboard, name='dashboard'),
    path('schedule/', views.daily_schedule, name='daily_schedule'),
    path('schedule/dynamic/', views.dynamic_schedule, name='dynamic_schedule'),
    
    # Gestión de tareas
    path('tasks/create/', views.create_task, name='create_task'),
    path('tasks/<int:task_id>/update-status/', views.update_task_status, name='update_task_status'),
    path('tasks/<int:task_id>/', views_tasks.task_detail, name='task_detail'),
    path('tasks/<int:task_id>/edit/', views_tasks.edit_task, name='edit_task'),
    path('tasks/<int:task_id>/execute/', views_tasks.execute_task, name='execute_task'),
    path('tasks/<int:task_id>/reschedule/', views_tasks.reschedule_task, name='reschedule_task'),
    path('tasks/<int:task_id>/duplicate/', views_tasks.duplicate_task, name='duplicate_task'),
    path("tasks/list/", views_tasks.tasks_list, name="tasks_list"),
    path("tasks/bulk-actions/", views_tasks.bulk_task_actions, name="bulk_task_actions"),
    path("my-tasks/", views_tasks.my_tasks, name="my_tasks"),
    
    # Gestión de tipos de tareas
    path("task-types/", views.task_types_management, name="task_types_management"),
    path("task-types/add/", views.add_task_type, name="add_task_type"),
    path("task-types/<int:type_id>/edit/", views.edit_task_type, name="edit_task_type"),
    path("task-types/<int:type_id>/delete/", views.delete_task_type, name="delete_task_type"),
    
    # Gestión de plantillas de tareas
    path("task-templates/", views.task_templates_management, name="task_templates_management"),
    path("task-templates/add/", views.add_task_template, name="add_task_template"),
    path("task-templates/<int:template_id>/edit/", views.edit_task_template, name="edit_task_template"),
    path("task-templates/<int:template_id>/delete/", views.delete_task_template, name="delete_task_template"),
    
    # APIs para la agenda dinámica
    path('api/tasks/', views_api.tasks_api, name='tasks_api'),
    path('api/pet-tasks/<int:pet_id>/<str:date_str>/', views_api.pet_tasks_api, name='pet_tasks_api'),
    path('api/tasks/<int:task_id>/position/', views_api.update_task_position_api, name='update_task_position_api'),
    path('api/tasks/from-template/', views_api.create_task_from_template_api, name='create_task_from_template_api'),
    path('api/tasks/<int:task_id>/delete/', views_api.delete_task_api, name='delete_task_api'),
    path('api/task-types/', views_api.task_types_api, name='task_types_api'),
    path('api/task-templates/', views_api.task_templates_api, name='task_templates_api'),
    path('api/pets/', views_api.pets_api, name='pets_api'),
    path('api/veterinarians/', views_api.veterinarians_api, name='veterinarians_api'),
    path('api/dashboard-stats/', views_api.dashboard_stats_api, name='dashboard_stats_api'),
    path('api/calendar-events/', views_api.calendar_events_api, name='calendar_events_api'),
    
    # Reportes
    path('reports/', views_reports.reports_dashboard, name='reports_dashboard'),
    path('reports/create/', views_reports.create_report, name='create_report'),
    path('reports/<int:report_id>/', views_reports.report_detail, name='report_detail'),
    path('reports/list/', views_reports.reports_list, name='reports_list'),
    path('reports/quick/', views_reports.quick_report, name='quick_report'),
    path('reports/<int:report_id>/export/', views_reports.export_report, name='export_report'),
    path('reports/<int:report_id>/delete/', views_reports.delete_report, name='delete_report'),
    path('analytics/', views_reports.performance_analytics, name='performance_analytics'),
    path('api/analytics/', views_reports.analytics_api, name='analytics_api'),
    
    # Informes y alertas (legacy)
    path('alerts/', views.alerts, name='alerts'),
    
    # Gestión de veterinarios
    path('veterinarians/', views.veterinarians_management, name='veterinarians_management'),
    path('veterinarians/add/', views.add_veterinarian, name='add_veterinarian'),
    path('veterinarians/<int:vet_id>/', views.get_veterinarian, name='get_veterinarian'),
    path('veterinarians/<int:vet_id>/edit/', views.edit_veterinarian, name='edit_veterinarian'),
    path('veterinarians/<int:vet_id>/toggle-status/', views.toggle_veterinarian_status, name='toggle_veterinarian_status'),
    path("alerts/mark-read/<int:alert_id>/", views.mark_alert_as_read, name="mark_alert_as_read"),
    path("alerts/mark-all-read/", views.mark_all_as_read, name="mark_all_as_read"),
]
# Importar URLs del módulo de evolución intrahospitalaria
from django.urls import include
from . import views_evolution, views_evolution_pdf, views_evolution_table

# Agregar al final de urlpatterns
urlpatterns += [
    # Módulo de Ficha de Evolución Intrahospitalaria
    path('evolution/', views_evolution.evolution_dashboard, name='evolution_dashboard'),
    path('evolution/table/', views_evolution_table.evolution_dashboard_table, name='evolution_dashboard_table'),
    path('evolution/sheet/', views_evolution.evolution_sheet, name='evolution_sheet'),
    path('evolution/sheet/<int:attention_id>/', views_evolution.evolution_sheet, name='evolution_sheet'),
    path('evolution/sheet/<int:attention_id>/pdf/', views_evolution_pdf.evolution_sheet_pdf, name='evolution_sheet_pdf'),
    path('evolution/sheet/<int:attention_id>/print/', views_evolution_pdf.evolution_sheet_print, name='evolution_sheet_print'),
    path('evolution/api/attention/create/', views_evolution.create_attention, name='create_attention_api'),
    path('evolution/api/attention/<int:attention_id>/hour/<int:hour>/event/create/', views_evolution.create_hourly_event, name='create_event_api'),
    path('evolution/api/attention/<int:attention_id>/hour/<int:hour>/events/', views_evolution.get_hourly_events, name='get_events_api'),
    path('evolution/api/data/', views_evolution_table.evolution_dashboard_data, name='evolution_dashboard_data'),
]

