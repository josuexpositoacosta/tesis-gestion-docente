# apps/empleados/models.py
from django.db import models
from django.core.exceptions import ValidationError
import re
from apps.areas.models import Area  

class RolTrabajo(models.Model):
    """
    Define los roles específicos (Director, Chofer, Profesor de Matemática).
    Son gestionados por el usuario y se clasifican en un tipo fijo.
    """

    TIPO_EMPLEADO_CHOICES = [
        ("DOCENTE", "Docente"),
        ("NO_DOCENTE", "No Docente"),
    ]
    
    nombre = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Nombre del Rol",
        help_text="Ej: Director, Profesor de Matemática, Custodio",
    )
    salario_base = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Salario Base del Rol"
    )
    tipo_empleado = models.CharField(
        max_length=10,
        choices=TIPO_EMPLEADO_CHOICES,
        verbose_name="Categoría de Empleado",
        help_text="Seleccione la categoría principal a la que pertenece este rol (Docente/No Docente).",
    )
    cuadro = models.BooleanField('Es Cuadro', default=False)

    def __str__(self):
        cuadro_str = " [CUADRO]" if self.cuadro else ""
        return f"{self.nombre} ({self.get_tipo_empleado_display()}){cuadro_str}"

    def clean(self):
        """Validación del modelo"""
        # Limpiar y validar el nombre
        if self.nombre:
            self.nombre = self.nombre.strip()
            if not re.match(r'^[a-zA-Z\sáéíóúÁÉÍÓÚñÑ]+$', self.nombre):
                raise ValidationError({
                    'nombre': 'El nombre del rol solo puede contener letras y espacios (incluyendo acentos y ñ). No se permiten números ni caracteres especiales.'
                })
            self.nombre = self.nombre.title()

    class Meta:
        verbose_name = "Rol de Trabajo"
        verbose_name_plural = "Roles de Trabajo (Docente/No Docente)"


class Empleado(models.Model):
    """
    Modelo principal para los empleados activos.
    Ahora incluye un campo de Clave Foránea a RolTrabajo.
    """

    id_expediente = models.CharField(
        max_length=100, unique=True, verbose_name="ID Expediente"
    )
    nombre = models.CharField(
        max_length=100, verbose_name="Nombre", blank=False, null=False
    )
    apellido_1 = models.CharField(
        max_length=100, verbose_name="Primer Apellido", blank=False, null=False
    )
    apellido_2 = models.CharField(
        max_length=100, blank=True, null=True, verbose_name="Segundo Apellido"
    )
    area = models.ManyToManyField(
        Area, related_name='empleados', verbose_name="Áreas")
    
    rol_trabajo = models.ForeignKey(
        RolTrabajo,
        on_delete=models.PROTECT,
        related_name="empleados_en_rol",
        verbose_name="Rol de Trabajo Específico",
    )

    es_activo = models.BooleanField(default=True, verbose_name="Empleado Activo")

    def __str__(self):
        return f"({self.id_expediente}) {self.nombre} {self.apellido_1} {self.apellido_2 or ''}".strip()

    def nombre_completo(self):
        return f"{self.nombre} {self.apellido_1} {self.apellido_2 or ''}".strip()

    nombre_completo.short_description = "Nombre y apellidos"

    @property
    def tipo_empleado(self):
        return self.rol_trabajo.get_tipo_empleado_display()
    
    @property
    def es_cuadro(self):
        """Determina si el empleado es cuadro basado en su rol"""
        return self.rol_trabajo.cuadro

    class Meta:
        verbose_name = "Empleado"
        verbose_name_plural = "Empleados"