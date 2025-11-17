from django import forms
from .models import PedidoCarrito


class CheckoutForm(forms.ModelForm):
    """Formulario para el proceso de checkout"""

    class Meta:
        model = PedidoCarrito
        fields = [
            'nombre_completo',
            'telefono',
            'email',
            'direccion',
            'direccion_secundaria',  # ← YA AGREGADO
            'ciudad',
            'departamento',
            'codigo_postal',
            'notas'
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
                'placeholder': 'Dirección principal',
                'required': True
            }),
            'direccion_secundaria': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dirección secundaria (opcional)'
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
                'placeholder': 'Notas adicionales (opcional)',
                'rows': 3
            }),
        }

        labels = {
            'nombre_completo': 'Nombre Completo',
            'telefono': 'Teléfono',
            'email': 'Correo Electrónico',
            'direccion': 'Dirección Principal',
            'direccion_secundaria': 'Dirección Secundaria (opcional)',
            'ciudad': 'Ciudad',
            'departamento': 'Departamento',
            'codigo_postal': 'Código Postal',
            'notas': 'Notas Adicionales',
        }


# ============================================================
# ADMIN FORM — ACTUALIZADO CON LA OPCIÓN CANCELADO
# ============================================================

class PedidoCarritoAdminForm(forms.ModelForm):
    class Meta:
        model = PedidoCarrito
        fields = [
            'numero_guia',
            'empresa_envio',
            'estado_envio',       # incluye cancelado
            'estado_pago',
            'motivo_cancelacion',  # ← NUEVO CAMPO
        ]
