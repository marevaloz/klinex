from django.urls import path
from . import views_evolution, views_evolution_pdf, views_evolution_table, views_evolution_edit

app_name = 'evolution'

urlpatterns = [
    # Dashboard
    path('', views_evolution.evolution_dashboard, name='evolution_dashboard'),
    path('table/', views_evolution_table.evolution_dashboard_table, name='evolution_dashboard_table'),
    
    # Ficha de evolución
    path('sheet/', views_evolution.evolution_sheet, name='evolution_sheet'),  # Sin parámetro obligatorio
    path('sheet/<int:attention_id>/', views_evolution.evolution_sheet, name='evolution_sheet'),
    
    # PDF e impresión
    path('sheet/<int:attention_id>/pdf/', views_evolution_pdf.evolution_sheet_pdf, name='evolution_sheet_pdf'),
    path('sheet/<int:attention_id>/print/', views_evolution_pdf.evolution_sheet_print, name='evolution_sheet_print'),
    
    # APIs
    path('api/attention/create/', views_evolution.create_attention, name='create_attention_api'),
    path('api/attention/<int:attention_id>/hour/<int:hour>/event/create/', views_evolution.create_hourly_event, name='create_event_api'),
    path('api/attention/<int:attention_id>/hour/<int:hour>/events/', views_evolution.get_hourly_events, name='get_events_api'),
    path('api/data/', views_evolution_table.evolution_dashboard_data, name='evolution_dashboard_data'),
    
    # APIs para edición de eventos
    path('api/event/<int:event_id>/', views_evolution_edit.get_event_detail, name='get_event_detail_api'),
    path('api/event/<int:event_id>/update/', views_evolution_edit.update_event, name='update_event_api'),
    path('api/event/<int:event_id>/delete/', views_evolution_edit.delete_event, name='delete_event_api'),
]

