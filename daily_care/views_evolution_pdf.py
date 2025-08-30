from django.http import HttpResponse
from django.template.loader import get_template
from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required
from xhtml2pdf import pisa
from datetime import datetime, date
from .models_evolution import HospitalizationAttention, HourlyEvent
import io


@login_required
def evolution_sheet_pdf(request, attention_id):
    """
    Genera un PDF de la ficha de evolución intrahospitalaria
    """
    # Obtener la atención hospitalaria
    attention = get_object_or_404(HospitalizationAttention, id=attention_id)
    
    # Verificar permisos
    if not request.user.is_superuser:
        if not (attention.veterinarian == request.user or 
                attention.technician == request.user):
            return HttpResponse("No tienes permisos para ver esta ficha", status=403)
    
    # Obtener la fecha seleccionada o usar la fecha actual
    selected_date = request.GET.get('date')
    if selected_date:
        try:
            selected_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
        except ValueError:
            selected_date = date.today()
    else:
        selected_date = date.today()
    
    # Obtener todos los eventos para la fecha seleccionada
    events = HourlyEvent.objects.filter(
        evolution_sheet__attention=attention,
        evolution_sheet__date=selected_date
    ).select_related('evolution_sheet').order_by('hour')
    
    # Organizar eventos por hora y tipo
    events_by_hour = {}
    for hour in range(24):
        events_by_hour[hour] = {
            'drugs': [],
            'parameters': [],
            'notes': []
        }
    
    for event in events:
        hour = event.hour
        if event.event_type == 'F':  # Fármaco/Procedimiento
            events_by_hour[hour]['drugs'].append(event)
        elif event.event_type == 'P':  # Parámetro
            events_by_hour[hour]['parameters'].append(event)
        elif event.event_type == 'N':  # Nota
            events_by_hour[hour]['notes'].append(event)
    
    # Preparar datos para el template
    context = {
        'attention': attention,
        'patient': attention.patient,
        'selected_date': selected_date,
        'events_by_hour': events_by_hour,
        'hours': range(24),
        'generated_at': datetime.now(),
    }
    
    # Renderizar el template
    template = get_template('daily_care/evolution_sheet_pdf.html')
    html = template.render(context)
    
    # Crear el PDF
    result = io.BytesIO()
    pdf = pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
    
    if not pdf.err:
        # Configurar la respuesta HTTP
        response = HttpResponse(result.getvalue(), content_type='application/pdf')
        filename = f"ficha_evolucion_{attention.patient.name}_{selected_date.strftime('%Y%m%d')}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
    
    return HttpResponse('Error al generar el PDF', status=500)


@login_required
def evolution_sheet_print(request, attention_id):
    """
    Vista optimizada para impresión directa desde el navegador
    """
    # Obtener la atención hospitalaria
    attention = get_object_or_404(HospitalizationAttention, id=attention_id)
    
    # Verificar permisos
    if not request.user.is_superuser:
        if not (attention.veterinarian == request.user or 
                attention.technician == request.user):
            return HttpResponse("No tienes permisos para ver esta ficha", status=403)
    
    # Obtener la fecha seleccionada o usar la fecha actual
    selected_date = request.GET.get('date')
    if selected_date:
        try:
            selected_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
        except ValueError:
            selected_date = date.today()
    else:
        selected_date = date.today()
    
    # Obtener todos los eventos para la fecha seleccionada
    events = HourlyEvent.objects.filter(
        evolution_sheet__attention=attention,
        evolution_sheet__date=selected_date
    ).select_related('evolution_sheet').order_by('hour')
    
    # Organizar eventos por hora y tipo
    events_by_hour = {}
    for hour in range(24):
        events_by_hour[hour] = {
            'drugs': [],
            'parameters': [],
            'notes': []
        }
    
    for event in events:
        hour = event.hour
        if event.event_type == 'F':  # Fármaco/Procedimiento
            events_by_hour[hour]['drugs'].append(event)
        elif event.event_type == 'P':  # Parámetro
            events_by_hour[hour]['parameters'].append(event)
        elif event.event_type == 'N':  # Nota
            events_by_hour[hour]['notes'].append(event)
    
    # Preparar datos para el template
    context = {
        'attention': attention,
        'patient': attention.patient,
        'selected_date': selected_date,
        'events_by_hour': events_by_hour,
        'hours': range(24),
        'generated_at': datetime.now(),
    }
    
    return render(request, 'daily_care/evolution_sheet_pdf.html', context)

