from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class CategoriaFalla(models.Model):
    """Tipo de falla: red, hardware, software, eléctrica, etc."""
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.TextField(blank=True)

    class Meta:
        verbose_name = 'categoría de falla'
        verbose_name_plural = 'categorías de falla'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Tecnico(models.Model):
    """Persona que atiende los tickets."""
    nombre = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    telefono = models.CharField(max_length=20, blank=True)
    especialidad = models.CharField(max_length=100, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = 'técnicos'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Solicitante(models.Model):
    """Persona del Centro Minero que reporta la falla."""
    nombre = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    telefono = models.CharField(max_length=20, blank=True)
    dependencia = models.CharField(max_length=100, help_text='Área o ambiente donde trabaja')

    class Meta:
        verbose_name_plural = 'solicitantes'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class TicketSoporte(models.Model):
    ESTADOS = [
        ('ABIERTO', 'Abierto'),
        ('EN_PROCESO', 'En Proceso'),
        ('RESUELTO', 'Resuelto'),
        ('CERRADO', 'Cerrado'),
    ]
    PRIORIDADES = [
        ('BAJA', 'Baja'),
        ('MEDIA', 'Media'),
        ('ALTA', 'Alta'),
        ('URGENTE', 'Urgente'),
    ]

    titulo = models.CharField(max_length=150)
    descripcion = models.TextField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='ABIERTO')
    prioridad = models.CharField(max_length=20, choices=PRIORIDADES, default='MEDIA')
    fecha_creacion = models.DateField(default=timezone.localdate)
    fecha_cierre = models.DateField(null=True, blank=True)
    diagnostico_solucion = models.TextField(blank=True)

    # Claves foráneas
    categoria = models.ForeignKey(CategoriaFalla, on_delete=models.PROTECT, related_name='tickets')
    solicitante = models.ForeignKey(Solicitante, on_delete=models.PROTECT, related_name='tickets')
    tecnico = models.ForeignKey(Tecnico, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='tickets')

    class Meta:
        verbose_name = 'ticket de soporte'
        verbose_name_plural = 'tickets de soporte'
        ordering = ['-fecha_creacion', '-id']

    def __str__(self):
        return f'#{self.pk} - {self.titulo}'

    def clean(self):
        """Reglas de negocio (se ejecutan en formularios y en el admin)."""
        errores = {}

        if self.estado in ('RESUELTO', 'CERRADO'):
            if not self.tecnico:
                errores['tecnico'] = 'Debes asignar un técnico antes de resolver o cerrar el ticket.'
            if not self.diagnostico_solucion.strip():
                errores['diagnostico_solucion'] = 'El diagnóstico de solución es obligatorio para resolver o cerrar.'

        if self.estado == 'CERRADO' and not self.fecha_cierre:
            errores['fecha_cierre'] = 'Indica la fecha de cierre del ticket.'

        if self.fecha_cierre and self.fecha_creacion and self.fecha_cierre < self.fecha_creacion:
            errores['fecha_cierre'] = 'La fecha de cierre no puede ser anterior a la fecha de creación.'

        if self.estado != 'CERRADO' and self.fecha_cierre:
            errores['fecha_cierre'] = 'Solo un ticket cerrado puede tener fecha de cierre.'

        if self.tecnico and not self.tecnico.activo:
            errores['tecnico'] = 'El técnico seleccionado está inactivo.'

        if errores:
            raise ValidationError(errores)
class Repuesto(models.Model):
  
    nombre = models.CharField(max_length=100)
    cantidad = models.PositiveIntegerField()
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    categoria = models.ForeignKey(CategoriaFalla, on_delete=models.PROTECT, related_name='repuestos')
    
    def __str__(self):
        return self.nombre  