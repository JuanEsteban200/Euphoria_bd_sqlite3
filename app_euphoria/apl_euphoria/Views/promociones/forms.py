from django import forms
from django.urls import reverse_lazy
from django.utils import timezone
from dal import autocomplete
from apl_euphoria.models import Promocion
from apl_euphoria.validators import validate_numero_positivo, validate_sin_especiales


class PromocionForm(forms.ModelForm):
    class Meta:
        model = Promocion
        fields = '__all__'
        widgets = {
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Descripción de la promoción',
                'style': 'min-height: 180px; resize: vertical;'
            }),
            'fecha_inicio': forms.DateTimeInput(
                attrs={
                    'type': 'datetime-local',
                    'min': timezone.now().strftime('%Y-%m-%dT00:00')
                },
                format='%Y-%m-%dT%H:%M'
            ),
            'fecha_fin': forms.DateTimeInput(
                attrs={
                    'type': 'datetime-local',
                    'min': timezone.now().strftime('%Y-%m-%dT00:00')
                },
                format='%Y-%m-%dT%H:%M'
            ),
            'descuento': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Descuento en porcentaje',
                'onkeydown': r'return !/[eE+\-]/.test(event.key)',
            }),
            'producto': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:producto-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un producto',
                    'data-minimum-input-length': 0,
                }
            ),
            'requisitos': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Requisitos de la promoción'
            }),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        validate_sin_especiales(nombre)
        return nombre

    def clean_descuento(self):
        descuento = self.cleaned_data.get('descuento')
        if descuento is not None:
            validate_numero_positivo(str(descuento))
            if descuento <= 0 or descuento > 100:
                raise forms.ValidationError("El descuento debe estar entre 1 y 100.")
        return descuento

    def clean_fecha_inicio(self):
        fecha_inicio = self.cleaned_data.get("fecha_inicio")
        if fecha_inicio and fecha_inicio < timezone.now().replace(hour=0, minute=0, second=0, microsecond=0):
            raise forms.ValidationError("La fecha de inicio no puede ser anterior al día actual.")
        return fecha_inicio

    def clean_fecha_fin(self):
        fecha_inicio = self.cleaned_data.get("fecha_inicio")
        fecha_fin = self.cleaned_data.get("fecha_fin")
        if fecha_inicio and fecha_fin and fecha_fin < fecha_inicio:
            raise forms.ValidationError("La fecha de fin no puede ser anterior a la fecha de inicio.")
        return fecha_fin



