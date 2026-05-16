# apps/users/models.py
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.areas.models import Area


class Profile(models.Model):
    """
    Perfil de usuario que extiende el modelo User de Django.
    
    Define dos tipos de roles:
    - JEFE_RRHH: Jefe de Recursos Humanos (acceso completo a todo)
    - JEFE_AREA: Jefe de Área (solo puede ver y evaluar su área)
    """
    
    ROL_CHOICES = [
        ('JEFE_RRHH', 'Jefe de Recursos Humanos'),
        ('JEFE_AREA', 'Jefe de Área'),
    ]
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name='Usuario'
    )
    
    rol = models.CharField(
        max_length=20,
        choices=ROL_CHOICES,
        default='JEFE_AREA',
        verbose_name='Rol del Usuario',
        help_text='Define qué permisos tiene el usuario en el sistema'
    )
    
    areas_asignadas = models.ManyToManyField(
        Area,
        blank=True,
        related_name='jefes',
        verbose_name='Áreas Asignadas',
        help_text='Áreas que este jefe puede gestionar (solo para Jefe de Área)'
    )

    puede_calcular_sobrecarga = models.BooleanField(
        default=False,
        verbose_name='Puede usar la calculadora de sobrecarga',
        help_text='Si está marcado, este usuario puede acceder a la calculadora de sobrecarga del mes (independiente del rol).'
    )
    
    class Meta:
        verbose_name = 'Perfil de Usuario'
        verbose_name_plural = 'Perfiles de Usuarios'
    
    def __str__(self):
        return f"{self.user.username} - {self.get_rol_display()}"
    
    @property
    def es_jefe_rrhh(self):
        """Verifica si el usuario es Jefe de RRHH"""
        return self.rol == 'JEFE_RRHH'
    
    @property
    def es_jefe_area(self):
        """Verifica si el usuario es Jefe de Área"""
        return self.rol == 'JEFE_AREA'
    
    @property
    def nombre_completo(self):
        """Retorna el nombre completo del usuario"""
        if self.user.first_name and self.user.last_name:
            return f"{self.user.first_name} {self.user.last_name}"
        return self.user.username
    
    def puede_ver_area(self, area):
        """
        Verifica si el usuario puede ver información de un área específica.
        
        - Jefe RRHH: puede ver todas las áreas
        - Jefe de Área: solo puede ver sus áreas asignadas
        """
        if self.es_jefe_rrhh:
            return True
        return self.areas_asignadas.filter(id=area.id).exists()
    
    def puede_editar_presupuestos(self):
        """
        Verifica si el usuario puede editar presupuestos.
        
        Solo el Jefe de RRHH puede editar presupuestos.
        """
        return self.es_jefe_rrhh
    
    def puede_crear_periodos(self):
        """
        Verifica si el usuario puede crear períodos académicos.
        
        Solo el Jefe de RRHH puede crear períodos.
        """
        return self.es_jefe_rrhh
    
    def puede_aprobar_calculos(self):
        """
        Verifica si el usuario puede aprobar cálculos finales.
        
        Solo el Jefe de RRHH puede aprobar cálculos.
        """
        return self.es_jefe_rrhh
    
    def get_areas_permitidas(self):
        """
        Retorna las áreas que el usuario puede gestionar.
        
        - Jefe RRHH: todas las áreas
        - Jefe de Área: solo sus áreas asignadas
        """
        if self.es_jefe_rrhh:
            return Area.objects.all()
        return self.areas_asignadas.all()


@receiver(post_save, sender=User)
def crear_perfil_usuario(sender, instance, created, **kwargs):
    """
    Signal que crea automáticamente un Profile cuando se crea un User.
    
    Por defecto, los nuevos usuarios son Jefe de Área.
    El superusuario debe cambiarlos manualmente a Jefe de RRHH si es necesario.
    """
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def guardar_perfil_usuario(sender, instance, **kwargs):
    """
    Signal que guarda el Profile cada vez que se guarda el User.
    """
    if hasattr(instance, 'profile'):
        instance.profile.save()
