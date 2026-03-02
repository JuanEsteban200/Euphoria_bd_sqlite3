from django import forms
from django.core.exceptions import ValidationError
from apl_euphoria.models import CategoriaProducto
from apl_euphoria.validators import validate_sin_especiales


class CategoriaProductoForm(forms.ModelForm):
    class Meta:
        model = CategoriaProducto
        fields = '__all__'
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la categoría',
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Descripción de la categoría',
                'style': 'min-height: 180px; resize: vertical;'
            }),
            'estado': forms.Select(attrs={'class': 'form-control'})
        }

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre'].strip()
        validate_sin_especiales(nombre)
        try:
            existente = CategoriaProducto.objects.get(nombre__iexact=nombre)
            if not (self.instance and self.instance.pk == existente.pk):
                raise ValidationError(f'Ya existe una categoría con el nombre "{nombre}".')
        except CategoriaProducto.DoesNotExist:
            pass
        return nombre

    def clean_descripcion(self):
        descripcion = self.cleaned_data.get('descripcion')
        if descripcion:
            validate_sin_especiales(descripcion)
        return descripcion
