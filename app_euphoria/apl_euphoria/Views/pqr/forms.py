from django import forms
from apl_euphoria.models import Pqr
from apl_euphoria.validators import validate_nombre_completo, validate_sin_especiales


class PqrForm(forms.ModelForm):
    class Meta:
        model = Pqr
        fields = ['nombre', 'correo_cliente', 'tipo_solicitud', 'estado', 'comentario']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Tu nombre completo',
                'onkeypress': r"return /[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]/.test(event.key)",
            }),
            'correo_cliente': forms.EmailInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'ejemplo@correo.com',
            }),
            'tipo_solicitud': forms.Select(attrs={'class': 'form-control form-control-lg'}),
            'estado': forms.Select(attrs={'class': 'form-control form-control-lg'}),
            'comentario': forms.Textarea(attrs={
                'class': 'form-control form-control-lg',
                'rows': 4,
                'placeholder': 'Describe tu solicitud...',
            }),
        }
        labels = {
            'nombre': 'Nombre completo',
            'correo_cliente': 'Correo electrónico',
            'tipo_solicitud': 'Tipo de solicitud',
            'comentario': 'Comentario',
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre', '').strip()
        if not nombre:
            raise forms.ValidationError("El nombre es obligatorio.")
        validate_nombre_completo(nombre)
        return nombre

    def clean_comentario(self):
        comentario = self.cleaned_data.get('comentario', '').strip()
        if not comentario:
            raise forms.ValidationError("El comentario es obligatorio.")
        validate_sin_especiales(comentario)
        return comentario
