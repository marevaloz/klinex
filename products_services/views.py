from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum, F
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from accounts.decorators import role_required, admin_required
from accounts.views import RoleRequiredMixin
from .models import Product, Service, ProductCategory, ServiceCategory, Sale, SaleItem, Discount, Prescription
from .forms import ProductForm, ServiceForm, ProductCategoryForm, ServiceCategoryForm, SaleForm, SaleItemForm, DiscountForm, PrescriptionForm, ProductSearchForm, ServiceSearchForm, SaleSearchForm
from clients_pets.models import Pet, Owner
from decimal import Decimal
import qrcode
from io import BytesIO
import base64

# ============================================================================
# VISTAS PARA PRODUCTOS
# ============================================================================

@login_required
def products_list(request):
    """
    Vista para listar todos los productos con búsqueda y paginación
    """
    search_form = ProductSearchForm(request.GET)
    products = Product.objects.filter(is_active=True).select_related('category').order_by('name')
    
    # Aplicar filtros de búsqueda
    if search_form.is_valid():
        search_query = search_form.cleaned_data.get('search')
        category = search_form.cleaned_data.get('category')
        
        if search_query:
            products = products.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(sku__icontains=search_query)
            )
        
        if category:
            products = products.filter(category=category)
    
    # Paginación
    paginator = Paginator(products, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'title': 'Gestión de Productos - KlinexIA',
        'page_obj': page_obj,
        'search_form': search_form,
        'total_products': products.count(),
    }
    return render(request, 'products_services/products_list.html', context)

@login_required
def product_detail(request, pk):
    """
    Vista detallada de un producto
    """
    product = get_object_or_404(Product, pk=pk, is_active=True)
    
    # Últimas ventas del producto
    recent_sales = SaleItem.objects.filter(
        product=product,
        sale__status='completed'
    ).select_related('sale').order_by('-sale__date')[:10]
    
    context = {
        'title': f'{product.name} - Detalles del Producto',
        'product': product,
        'recent_sales': recent_sales,
    }
    return render(request, 'products_services/product_detail.html', context)

@login_required
@role_required(['admin', 'veterinario'])
def product_create(request):
    """
    Vista para crear un nuevo producto
    """
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Producto {product.name} creado exitosamente.')
            return redirect('products_services:product_detail', pk=product.pk)
    else:
        form = ProductForm()
    
    context = {
        'title': 'Nuevo Producto - KlinexIA',
        'form': form,
        'action': 'Crear',
    }
    return render(request, 'products_services/product_form.html', context)

@login_required
@role_required(['admin', 'veterinario'])
def product_edit(request, pk):
    """
    Vista para editar un producto existente
    """
    product = get_object_or_404(Product, pk=pk, is_active=True)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Producto {product.name} actualizado exitosamente.')
            return redirect('products_services:product_detail', pk=product.pk)
    else:
        form = ProductForm(instance=product)
    
    context = {
        'title': f'Editar Producto: {product.name}',
        'form': form,
        'product': product,
        'action': 'Actualizar',
    }
    return render(request, 'products_services/product_form.html', context)

@login_required
@admin_required
def product_delete(request, pk):
    """
    Vista para eliminar (desactivar) un producto
    """
    product = get_object_or_404(Product, pk=pk, is_active=True)
    
    if request.method == 'POST':
        product.is_active = False
        product.save()
        messages.success(request, f'Producto {product.name} eliminado exitosamente.')
        return redirect('products_services:products_list')
    
    context = {
        'title': f'Eliminar Producto: {product.name}',
        'product': product,
        'sales_count': SaleItem.objects.filter(product=product).count(),
    }
    return render(request, 'products_services/product_confirm_delete.html', context)

# ============================================================================
# VISTAS PARA SERVICIOS
# ============================================================================

@login_required
def services_list(request):
    """
    Vista para listar todos los servicios con búsqueda y paginación
    """
    search_form = ServiceSearchForm(request.GET)
    services = Service.objects.filter(is_active=True).select_related('category').order_by('name')
    
    # Aplicar filtros de búsqueda
    if search_form.is_valid():
        search_query = search_form.cleaned_data.get('search')
        category = search_form.cleaned_data.get('category')
        
        if search_query:
            services = services.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query)
            )
        
        if category:
            services = services.filter(category=category)
    
    # Paginación
    paginator = Paginator(services, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'title': 'Gestión de Servicios - KlinexIA',
        'page_obj': page_obj,
        'search_form': search_form,
        'total_services': services.count(),
    }
    return render(request, 'products_services/services_list.html', context)

@login_required
def service_detail(request, pk):
    """
    Vista detallada de un servicio
    """
    service = get_object_or_404(Service, pk=pk, is_active=True)
    
    # Últimas ventas del servicio
    recent_sales = SaleItem.objects.filter(
        service=service,
        sale__status='completed'
    ).select_related('sale').order_by('-sale__date')[:10]
    
    context = {
        'title': f'{service.name} - Detalles del Servicio',
        'service': service,
        'recent_sales': recent_sales,
    }
    return render(request, 'products_services/service_detail.html', context)

@login_required
@role_required(['admin', 'veterinario'])
def service_create(request):
    """
    Vista para crear un nuevo servicio
    """
    if request.method == 'POST':
        form = ServiceForm(request.POST)
        if form.is_valid():
            service = form.save()
            messages.success(request, f'Servicio {service.name} creado exitosamente.')
            return redirect('products_services:service_detail', pk=service.pk)
    else:
        form = ServiceForm()
    
    context = {
        'title': 'Nuevo Servicio - KlinexIA',
        'form': form,
        'action': 'Crear',
    }
    return render(request, 'products_services/service_form.html', context)

@login_required
@role_required(['admin', 'veterinario'])
def service_edit(request, pk):
    """
    Vista para editar un servicio existente
    """
    service = get_object_or_404(Service, pk=pk, is_active=True)
    
    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            service = form.save()
            messages.success(request, f'Servicio {service.name} actualizado exitosamente.')
            return redirect('products_services:service_detail', pk=service.pk)
    else:
        form = ServiceForm(instance=service)
    
    context = {
        'title': f'Editar Servicio: {service.name}',
        'form': form,
        'service': service,
        'action': 'Actualizar',
    }
    return render(request, 'products_services/service_form.html', context)

@login_required
@admin_required
def service_delete(request, pk):
    """
    Vista para eliminar (desactivar) un servicio
    """
    service = get_object_or_404(Service, pk=pk, is_active=True)
    
    if request.method == 'POST':
        service.is_active = False
        service.save()
        messages.success(request, f'Servicio {service.name} eliminado exitosamente.')
        return redirect('products_services:services_list')
    
    context = {
        'title': f'Eliminar Servicio: {service.name}',
        'service': service,
        'sales_count': SaleItem.objects.filter(service=service).count(),
    }
    return render(request, 'products_services/service_confirm_delete.html', context)

# ============================================================================
# VISTAS PARA VENTAS
# ============================================================================

@login_required
def sales_list(request):
    """
    Vista para listar todas las ventas con búsqueda y paginación
    """
    search_form = SaleSearchForm(request.GET)
    sales = Sale.objects.all().select_related('customer', 'pet', 'created_by').order_by('-date')
    
    # Aplicar filtros de búsqueda
    if search_form.is_valid():
        search_query = search_form.cleaned_data.get('search')
        status = search_form.cleaned_data.get('status')
        date_from = search_form.cleaned_data.get('date_from')
        date_to = search_form.cleaned_data.get('date_to')
        
        if search_query:
            sales = sales.filter(
                Q(customer__first_name__icontains=search_query) |
                Q(customer__last_name__icontains=search_query) |
                Q(pet__name__icontains=search_query) |
                Q(invoice_number__icontains=search_query)
            )
        
        if status:
            sales = sales.filter(status=status)
        
        if date_from:
            sales = sales.filter(date__gte=date_from)
        
        if date_to:
            sales = sales.filter(date__lte=date_to)
    
    # Paginación
    paginator = Paginator(sales, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'title': 'Gestión de Ventas - KlinexIA',
        'page_obj': page_obj,
        'search_form': search_form,
        'total_sales': sales.count(),
    }
    return render(request, 'products_services/sales_list.html', context)

@login_required
def sale_detail(request, pk):
    """
    Vista detallada de una venta
    """
    sale = get_object_or_404(Sale, pk=pk)
    sale_items = sale.items.all().select_related('product', 'service')
    
    context = {
        'title': f'Venta #{sale.invoice_number} - Detalles',
        'sale': sale,
        'sale_items': sale_items,
    }
    return render(request, 'products_services/sale_detail.html', context)

@login_required
@role_required(['admin', 'veterinario', 'recepcionista'])
def sale_create(request):
    """
    Vista para crear una nueva venta
    """
    if request.method == 'POST':
        form = SaleForm(request.POST)
        if form.is_valid():
            sale = form.save(commit=False)
            sale.created_by = request.user
            sale.save()
            messages.success(request, f'Venta #{sale.invoice_number} creada exitosamente.')
            return redirect('products_services:sale_detail', pk=sale.pk)
    else:
        form = SaleForm()
    
    context = {
        'title': 'Nueva Venta - KlinexIA',
        'form': form,
        'action': 'Crear',
    }
    return render(request, 'products_services/sale_form.html', context)

# ============================================================================
# VISTAS PARA RECETAS
# ============================================================================

@login_required
@role_required(['admin', 'veterinario'])
def prescription_create(request):
    """
    Vista para crear una nueva receta
    """
    if request.method == 'POST':
        form = PrescriptionForm(request.POST)
        if form.is_valid():
            prescription = form.save(commit=False)
            prescription.veterinarian = request.user
            prescription.save()
            
            # Generar código QR
            qr_data = f"Receta #{prescription.prescription_number} - {prescription.pet.name} - {prescription.veterinarian.get_full_name()}"
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(qr_data)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            prescription.qr_code = qr_code_base64
            prescription.save()
            
            messages.success(request, f'Receta #{prescription.prescription_number} creada exitosamente.')
            return redirect('products_services:prescription_detail', pk=prescription.pk)
    else:
        form = PrescriptionForm()
    
    context = {
        'title': 'Nueva Receta - KlinexIA',
        'form': form,
        'action': 'Crear',
    }
    return render(request, 'products_services/prescription_form.html', context)

@login_required
def prescription_detail(request, pk):
    """
    Vista detallada de una receta
    """
    prescription = get_object_or_404(Prescription, pk=pk)
    
    context = {
        'title': f'Receta #{prescription.prescription_number}',
        'prescription': prescription,
    }
    return render(request, 'products_services/prescription_detail.html', context)

# ============================================================================
# VISTAS API PARA BÚSQUEDAS DINÁMICAS
# ============================================================================

@login_required
@require_http_methods(["GET"])
def products_api(request):
    """
    API para búsqueda de productos (para autocompletado)
    """
    query = request.GET.get('q', '')
    category_id = request.GET.get('category_id')
    
    products = Product.objects.filter(is_active=True)
    
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(sku__icontains=query)
        )
    
    if category_id:
        products = products.filter(category_id=category_id)
    
    products = products[:10]
    
    data = [{
        'id': product.id,
        'text': f"{product.name} ({product.sku})",
        'price': str(product.price),
        'unit': product.unit,
        'stock': product.stock_quantity,
    } for product in products]
    
    return JsonResponse({'results': data})

@login_required
@require_http_methods(["GET"])
def services_api(request):
    """
    API para búsqueda de servicios (para autocompletado)
    """
    query = request.GET.get('q', '')
    category_id = request.GET.get('category_id')
    
    services = Service.objects.filter(is_active=True)
    
    if query:
        services = services.filter(name__icontains=query)
    
    if category_id:
        services = services.filter(category_id=category_id)
    
    services = services[:10]
    
    data = [{
        'id': service.id,
        'text': service.name,
        'price': str(service.price),
        'duration': service.estimated_duration,
    } for service in services]
    
    return JsonResponse({'results': data})

# ============================================================================
# VISTA PRINCIPAL DEL MÓDULO
# ============================================================================

@login_required
def products_services_dashboard(request):
    """
    Dashboard principal del módulo de productos y servicios
    """
    # Estadísticas básicas
    total_products = Product.objects.filter(is_active=True).count()
    total_services = Service.objects.filter(is_active=True).count()
    total_sales = Sale.objects.filter(status='completed').count()
    
    # Productos con bajo stock
    low_stock_products = Product.objects.filter(
        is_active=True,
        stock__lte=F('min_stock')
    )[:10]
    
    # Productos más vendidos
    top_products = Product.objects.filter(
        is_active=True,
        saleitem__sale__status='completed'
    ).annotate(
        total_sold=Sum('saleitem__quantity')
    ).order_by('-total_sold')[:10]
    
    # Servicios más solicitados
    top_services = Service.objects.filter(
        is_active=True,
        saleitem__sale__status='completed'
    ).annotate(
        total_sold=Count('saleitem')
    ).order_by('-total_sold')[:10]
    
    # Ventas recientes
    recent_sales = Sale.objects.all().select_related(
        'customer', 'pet', 'created_by'
    ).order_by('-sale_date')[:10]
    
    context = {
        'title': 'Productos y Servicios - KlinexIA',
        'total_products': total_products,
        'total_services': total_services,
        'total_sales': total_sales,
        'low_stock_products': low_stock_products,
        'top_products': top_products,
        'top_services': top_services,
        'recent_sales': recent_sales,
    }
    return render(request, 'products_services/dashboard.html', context)

