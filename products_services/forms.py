from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Product, Service, ProductCategory, ServiceCategory, Sale, SaleItem, Discount, Prescription
from clients_pets.models import Pet, Owner
from accounts.models import User
import json
from decimal import Decimal


class ProductForm(forms.ModelForm):
    """
    Formulario para crear y editar productos
    """
    
    class Meta:
        model = Product
        fields = [
            'name', 'description', 'sku', 'category', 'price', 'cost', 'unit', 
            'stock', 'min_stock', 'conversion_rules', 'active_ingredient',
            'concentration', 'laboratory', 'requires_prescription', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del producto'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción del producto...'
            }),
            'sku': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Código SKU'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'unit': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Unidad (ej: mg, ml, unidad)'
            }),
            'cost': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'min_stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'conversion_rules': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Reglas de conversión en formato JSON...'
            }),
            'active_ingredient': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Principio activo'
            }),
            'concentration': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Concentración'
            }),
            'laboratory': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Laboratorio'
            }),
            'requires_prescription': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'name': 'Nombre',
            'description': 'Descripción',
            'sku': 'Código SKU',
            'category': 'Categoría',
            'price': 'Precio',
            'cost': 'Costo',
            'unit': 'Unidad',
            'stock': 'Stock',
            'min_stock': 'Stock Mínimo',
            'conversion_rules': 'Reglas de Conversión',
            'active_ingredient': 'Principio Activo',
            'concentration': 'Concentración',
            'laboratory': 'Laboratorio',
            'requires_prescription': 'Requiere Receta',
            'is_active': 'Activo',
        }
    
    def clean_conversion_rules(self):
        conversion_rules = self.cleaned_data.get('conversion_rules')
        if conversion_rules:
            try:
                json.loads(conversion_rules)
            except json.JSONDecodeError:
                raise ValidationError('Las reglas de conversión deben estar en formato JSON válido.')
        return conversion_rules
    
    def clean(self):
        cleaned_data = super().clean()
        min_stock = cleaned_data.get('min_stock')
        stock = cleaned_data.get('stock')
        
        if min_stock and stock and min_stock > stock:
            raise ValidationError('El stock mínimo no puede ser mayor al stock actual.')
        
        return cleaned_data


class ServiceForm(forms.ModelForm):
    """
    Formulario para crear y editar servicios
    """
    
    class Meta:
        model = Service
        fields = [
            'name', 'description', 'category', 'price', 'duration_minutes',
            'requires_appointment', 'requires_veterinarian', 'notes', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del servicio'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción del servicio...'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'duration_minutes': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'placeholder': 'Duración en minutos'
            }),
            'requires_appointment': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'requires_veterinarian': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas adicionales...'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'name': 'Nombre',
            'description': 'Descripción',
            'category': 'Categoría',
            'price': 'Precio',
            'duration_minutes': 'Duración (minutos)',
            'requires_appointment': 'Requiere Cita',
            'requires_veterinarian': 'Requiere Veterinario',
            'notes': 'Notas',
            'is_active': 'Activo',
        }


class ProductCategoryForm(forms.ModelForm):
    """
    Formulario para crear y editar categorías de productos
    """
    
    class Meta:
        model = ProductCategory
        fields = ['name', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la categoría'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción de la categoría...'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'name': 'Nombre',
            'description': 'Descripción',
            'is_active': 'Activa',
        }


class ServiceCategoryForm(forms.ModelForm):
    """
    Formulario para crear y editar categorías de servicios
    """
    
    class Meta:
        model = ServiceCategory
        fields = ['name', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la categoría'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción de la categoría...'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'name': 'Nombre',
            'description': 'Descripción',
            'is_active': 'Activa',
        }


class SaleForm(forms.ModelForm):
    """
    Formulario para crear y editar ventas
    """
    
    class Meta:
        model = Sale
        fields = [
            'customer', 'pet', 'sale_date', 'payment_method', 'notes'
        ]
        widgets = {
            'customer': forms.Select(attrs={
                'class': 'form-control'
            }),
            'pet': forms.Select(attrs={
                'class': 'form-control'
            }),
            'sale_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'payment_method': forms.Select(attrs={
                'class': 'form-control'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Notas adicionales...'
            }),
        }
        labels = {
            'customer': 'Cliente',
            'pet': 'Mascota',
            'sale_date': 'Fecha de Venta',
            'payment_method': 'Método de Pago',
            'notes': 'Notas',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtrar solo clientes activos
        self.fields['customer'].queryset = Owner.objects.filter(is_active=True).order_by('last_name', 'first_name')
        
        # Filtrar solo mascotas activas
        self.fields['pet'].queryset = Pet.objects.filter(is_active=True).order_by('name')
        
        # Establecer fecha por defecto
        if not self.instance.pk:
            self.fields['date'].initial = timezone.now()


class SaleItemForm(forms.ModelForm):
    """
    Formulario para crear y editar items de venta
    """
    
    class Meta:
        model = SaleItem
        fields = [
            'product', 'service', 'quantity', 'unit_price', 'discount_amount'
        ]
        widgets = {
            'product': forms.Select(attrs={
                'class': 'form-control'
            }),
            'service': forms.Select(attrs={
                'class': 'form-control'
            }),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'step': '0.01'
            }),
            'unit_price': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'discount_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
        }
        labels = {
            'product': 'Producto',
            'service': 'Servicio',
            'quantity': 'Cantidad',
            'unit_price': 'Precio Unitario',
            'discount_amount': 'Descuento',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtrar solo productos y servicios activos
        self.fields['product'].queryset = Product.objects.filter(is_active=True).order_by('name')
        self.fields['service'].queryset = Service.objects.filter(is_active=True).order_by('name')
        
        # Hacer que producto y servicio no sean requeridos (uno de los dos debe estar)
        self.fields['product'].required = False
        self.fields['service'].required = False
    
    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')
        service = cleaned_data.get('service')
        
        if not product and not service:
            raise ValidationError('Debe seleccionar un producto o un servicio.')
        
        if product and service:
            raise ValidationError('No puede seleccionar un producto y un servicio al mismo tiempo.')
        
        return cleaned_data


class DiscountForm(forms.ModelForm):
    """
    Formulario para crear y editar descuentos
    """
    
    class Meta:
        model = Discount
        fields = [
            'name', 'description', 'discount_type', 'value', 'min_amount', 'max_amount',
            'start_date', 'end_date', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del descuento'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción del descuento...'
            }),
            'discount_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'value': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'min_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'max_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'name': 'Nombre',
            'description': 'Descripción',
            'discount_type': 'Tipo de Descuento',
            'value': 'Valor',
            'min_amount': 'Monto Mínimo',
            'max_amount': 'Monto Máximo',
            'start_date': 'Fecha de Inicio',
            'end_date': 'Fecha de Fin',
            'is_active': 'Activo',
        }
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date > end_date:
            raise ValidationError('La fecha de inicio no puede ser posterior a la fecha de fin.')
        
        return cleaned_data


class PrescriptionForm(forms.ModelForm):
    """
    Formulario para crear y editar recetas
    """
    
    class Meta:
        model = Prescription
        fields = [
            'attention', 'medications', 'instructions', 'template_style'
        ]
        widgets = {
            'attention': forms.Select(attrs={
                'class': 'form-control'
            }),
            'medications': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Medicamentos en formato JSON...'
            }),
            'instructions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Instrucciones para el paciente...'
            }),
            'template_style': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'CSS personalizado...'
            }),
        }
        labels = {
            'attention': 'Atención',
            'medications': 'Medicamentos',
            'instructions': 'Instrucciones',
            'template_style': 'Estilo de Plantilla',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filtrar solo atenciones completadas
        self.fields['attention'].queryset = Attention.objects.filter(status='completed').order_by('-date_time')
    
    def clean_medications(self):
        medications = self.cleaned_data.get('medications')
        if medications:
            try:
                json.loads(medications)
            except json.JSONDecodeError:
                raise ValidationError('Los medicamentos deben estar en formato JSON válido.')
        return medications


# ============================================================================
# FORMULARIOS DE BÚSQUEDA
# ============================================================================

class ProductSearchForm(forms.Form):
    """
    Formulario para búsqueda de productos
    """
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Buscar por nombre, SKU o descripción...'
        })
    )
    category = forms.ModelChoiceField(
        queryset=ProductCategory.objects.filter(is_active=True),
        required=False,
        empty_label="Todas las Categorías",
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )


class ServiceSearchForm(forms.Form):
    """
    Formulario para búsqueda de servicios
    """
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Buscar por nombre o descripción...'
        })
    )
    category = forms.ModelChoiceField(
        queryset=ServiceCategory.objects.filter(is_active=True),
        required=False,
        empty_label="Todas las Categorías",
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )


class SaleSearchForm(forms.Form):
    """
    Formulario para búsqueda de ventas
    """
    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Buscar por cliente, mascota o número de factura...'
        })
    )
    status = forms.ChoiceField(
        choices=[('', 'Todos los Estados')] + Sale.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

