from django import forms
from django.core.exceptions import ValidationError
from apl_euphoria.models import MarcaCosmetico
from apl_euphoria.validators import validate_sin_especiales


class MarcaCosmeticoForm(forms.ModelForm):
    class Meta:
        model = MarcaCosmetico
        fields = '__all__'
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la marca',
            }),
            'detalles': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Detalles de la marca',
                'style': 'min-height: 180px; resize: vertical;'
            }),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre'].strip()
        validate_sin_especiales(nombre)
        try:
            existente = MarcaCosmetico.objects.get(nombre__iexact=nombre)
            if not (self.instance and self.instance.pk == existente.pk):
                raise ValidationError(f'Ya existe una marca con el nombre "{nombre}".')
        except MarcaCosmetico.DoesNotExist:
            pass
        return nombre

    def clean_detalles(self):
        detalles = self.cleaned_data.get('detalles')
        if detalles:
            validate_sin_especiales(detalles)
        return detalles
