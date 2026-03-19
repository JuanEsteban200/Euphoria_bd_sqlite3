from django import forms
from django.forms import NumberInput
from apl_euphoria.models import Factura
from apl_euphoria.validators import validate_numero_positivo, validate_telefono


class FacturaForm(forms.ModelForm):
    class Meta:
        model = Factura
        fields = ['nombre_cliente', 'identificacion', 'email', 'telefono',
                  'direccion', 'subtotal', 'impuesto', 'total', 'estado']
        widgets = {
            'nombre_cliente': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'identificacion': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'readonly': 'readonly',
                'onkeydown': r'return !/[eE+\-]/.test(event.key)',
            }),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'readonly': 'readonly'}),
            'subtotal': NumberInput(attrs={
                'class': 'form-control',
                'readonly': 'readonly',
                'onkeydown': r'return !/[eE+\-]/.test(event.key)',
            }),
            'impuesto': NumberInput(attrs={
                'class': 'form-control',
                'readonly': 'readonly',
                'onkeydown': r'return !/[eE+\-]/.test(event.key)',
            }),
            'total': NumberInput(attrs={
                'class': 'form-control',
                'readonly': 'readonly',
                'onkeydown': r'return !/[eE+\-]/.test(event.key)',
            }),
            'estado': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field != 'estado':
                self.fields[field].required = True

    def clean_total(self):
        total = self.cleaned_data.get('total')
        if total is not None:
            validate_numero_positivo(str(total))
            if total <= 0:
                raise forms.ValidationError("El total debe ser mayor que 0.")
        return total

