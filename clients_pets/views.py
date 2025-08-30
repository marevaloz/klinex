from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, Count, Prefetch
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from accounts.views import RoleRequiredMixin
from .models import Owner, Pet, PetOwnership, CustomFieldDefinition
from .forms import OwnerForm, PetForm, PetOwnershipForm, OwnerSearchForm, PetSearchForm

# ============================================================================
# VISTAS PARA DUEÑOS (OWNERS)
# ============================================================================

@login_required
def owners_list(request):
    """
    Vista para listar todos los dueños con búsqueda y paginación
    """
    search_form = OwnerSearchForm(request.GET)
    owners = Owner.objects.filter(is_active=True).annotate(
        pets_count=Count('pets', filter=Q(pets__is_active=True))
    ).order_by('last_name', 'first_name')
    
    # Aplicar filtros de búsqueda
    if search_form.is_valid():
        search_query = search_form.cleaned_data.get('search')
        if search_query:
            owners = owners.filter(
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query) |
                Q(rut_passport__icontains=search_query) |
                Q(email__icontains=search_query) |
                Q(phone_primary__icontains=search_query)
            )
    
    # Paginación
    paginator = Paginator(owners, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'title': 'Gestión de Clientes - KlinexIA',
        'page_obj': page_obj,
        'search_form': search_form,
        'total_owners': owners.count(),
    }
    return render(request, 'clients_pets/owners_list.html', context)

@login_required
def owner_detail(request, pk):
    """
    Vista detallada de un dueño
    """
    owner = get_object_or_404(Owner, pk=pk, is_active=True)
    pets = owner.pets.filter(is_active=True).order_by('name')
    
    context = {
        'title': f'{owner.get_full_name()} - Detalles del Cliente',
        'owner': owner,
        'pets': pets,
    }
    return render(request, 'clients_pets/owner_detail.html', context)

@login_required
def owner_create(request):
    """
    Vista para crear un nuevo dueño
    """
    if request.method == 'POST':
        form = OwnerForm(request.POST)
        if form.is_valid():
            owner = form.save()
            messages.success(request, f'Cliente {owner.get_full_name()} creado exitosamente.')
            return redirect('clients_pets:owner_detail', pk=owner.pk)
    else:
        form = OwnerForm()
    
    context = {
        'title': 'Nuevo Cliente - KlinexIA',
        'form': form,
        'action': 'Crear',
    }
    return render(request, 'clients_pets/owner_form.html', context)

@login_required
def owner_edit(request, pk):
    """
    Vista para editar un dueño existente
    """
    owner = get_object_or_404(Owner, pk=pk, is_active=True)
    
    if request.method == 'POST':
        form = OwnerForm(request.POST, instance=owner)
        if form.is_valid():
            owner = form.save()
            messages.success(request, f'Cliente {owner.get_full_name()} actualizado exitosamente.')
            return redirect('clients_pets:owner_detail', pk=owner.pk)
    else:
        form = OwnerForm(instance=owner)
    
    context = {
        'title': f'Editar Cliente: {owner.get_full_name()}',
        'form': form,
        'owner': owner,
        'action': 'Actualizar',
    }
    return render(request, 'clients_pets/owner_form.html', context)

@login_required
def owner_delete(request, pk):
    """
    Vista para eliminar (desactivar) un dueño
    """
    owner = get_object_or_404(Owner, pk=pk, is_active=True)
    
    if request.method == 'POST':
        owner.is_active = False
        owner.save()
        messages.success(request, f'Cliente {owner.get_full_name()} eliminado exitosamente.')
        return redirect('clients_pets:owners_list')
    
    context = {
        'title': f'Eliminar Cliente: {owner.get_full_name()}',
        'owner': owner,
        'pets_count': owner.pets.filter(is_active=True).count(),
    }
    return render(request, 'clients_pets/owner_confirm_delete.html', context)

# ============================================================================
# VISTAS PARA MASCOTAS (PETS)
# ============================================================================

@login_required
def pets_list(request):
    """
    Vista para listar todas las mascotas con búsqueda y paginación
    """
    search_form = PetSearchForm(request.GET)
    pets = Pet.objects.filter(is_active=True).prefetch_related(
        Prefetch(
            'petownership_set',
            queryset=PetOwnership.objects.filter(is_primary=True),
            to_attr='primary_ownership_cache'
        )
    ).order_by('name')
    
    # Aplicar filtros de búsqueda
    if search_form.is_valid():
        search_query = search_form.cleaned_data.get('search')
        species = search_form.cleaned_data.get('species')
        
        if search_query:
            pets = pets.filter(
                Q(name__icontains=search_query) |
                Q(breed__icontains=search_query) |
                Q(chip_number__icontains=search_query) |
                Q(owners__first_name__icontains=search_query) |
                Q(owners__last_name__icontains=search_query)
            ).distinct()
        
        if species:
            pets = pets.filter(species=species)
    
    # Aplicar filtros adicionales desde GET parameters
    gender = request.GET.get('gender')
    if gender:
        pets = pets.filter(gender=gender)
    
    # Paginación
    paginator = Paginator(pets, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'title': 'Gestión de Mascotas - KlinexIA',
        'page_obj': page_obj,
        'pets': page_obj.object_list,  # Agregar pets para el template
        'search_form': search_form,
        'total_pets': pets.count(),
        'species_choices': Pet.SPECIES_CHOICES,  # Agregar opciones de especies
        'gender_choices': Pet.GENDER_CHOICES,    # Agregar opciones de género
    }
    return render(request, 'clients_pets/pets_list.html', context)

@login_required
def pet_detail(request, pk):
    """
    Vista detallada de una mascota
    """
    pet = get_object_or_404(Pet, pk=pk, is_active=True)
    owners = pet.get_all_owners()
    primary_owner = pet.get_primary_owner()
    
    # Obtener historial médico si existe
    medical_history = getattr(pet, 'medical_history', None)
    
    # Últimas atenciones
    recent_attentions = pet.attentions.order_by('-date_time')[:5]
    
    context = {
        'title': f'{pet.name} - Detalles de la Mascota',
        'pet': pet,
        'owners': owners,
        'primary_owner': primary_owner,
        'medical_history': medical_history,
        'recent_attentions': recent_attentions,
    }
    return render(request, 'clients_pets/pet_detail.html', context)

@login_required
def pet_create(request):
    """
    Vista para crear una nueva mascota
    """
    if request.method == 'POST':
        form = PetForm(request.POST, request.FILES)
        if form.is_valid():
            pet = form.save()
            
            # Crear relación con el dueño principal
            primary_owner_id = form.cleaned_data.get("primary_owner").id
            if primary_owner_id:
                PetOwnership.objects.create(
                    pet=pet,
                    owner_id=primary_owner_id,
                    is_primary=True,
                    relationship='Propietario'
                )
            
            messages.success(request, f'Mascota {pet.name} creada exitosamente.')
            return redirect('clients_pets:pet_detail', pk=pet.pk)
    else:
        form = PetForm()
    
    context = {
        'title': 'Nueva Mascota - KlinexIA',
        'form': form,
        'action': 'Crear',
    }
    return render(request, 'clients_pets/pet_form.html', context)

@login_required
def pet_edit(request, pk):
    """
    Vista para editar una mascota existente
    """
    pet = get_object_or_404(Pet, pk=pk, is_active=True)
    
    if request.method == 'POST':
        form = PetForm(request.POST, request.FILES, instance=pet)
        if form.is_valid():
            pet = form.save()
            messages.success(request, f'Mascota {pet.name} actualizada exitosamente.')
            return redirect('clients_pets:pet_detail', pk=pet.pk)
    else:
        form = PetForm(instance=pet)
    
    context = {
        'title': f'Editar Mascota: {pet.name}',
        'form': form,
        'pet': pet,
        'action': 'Actualizar',
    }
    return render(request, 'clients_pets/pet_form.html', context)

@login_required
def pet_delete(request, pk):
    """
    Vista para eliminar (desactivar) una mascota
    """
    pet = get_object_or_404(Pet, pk=pk, is_active=True)
    
    if request.method == 'POST':
        pet.is_active = False
        pet.save()
        messages.success(request, f'Mascota {pet.name} eliminada exitosamente.')
        return redirect('clients_pets:pets_list')
    
    context = {
        'title': f'Eliminar Mascota: {pet.name}',
        'pet': pet,
        'attentions_count': pet.attentions.count(),
    }
    return render(request, 'clients_pets/pet_confirm_delete.html', context)

# ============================================================================
# VISTAS PARA GESTIÓN DE RELACIONES DUEÑO-MASCOTA
# ============================================================================

@login_required
def pet_add_owner(request, pet_pk):
    """
    Vista para agregar un dueño adicional a una mascota
    """
    pet = get_object_or_404(Pet, pk=pet_pk, is_active=True)
    
    if request.method == 'POST':
        form = PetOwnershipForm(request.POST)
        if form.is_valid():
            ownership = form.save(commit=False)
            ownership.pet = pet
            ownership.save()
            messages.success(request, f'Dueño agregado a {pet.name} exitosamente.')
            return redirect('clients_pets:pet_detail', pk=pet.pk)
    else:
        form = PetOwnershipForm()
    
    context = {
        'title': f'Agregar Dueño a {pet.name}',
        'form': form,
        'pet': pet,
    }
    return render(request, 'clients_pets/pet_add_owner.html', context)

@login_required
@require_http_methods(["POST"])
def pet_remove_owner(request, pet_pk, owner_pk):
    """
    Vista para remover un dueño de una mascota
    """
    pet = get_object_or_404(Pet, pk=pet_pk, is_active=True)
    ownership = get_object_or_404(PetOwnership, pet=pet, owner_id=owner_pk)
    
    # No permitir eliminar si es el único dueño
    if pet.owners.count() <= 1:
        messages.error(request, 'No se puede eliminar el único dueño de la mascota.')
    else:
        owner_name = ownership.owner.get_full_name()
        ownership.delete()
        messages.success(request, f'Dueño {owner_name} removido de {pet.name}.')
    
    return redirect('clients_pets:pet_detail', pk=pet.pk)

# ============================================================================
# VISTAS API PARA BÚSQUEDAS DINÁMICAS
# ============================================================================

@login_required
@require_http_methods(["GET"])
def owners_api(request):
    """
    API para búsqueda de dueños (para autocompletado)
    """
    query = request.GET.get('q', '')
    owners = Owner.objects.filter(
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query) |
        Q(rut_passport__icontains=query),
        is_active=True
    )[:10]
    
    data = [{
        'id': owner.id,
        'text': f"{owner.get_full_name()} ({owner.rut_passport})",
        'rut': owner.rut_passport,
        'email': owner.email,
        'phone': owner.get_primary_phone(),
    } for owner in owners]
    
    return JsonResponse({'results': data})

@login_required
@require_http_methods(["GET"])
def pets_api(request):
    """
    API para búsqueda de mascotas (para autocompletado)
    """
    query = request.GET.get('q', '')
    owner_id = request.GET.get('owner_id')
    
    pets = Pet.objects.filter(is_active=True)
    
    if query:
        pets = pets.filter(
            Q(name__icontains=query) |
            Q(breed__icontains=query) |
            Q(chip_number__icontains=query)
        )
    
    if owner_id:
        pets = pets.filter(owners__id=owner_id)
    
    pets = pets[:10]
    
    data = [{
        'id': pet.id,
        'text': f"{pet.name} ({pet.get_species_display()})",
        'species': pet.species,
        'breed': pet.breed,
        'age': pet.get_age(),
        'primary_owner': pet.get_primary_owner().get_full_name() if pet.get_primary_owner() else '',
    } for pet in pets]
    
    return JsonResponse({'results': data})

# ============================================================================
# VISTA PRINCIPAL DEL MÓDULO
# ============================================================================

@login_required
def clients_pets_dashboard(request):
    """
    Dashboard principal del módulo de clientes y mascotas
    """
    # Estadísticas básicas
    total_owners = Owner.objects.filter(is_active=True).count()
    total_pets = Pet.objects.filter(is_active=True).count()
    
    # Últimos registros
    recent_owners = Owner.objects.filter(is_active=True).order_by('-created_at')[:5]
    recent_pets = Pet.objects.filter(is_active=True).order_by('-created_at')[:5]
    
    # Estadísticas por especie
    species_stats = Pet.objects.filter(is_active=True).values('species').annotate(
        count=Count('id')
    ).order_by('-count')
    
    context = {
        'title': 'Clientes y Mascotas - KlinexIA',
        'total_owners': total_owners,
        'total_pets': total_pets,
        'recent_owners': recent_owners,
        'recent_pets': recent_pets,
        'species_stats': species_stats,
    }
    return render(request, 'clients_pets/dashboard.html', context)

