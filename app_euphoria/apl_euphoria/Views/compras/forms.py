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
            'proveedor',
            'administrador',
            'fecha_compra',
            'estado',
            'metodo_pago',
            'numero_factura',
            'observaciones',
        ]
        widgets = {
            'fecha_compra': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }, format='%Y-%m-%d'),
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
            'metodo_pago': forms.Select(attrs={'class': 'form-control'}),
            'numero_factura': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: FAC-2024-001 (opcional)',
            }),
            'observaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Observaciones adicionales (opcional)',
                'rows': 3,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            # Nueva compra: defaults
            self.initial['fecha_compra'] = timezone.localdate()
            self.initial['estado']       = 'pendiente'
            self.initial['metodo_pago']  = 'efectivo'
        else:
            # Edicion: fecha readonly
            if self.instance.fecha_compra:
                self.initial['fecha_compra'] = self.instance.fecha_compra
            self.fields['fecha_compra'].widget.attrs.update({
                'readonly': 'readonly',
                'class': 'form-control bg-light',
                'style': 'cursor: not-allowed;',
            })
        self.fields['numero_factura'].required = False
        self.fields['observaciones'].required  = False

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
                raise forms.ValidationError(
                    f"Ya existe una compra con el número de factura '{numero_factura}'."
                )
        return numero_factura

    def clean_observaciones(self):
        obs = self.cleaned_data.get('observaciones')
        if obs:
            validate_sin_especiales(obs)
        return obs