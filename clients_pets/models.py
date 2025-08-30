from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from datetime import date
import json

class CustomFieldDefinition(models.Model):
    """
    Definición de campos dinámicos que pueden ser agregados o quitados por el administrador
    """
    FIELD_TYPE_CHOICES = [
        ('text', 'Texto'),
        ('number', 'Número'),
        ('date', 'Fecha'),
        ('boolean', 'Sí/No'),
        ('email', 'Email'),
        ('phone', 'Teléfono'),
        ('textarea', 'Texto Largo'),
        ('select', 'Lista Desplegable'),
    ]
    
    MODEL_CHOICES = [
        ('Owner', 'Dueño'),
        ('Pet', 'Mascota'),
    ]
    
    name = models.CharField(
        max_length=100,
        verbose_name='Nombre del Campo'
    )
    
    field_type = models.CharField(
        max_length=20,
        choices=FIELD_TYPE_CHOICES,
        verbose_name='Tipo de Campo'
    )
    
    model_name = models.CharField(
        max_length=20,
        choices=MODEL_CHOICES,
        verbose_name='Modelo'
    )
    
    is_required = models.BooleanField(
        default=False,
        verbose_name='Campo Obligatorio'
    )
    
    default_value = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name='Valor por Defecto'
    )
    
    options = models.JSONField(
        blank=True,
        null=True,
        help_text='Para campos de tipo select, lista de opciones en formato JSON',
        verbose_name='Opciones'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    order = models.PositiveIntegerField(
        default=0,
        verbose_name='Orden'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Definición de Campo Personalizado'
        verbose_name_plural = 'Definiciones de Campos Personalizados'
        ordering = ['model_name', 'order', 'name']
        unique_together = ['name', 'model_name']
    
    def __str__(self):
        return f"{self.name} ({self.get_model_name_display()})"


class Owner(models.Model):
    """
    Modelo para representar al dueño de la mascota
    """
    # Validador para RUT chileno
    rut_validator = RegexValidator(
        regex=r'^\d{1,2}\.\d{3}\.\d{3}-[\dkK]$',
        message='Formato de RUT inválido. Use: XX.XXX.XXX-X'
    )
    
    rut_passport = models.CharField(
        max_length=20,
        unique=True,
        validators=[rut_validator],
        verbose_name='RUT/Pasaporte',
        help_text='Formato RUT: XX.XXX.XXX-X'
    )
    
    first_name = models.CharField(
        max_length=50,
        verbose_name='Nombres'
    )
    
    last_name = models.CharField(
        max_length=50,
        verbose_name='Apellidos'
    )
    
    email = models.EmailField(
        blank=True,
        null=True,
        verbose_name='Email'
    )
    
    commune = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Comuna'
    )
    
    address = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name='Dirección'
    )
    
    phone_primary = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Teléfono Principal'
    )
    
    phone_secondary = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Teléfono Secundario'
    )
    
    emergency_contact_name = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Contacto de Emergencia'
    )
    
    emergency_contact_phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Teléfono de Emergencia'
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas'
    )
    
    # Campo para almacenar campos dinámicos
    custom_fields = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Campos Personalizados'
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Dueño'
        verbose_name_plural = 'Dueños'
        ordering = ['last_name', 'first_name']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.rut_passport})"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def get_primary_phone(self):
        return self.phone_primary or self.phone_secondary or 'Sin teléfono'
    
    def get_pets_count(self):
        return self.pets.filter(is_active=True).count()


class Pet(models.Model):
    """
    Modelo para representar a la mascota
    """
    SPECIES_CHOICES = [
        ('canine', 'Canino'),
        ('feline', 'Felino'),
        ('bird', 'Ave'),
        ('rabbit', 'Conejo'),
        ('rodent', 'Roedor'),
        ('reptile', 'Reptil'),
        ('fish', 'Pez'),
        ('other', 'Otro'),
    ]
    
    GENDER_CHOICES = [
        ('male', 'Macho'),
        ('female', 'Hembra'),
        ('unknown', 'Desconocido'),
    ]
    
    name = models.CharField(
        max_length=50,
        verbose_name='Nombre'
    )
    
    species = models.CharField(
        max_length=20,
        choices=SPECIES_CHOICES,
        verbose_name='Especie'
    )
    
    breed = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Raza'
    )
    
    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES,
        default='unknown',
        verbose_name='Sexo'
    )
    
    date_of_birth = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Nacimiento'
    )
    
    approx_age_years = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name='Edad Aproximada (años)'
    )
    
    approx_age_months = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name='Edad Aproximada (meses)'
    )
    
    color = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Color'
    )
    
    distinctive_marks = models.TextField(
        blank=True,
        null=True,
        verbose_name='Señales Distintivas'
    )
    
    chip_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        unique=True,
        verbose_name='Número de Chip'
    )
    
    national_code = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Código Nacional'
    )
    
    weight = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name='Peso (kg)'
    )
    
    is_sterilized = models.BooleanField(
        default=False,
        verbose_name='Esterilizado'
    )
    
    sterilization_date = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Esterilización'
    )
    
    # Relación con dueños (soporte multi-dueño)
    owners = models.ManyToManyField(
        Owner,
        through='PetOwnership',
        related_name='pets',
        verbose_name='Dueños'
    )
    
    # Campo para almacenar campos dinámicos
    custom_fields = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Campos Personalizados'
    )
    
    photo = models.ImageField(
        upload_to='pets/',
        blank=True,
        null=True,
        verbose_name='Foto'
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
        verbose_name = 'Mascota'
        verbose_name_plural = 'Mascotas'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_species_display()})"
    
    def get_age(self):
        """
        Calcula la edad de la mascota
        """
        if self.date_of_birth:
            today = date.today()
            age = today - self.date_of_birth
            years = age.days // 365
            months = (age.days % 365) // 30
            
            if years > 0:
                return f"{years} año{'s' if years != 1 else ''}"
            elif months > 0:
                return f"{months} mes{'es' if months != 1 else ''}"
            else:
                return f"{age.days} día{'s' if age.days != 1 else ''}"
        elif self.approx_age_years or self.approx_age_months:
            age_str = ""
            if self.approx_age_years:
                age_str += f"{self.approx_age_years} año{'s' if self.approx_age_years != 1 else ''}"
            if self.approx_age_months:
                if age_str:
                    age_str += " y "
                age_str += f"{self.approx_age_months} mes{'es' if self.approx_age_months != 1 else ''}"
            return f"{age_str} (aprox.)"
        else:
            return "Edad desconocida"
    
    def get_primary_owner(self):
        """
        Retorna el dueño principal de la mascota
        """
        ownership = self.petownership_set.filter(is_primary=True).first()
        if ownership:
            return ownership.owner
        return self.owners.first()
    
    def get_all_owners(self):
        """
        Retorna todos los dueños de la mascota
        """
        return self.owners.filter(is_active=True)


class PetOwnership(models.Model):
    """
    Modelo intermedio para la relación entre mascotas y dueños
    """
    pet = models.ForeignKey(
        Pet,
        on_delete=models.CASCADE,
        verbose_name='Mascota'
    )
    
    owner = models.ForeignKey(
        Owner,
        on_delete=models.CASCADE,
        verbose_name='Dueño'
    )
    
    is_primary = models.BooleanField(
        default=False,
        verbose_name='Dueño Principal'
    )
    
    relationship = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Relación',
        help_text='Ej: Propietario, Cuidador, Familiar'
    )
    
    start_date = models.DateField(
        default=timezone.now,
        verbose_name='Fecha de Inicio'
    )
    
    end_date = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Fin'
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Relación Mascota-Dueño'
        verbose_name_plural = 'Relaciones Mascota-Dueño'
        unique_together = ['pet', 'owner']
    
    def __str__(self):
        primary = " (Principal)" if self.is_primary else ""
        return f"{self.pet.name} - {self.owner.get_full_name()}{primary}"

