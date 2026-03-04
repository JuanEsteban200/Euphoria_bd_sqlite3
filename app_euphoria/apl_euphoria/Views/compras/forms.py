from django import forms
from django.urls import reverse_lazy
from django.utils import timezone
from dal import autocomplete
from apl_euphoria.models import Compra
from apl_euphoria.validators import (
    validate_numero_positivo, validate_cantidad_entera, validate_sin_especiales,
)


class CompraForm(forms.ModelForm):
    class Meta:
        model = Compra
        fields = [
            'proveedor', 'producto', 'cantidad', 'precio_unitario',
            'fecha_compra', 'administrador', 'estado', 'metodo_pago',
            'numero_factura', 'observaciones',
        ]
        widgets = {
            'cantidad': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese la cantidad',
                'min': '1',
                'step': '1',
                'onkeydown': r"if(['Backspace','Delete','ArrowLeft','ArrowRight','Tab','Home','End'].includes(event.key)) return true; return !/[eE+\-a-zA-Z]/.test(event.key)",
                'inputmode': 'numeric',
            }),
            'precio_unitario': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese el precio unitario',
                'min': '0',
                'step': '100',
                'onkeydown': r"if(['Backspace','Delete','ArrowLeft','ArrowRight','Tab','Home','End'].includes(event.key)) return true; return !/[eE+\-a-zA-Z]/.test(event.key)",
                'inputmode': 'numeric',
            }),
            'fecha_compra': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }, format='%Y-%m-%d'),
            'producto': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:producto-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un producto',
                    'data-minimum-input-length': 0,
                }
            ),
            'proveedor': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:proveedor-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un proveedor',
                    'data-minimum-input-length': 0,
                }
            ),
            'administrador': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:administrador-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un administrador',
                    'data-minimum-input-length': 0,
                }
            ),
            'estado': forms.Select(attrs={'class': 'form-control'}),
            'metodo_pago': forms.Select(attrs={'class': 'form-control metodo-pago-field'}),
            'numero_factura': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: FAC-2024-001',
                'onkeydown': r'return !/[<>"\'/\\;=&%$#@!*\^`~|{}()\[\]]/.test(event.key)',
            }),
            'observaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Observaciones adicionales (opcional)',
                'rows': 3,
                'onkeydown': r'return !/[<>"\'/\\;=&%$#@!*\^`~|{}()\[\]]/.test(event.key)',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.initial['fecha_compra'] = timezone.localdate()
            self.initial['estado'] = 'recibida'
            self.initial['metodo_pago'] = 'efectivo'
        else:
            if self.instance.fecha_compra:
                self.initial['fecha_compra'] = self.instance.fecha_compra
            self.fields['fecha_compra'].widget.attrs.update({
                'readonly': 'readonly',
                'class': 'form-control bg-readonly',
            })
        self.fields['numero_factura'].required = False
        self.fields['observaciones'].required = False

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is None:
            raise forms.ValidationError("La cantidad es obligatoria.")
        if cantidad <= 0:
            raise forms.ValidationError("La cantidad debe ser mayor a 0.")
        validate_cantidad_entera(str(cantidad))
        if not isinstance(cantidad, int) and not cantidad.is_integer():
            raise forms.ValidationError("La cantidad debe ser un número entero.")
        return int(cantidad)

    def clean_precio_unitario(self):
        precio = self.cleaned_data.get('precio_unitario')
        if precio is None:
            raise forms.ValidationError("El precio unitario es obligatorio.")
        try:
            precio_str = format(precio, 'f')
        except Exception:
            precio_str = str(precio)
        validate_numero_positivo(precio_str)
        if precio < 0:
            raise forms.ValidationError("El precio unitario no puede ser negativo.")
        return precio

    def clean_fecha_compra(self):
        fecha = self.cleaned_data.get('fecha_compra')
        if not fecha:
            raise forms.ValidationError("El campo fecha de compra es obligatorio.")
        today = timezone.localdate()
        if not self.instance.pk:
            if fecha > today:
                raise forms.ValidationError("No puedes registrar compras con fechas futuras.")
        else:
            if fecha != self.instance.fecha_compra:
                raise forms.ValidationError("No puedes modificar la fecha de una compra existente.")
        return fecha

    def clean_numero_factura(self):
        numero_factura = self.cleaned_data.get('numero_factura')
        if numero_factura:
            validate_sin_especiales(numero_factura)
            query = Compra.objects.filter(numero_factura=numero_factura)
            if self.instance.pk:
                query = query.exclude(pk=self.instance.pk)
            if query.exists():
                raise forms.ValidationError(f"Ya existe una compra con el número de factura '{numero_factura}'.")
        return numero_factura

    def clean_observaciones(self):
        obs = self.cleaned_data.get('observaciones')
        if obs:
            validate_sin_especiales(obs)
        return obs

    def clean(self):
        cleaned_data = super().clean()
        proveedor = cleaned_data.get('proveedor')
        producto = cleaned_data.get('producto')
        fecha = cleaned_data.get('fecha_compra')
        if proveedor and producto and fecha:
            query = Compra.objects.filter(proveedor=proveedor, producto=producto, fecha_compra=fecha)
            if self.instance.pk:
                query = query.exclude(pk=self.instance.pk)
            if query.exists():
                raise forms.ValidationError("Ya existe una compra registrada con este proveedor, producto y fecha.")
        return cleaned_data




