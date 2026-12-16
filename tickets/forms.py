from django import forms
from django.utils import timezone

from .models import CategoriaFalla, Solicitante, Tecnico, TicketSoporte


class BootstrapFormMixin:
    """Le pone las clases de Bootstrap a todos los campos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            if isinstance(campo.widget, forms.CheckboxInput):
                campo.widget.attrs['class'] = 'form-check-input'
            elif isinstance(campo.widget, forms.Select):
                campo.widget.attrs['class'] = 'form-select'
            else:
                campo.widget.attrs['class'] = 'form-control'


class CategoriaFallaForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CategoriaFalla
        fields = ['nombre', 'descripcion']
        widgets = {'descripcion': forms.Textarea(attrs={'rows': 3})}


class TecnicoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Tecnico
        fields = ['nombre', 'email', 'telefono', 'especialidad', 'activo']


class SolicitanteForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Solicitante
        fields = ['nombre', 'email', 'telefono', 'dependencia']


class TicketSoporteForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TicketSoporte
        fields = ['titulo', 'descripcion', 'categoria', 'solicitante', 'prioridad',
                  'estado', 'tecnico', 'fecha_creacion', 'fecha_cierre',
                  'diagnostico_solucion']
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
            'diagnostico_solucion': forms.Textarea(attrs={'rows': 3}),
            'fecha_creacion': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'fecha_cierre': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        activos = Tecnico.objects.filter(activo=True)
        if self.instance.pk and self.instance.tecnico_id:
            activos = Tecnico.objects.filter(activo=True) | Tecnico.objects.filter(pk=self.instance.tecnico_id)
        self.fields['tecnico'].queryset = activos.distinct()
        
        self.fields['tecnico'].label_from_instance = lambda t: (
            f'{t.nombre} — {t.especialidad}' if t.especialidad else f'{t.nombre} — Sin especialidad'
        )
        self.fields['tecnico'].help_text = 'Elige el técnico según su especialidad.'

        if not self.instance.pk:
            self.fields['fecha_creacion'].widget.attrs['min'] = timezone.localdate().isoformat()

    def clean_fecha_creacion(self):
        fecha = self.cleaned_data['fecha_creacion']
        hoy = timezone.localdate()

        fecha_original = self.instance.fecha_creacion if self.instance.pk else None
        if fecha < hoy and fecha != fecha_original:
            raise forms.ValidationError('La fecha del ticket no puede ser anterior a la fecha actual.')
        return fecha

    def clean_titulo(self):
        titulo = self.cleaned_data['titulo'].strip()
        if len(titulo) < 5:
            raise forms.ValidationError('El título debe tener al menos 5 caracteres.')
        return titulo

    def clean_descripcion(self):
        descripcion = self.cleaned_data['descripcion'].strip()
        if not descripcion:
            raise forms.ValidationError('La descripción no puede estar vacía.')
        return descripcion


