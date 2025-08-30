from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """
    Modelo de usuario personalizado para KlinexIA
    """
    ROLE_CHOICES = [
        ('admin', 'Administrador'),
        ('veterinarian', 'Veterinario'),
        ('technician', 'Técnico'),
        ('receptionist', 'Recepcionista'),
    ]
    
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='receptionist',
        verbose_name='Rol'
    )
    
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Teléfono'
    )
    
    professional_license = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Licencia Profesional'
    )
    
    specialty = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Especialidad'
    )
    
    # Campos adicionales para gestión de veterinarios
    license_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Número de Licencia',
        help_text='Número de licencia profesional'
    )
    
    specialties = models.TextField(
        blank=True,
        null=True,
        verbose_name='Especialidades',
        help_text='Especialidades separadas por comas'
    )
    
    hire_date = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Contratación'
    )
    
    salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name='Salario'
    )
    
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas',
        help_text='Notas adicionales sobre el empleado'
    )
    
    # Horario de trabajo (opcional)
    work_start_time = models.TimeField(
        blank=True,
        null=True,
        verbose_name='Hora de Inicio',
        help_text='Hora de inicio de jornada laboral'
    )
    
    work_end_time = models.TimeField(
        blank=True,
        null=True,
        verbose_name='Hora de Fin',
        help_text='Hora de fin de jornada laboral'
    )
    
    work_days = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Días de Trabajo',
        help_text='Días de la semana que trabaja (ej: 1,2,3,4,5 para L-V)'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"
    
    def get_full_name(self):
        """
        Retorna el nombre completo del usuario
        """
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username
    
    def is_veterinarian(self):
        """
        Verifica si el usuario es veterinario
        """
        return self.role == 'veterinarian'
    
    def is_admin(self):
        """
        Verifica si el usuario es administrador
        """
        return self.role == 'admin' or self.is_superuser
    
    def can_access_clinical_records(self):
        """
        Verifica si el usuario puede acceder a registros clínicos
        """
        return self.role in ['admin', 'veterinarian', 'technician']
    
    def can_manage_products(self):
        """
        Verifica si el usuario puede gestionar productos
        """
        return self.role in ['admin', 'veterinarian', 'receptionist']


class UserProfile(models.Model):
    """
    Perfil extendido del usuario
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        verbose_name='Avatar'
    )
    
    bio = models.TextField(
        blank=True,
        null=True,
        verbose_name='Biografía'
    )
    
    address = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name='Dirección'
    )
    
    emergency_contact = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Contacto de Emergencia'
    )
    
    emergency_phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Teléfono de Emergencia'
    )
    
    class Meta:
        verbose_name = 'Perfil de Usuario'
        verbose_name_plural = 'Perfiles de Usuario'
    
    def __str__(self):
        return f"Perfil de {self.user.get_full_name()}"

