from django.urls import path
from . import views
from . import views_tasks
from . import views_api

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
    path('tasks/list/', views_tasks.tasks_list, name='tasks_list'),
    path('tasks/bulk-actions/', views_tasks.bulk_task_actions, name='bulk_task_actions'),
    path('my-tasks/', views_tasks.my_tasks, name='my_tasks'),
    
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
    
    # Informes y alertas
    path('reports/', views.reports, name='reports'),
    path('alerts/', views.alerts, name='alerts'),
    
    # Gestión de veterinarios
    path('veterinarians/', views.veterinarians_management, name='veterinarians_management'),
    path('veterinarians/add/', views.add_veterinarian, name='add_veterinarian'),
    path('veterinarians/<int:vet_id>/', views.get_veterinarian, name='get_veterinarian'),
    path('veterinarians/<int:vet_id>/edit/', views.edit_veterinarian, name='edit_veterinarian'),
    path('veterinarians/<int:vet_id>/toggle-status/', views.toggle_veterinarian_status, name='toggle_veterinarian_status'),
]

