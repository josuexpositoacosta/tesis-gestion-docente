# apps/areas/models.py
from django.db import models


class Area(models.Model):
    nombre_area = models.CharField(max_length=100, verbose_name="Nombre del Área")
    max_empleados = models.PositiveIntegerField(default=0, verbose_name="Máximo de empleados por área")  # NUEVO CAMPO
    
    class Meta:
        verbose_name = "Área"
        verbose_name_plural = "Áreas"
    
    def __str__(self):
        return self.nombre_area
    
    