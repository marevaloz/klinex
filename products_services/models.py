from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.utils import timezone
from clients_pets.models import Pet, Owner
from clinical_records.models import Attention
import qrcode
from io import BytesIO
from django.core.files import File
from PIL import Image

class ProductCategory(models.Model):
    """
    Categoría de productos
    """
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Nombre'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='subcategories',
        verbose_name='Categoría Padre'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Categoría de Producto'
        verbose_name_plural = 'Categorías de Productos'
        ordering = ['name']
    
    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name


class ServiceCategory(models.Model):
    """
    Categoría de servicios
    """
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Nombre'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Categoría de Servicio'
        verbose_name_plural = 'Categorías de Servicios'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Product(models.Model):
    """
    Modelo para productos vendibles (medicamentos, comida, etc.)
    """
    UNIT_CHOICES = [
        ('mg', 'Miligramos'),
        ('g', 'Gramos'),
        ('kg', 'Kilogramos'),
        ('ml', 'Mililitros'),
        ('l', 'Litros'),
        ('unit', 'Unidad'),
        ('dose', 'Dosis'),
        ('tablet', 'Tableta'),
        ('capsule', 'Cápsula'),
        ('vial', 'Vial'),
        ('bottle', 'Botella'),
        ('box', 'Caja'),
        ('pack', 'Paquete'),
    ]
    
    name = models.CharField(
        max_length=200,
        verbose_name='Nombre'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name='Categoría'
    )
    
    sku = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='SKU',
        help_text='Código único del producto'
    )
    
    barcode = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Código de Barras'
    )
    
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Precio'
    )
    
    cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name='Costo'
    )
    
    stock = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Stock'
    )
    
    min_stock = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Stock Mínimo'
    )
    
    unit = models.CharField(
        max_length=20,
        choices=UNIT_CHOICES,
        default='unit',
        verbose_name='Unidad'
    )
    
    # Reglas de conversión entre unidades (JSON)
    conversion_rules = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Reglas de Conversión',
        help_text='Reglas para convertir entre diferentes unidades'
    )
    
    # Información del medicamento (si aplica)
    active_ingredient = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name='Principio Activo'
    )
    
    concentration = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Concentración'
    )
    
    laboratory = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Laboratorio'
    )
    
    expiration_date = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Vencimiento'
    )
    
    requires_prescription = models.BooleanField(
        default=False,
        verbose_name='Requiere Receta'
    )
    
    # Información adicional
    image = models.ImageField(
        upload_to='products/',
        blank=True,
        null=True,
        verbose_name='Imagen'
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_unit_display()})"
    
    def is_low_stock(self):
        """
        Verifica si el producto tiene stock bajo
        """
        return self.stock <= self.min_stock
    
    def get_profit_margin(self):
        """
        Calcula el margen de ganancia
        """
        if self.cost and self.cost > 0:
            return ((self.price - self.cost) / self.cost) * 100
        return 0


class Service(models.Model):
    """
    Modelo para servicios (días cama, tratamientos, etc.)
    """
    name = models.CharField(
        max_length=200,
        verbose_name='Nombre'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.CASCADE,
        related_name='services',
        verbose_name='Categoría'
    )
    
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Precio'
    )
    
    duration_minutes = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name='Duración (minutos)'
    )
    
    requires_appointment = models.BooleanField(
        default=True,
        verbose_name='Requiere Cita'
    )
    
    requires_veterinarian = models.BooleanField(
        default=True,
        verbose_name='Requiere Veterinario'
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Servicio'
        verbose_name_plural = 'Servicios'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Discount(models.Model):
    """
    Modelo para descuentos aplicables a productos y servicios
    """
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Porcentaje'),
        ('fixed_amount', 'Monto Fijo'),
    ]
    
    name = models.CharField(
        max_length=100,
        verbose_name='Nombre'
    )
    
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción'
    )
    
    discount_type = models.CharField(
        max_length=20,
        choices=DISCOUNT_TYPE_CHOICES,
        verbose_name='Tipo de Descuento'
    )
    
    value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Valor'
    )
    
    min_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name='Monto Mínimo'
    )
    
    max_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
        verbose_name='Monto Máximo'
    )
    
    products = models.ManyToManyField(
        Product,
        blank=True,
        related_name='discounts',
        verbose_name='Productos'
    )
    
    services = models.ManyToManyField(
        Service,
        blank=True,
        related_name='discounts',
        verbose_name='Servicios'
    )
    
    start_date = models.DateTimeField(
        default=timezone.now,
        verbose_name='Fecha de Inicio'
    )
    
    end_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Fecha de Fin'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Descuento'
        verbose_name_plural = 'Descuentos'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def calculate_discount(self, amount):
        """
        Calcula el descuento para un monto dado
        """
        if self.discount_type == 'percentage':
            discount = amount * (self.value / 100)
        else:
            discount = self.value
        
        if self.max_amount and discount > self.max_amount:
            discount = self.max_amount
            
        return min(discount, amount)


class Sale(models.Model):
    """
    Modelo para registrar ventas
    """
    PAYMENT_METHOD_CHOICES = [
        ('cash', 'Efectivo'),
        ('card', 'Tarjeta'),
        ('transfer', 'Transferencia'),
        ('check', 'Cheque'),
        ('credit', 'Crédito'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('paid', 'Pagado'),
        ('partial', 'Pago Parcial'),
        ('cancelled', 'Cancelado'),
    ]
    
    sale_number = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Número de Venta'
    )
    
    attention = models.ForeignKey(
        Attention,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='sales',
        verbose_name='Atención'
    )
    
    customer = models.ForeignKey(
        Owner,
        on_delete=models.CASCADE,
        related_name='sales',
        verbose_name='Cliente'
    )
    
    pet = models.ForeignKey(
        Pet,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='sales',
        verbose_name='Mascota'
    )
    
    sale_date = models.DateTimeField(
        default=timezone.now,
        verbose_name='Fecha de Venta'
    )
    
    subtotal = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Subtotal'
    )
    
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Descuento'
    )
    
    tax_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Impuestos'
    )
    
    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Total'
    )
    
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        verbose_name='Método de Pago'
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Estado'
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas'
    )
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='Creado por'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Venta'
        verbose_name_plural = 'Ventas'
        ordering = ['-sale_date']
    
    def __str__(self):
        return f"Venta {self.sale_number} - {self.customer.get_full_name()}"
    
    def save(self, *args, **kwargs):
        if not self.sale_number:
            # Generar número de venta automático
            last_sale = Sale.objects.order_by('-id').first()
            if last_sale:
                last_number = int(last_sale.sale_number.split('-')[-1])
                self.sale_number = f"VTA-{last_number + 1:06d}"
            else:
                self.sale_number = "VTA-000001"
        super().save(*args, **kwargs)


class SaleItem(models.Model):
    """
    Modelo para items de venta
    """
    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Venta'
    )
    
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='Producto'
    )
    
    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name='Servicio'
    )
    
    description = models.CharField(
        max_length=200,
        verbose_name='Descripción'
    )
    
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
        verbose_name='Cantidad'
    )
    
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Precio Unitario'
    )
    
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Descuento'
    )
    
    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Total'
    )
    
    class Meta:
        verbose_name = 'Item de Venta'
        verbose_name_plural = 'Items de Venta'
    
    def __str__(self):
        return f"{self.description} x {self.quantity}"
    
    def save(self, *args, **kwargs):
        # Calcular total automáticamente
        self.total = (self.quantity * self.unit_price) - self.discount_amount
        super().save(*args, **kwargs)


class Prescription(models.Model):
    """
    Modelo para recetas electrónicas
    """
    attention = models.OneToOneField(
        Attention,
        on_delete=models.CASCADE,
        related_name='prescription',
        verbose_name='Atención'
    )
    
    prescription_number = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Número de Receta'
    )
    
    medications = models.JSONField(
        default=list,
        verbose_name='Medicamentos',
        help_text='Lista de medicamentos con dosis, frecuencia, duración'
    )
    
    instructions = models.TextField(
        verbose_name='Instrucciones'
    )
    
    qr_code = models.ImageField(
        upload_to='prescriptions/qr/',
        blank=True,
        null=True,
        verbose_name='Código QR'
    )
    
    template_style = models.TextField(
        blank=True,
        null=True,
        verbose_name='Estilo de Plantilla',
        help_text='CSS personalizado para la receta'
    )
    
    is_dispensed = models.BooleanField(
        default=False,
        verbose_name='Dispensada'
    )
    
    dispensed_date = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Fecha de Dispensación'
    )
    
    dispensed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dispensed_prescriptions',
        verbose_name='Dispensada por'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Receta'
        verbose_name_plural = 'Recetas'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Receta {self.prescription_number} - {self.attention.pet.name}"
    
    def save(self, *args, **kwargs):
        if not self.prescription_number:
            # Generar número de receta automático
            last_prescription = Prescription.objects.order_by('-id').first()
            if last_prescription:
                last_number = int(last_prescription.prescription_number.split('-')[-1])
                self.prescription_number = f"RX-{last_number + 1:06d}"
            else:
                self.prescription_number = "RX-000001"
        
        super().save(*args, **kwargs)
        
        # Generar código QR si no existe
        if not self.qr_code:
            self.generate_qr_code()
    
    def generate_qr_code(self):
        """
        Genera el código QR para validación de la receta
        """
        qr_data = f"https://klinexia.com/prescription/verify/{self.prescription_number}"
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(qr_data)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        
        filename = f'qr_{self.prescription_number}.png'
        self.qr_code.save(filename, File(buffer), save=False)
        self.save(update_fields=['qr_code'])

