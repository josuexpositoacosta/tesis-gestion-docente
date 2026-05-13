# apps/seguimiento/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
import json


class ActionLog(models.Model):
    ACTION_TYPES = [
        ('CREATE', 'Creación'),
        ('UPDATE', 'Actualización'),
        ('DELETE', 'Eliminación'),
        ('REDISTRIBUCION', 'Redistribución de Presupuesto'),
        ('IMPORT', 'Importación'),
        ('EXPORT', 'Exportación'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Usuario")
    action_type = models.CharField(
        max_length=50, 
        choices=ACTION_TYPES,
        verbose_name="Tipo de acción"
    )
    model_name = models.CharField(max_length=50, verbose_name="Nombre del modelo")
    object_id = models.PositiveIntegerField(verbose_name="ID del objeto")
    change_message = models.TextField(blank=True, verbose_name="Mensaje de cambio")
    details = models.JSONField(null=True, blank=True, verbose_name="Detalles adicionales")
    timestamp = models.DateTimeField(default=timezone.now, verbose_name="Fecha y hora")

    class Meta:
        verbose_name = "Registro de acción"
        verbose_name_plural = "Registros de acciones"
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user} - {self.get_action_type_display()} - {self.model_name} - {self.timestamp}"
    
    @classmethod
    def log_redistribucion(cls, user, periodo, cambios):
        """
        Registra una redistribución de presupuesto.
        
        Args:
            user: Usuario que realizó la redistribución
            periodo: Instancia de AcademicPeriod
            cambios: Lista de diccionarios con {mes, antes, despues, diferencia}
        """
        # Preparar mensaje descriptivo
        total_cambios = len([c for c in cambios if c['diferencia'] != 0])
        mensaje = (
            f"Redistribución de presupuesto en período '{periodo.name}'. "
            f"Se modificaron {total_cambios} meses."
        )
        
        # Crear log
        return cls.objects.create(
            user=user,
            action_type='REDISTRIBUCION',
            model_name='AcademicPeriod',
            object_id=periodo.id,
            change_message=mensaje,
            details={
                'periodo_name': periodo.name,
                'presupuesto_total': str(periodo.presupuesto_total),
                'cambios': cambios
            }
        )





class ImportacionExcel(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    nombre_archivo = models.CharField(max_length=255)
    fecha_importacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nombre_archivo} - {self.usuario.username} - {self.fecha_importacion}"