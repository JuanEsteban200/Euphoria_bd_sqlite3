from django import forms
from .models import PedidoCarrito


class CheckoutForm(forms.ModelForm):
    """Formulario para el proceso de checkout"""

    class Meta:
        model = PedidoCarrito
        fields = [
            'nombre_completo', 'telefono', 'email',
            'direccion', 'ciudad', 'departamento',
            'codigo_postal', 'notas'
        ]
        widgets = {
            'nombre_completo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre completo',
                'required': True
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Teléfono de contacto',
                'required': True
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'correo@ejemplo.com',
                'required': True
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dirección de envío',
                'required': True
            }),
            'ciudad': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ciudad',
                'required': True
            }),
            'departamento': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Departamento',
                'required': True
            }),
            'codigo_postal': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Código postal (opcional)'
            }),
            'notas': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Notas adicionales para la entrega (opcional)',
                'rows': 3
            }),
        }
        labels = {
            'nombre_completo': 'Nombre Completo',
            'telefono': 'Teléfono',
            'email': 'Correo Electrónico',
            'direccion': 'Dirección de Envío',
            'ciudad': 'Ciudad',
            'departamento': 'Departamento',
            'codigo_postal': 'Código Postal',
            'notas': 'Notas Adicionales',
        }

