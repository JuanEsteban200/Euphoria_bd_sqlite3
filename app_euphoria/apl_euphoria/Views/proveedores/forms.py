from django import forms
from django.urls import reverse_lazy
from dal import autocomplete
from apl_euphoria.models import Proveedor
from apl_euphoria.validators import (
    validate_telefono, validate_solo_digitos,
    validate_solo_letras, validate_sin_especiales,
)
import re


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ['nombre_Empresa', 'Nit', 'representante', 'direccion', 'telefono', 'correo', 'ciudad',
                  'productos_servicios']
        widgets = {
            'nombre_Empresa': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la empresa proveedora',
            }),
            'Nit': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'NIT del proveedor (solo números)',
                'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
                'inputmode': 'numeric',
            }),
            'representante': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del representante',
                'onkeypress': r"return /[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]/.test(event.key)",
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dirección del proveedor',
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Teléfono del proveedor (solo números)',
                'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
                'inputmode': 'numeric',
            }),
            'correo': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Correo del proveedor',
            }),
            'ciudad': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ciudad',
                'onkeypress': r"return /[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]/.test(event.key)",
            }),
            'productos_servicios': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:categoria-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona una categoria',
                    'data-minimum-input-length': 0,
                }
            ),
        }

    def clean_nombre_Empresa(self):
        nombre = self.cleaned_data.get('nombre_Empresa')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        validate_sin_especiales(nombre)
        return nombre

    def clean_Nit(self):
        nit = self.cleaned_data.get('Nit')
        if nit:
            validate_solo_digitos(nit)
        return nit

    def clean_representante(self):
        representante = self.cleaned_data.get('representante')
        if representante:
            validate_solo_letras(representante)
        return representante

    def clean_ciudad(self):
        ciudad = self.cleaned_data.get('ciudad')
        if ciudad:
            validate_solo_letras(ciudad)
        return ciudad

    def clean_direccion(self):
        direccion = self.cleaned_data.get('direccion')
        if direccion:
            validate_sin_especiales(direccion)
        return direccion

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono:
            validate_telefono(telefono)
        return telefono

    def clean_correo(self):
        correo = self.cleaned_data.get('correo')
        if not correo:
            raise forms.ValidationError("El campo Correo es obligatorio.")
        patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(patron, correo):
            raise forms.ValidationError("El formato del correo no es válido.")
        return correo

