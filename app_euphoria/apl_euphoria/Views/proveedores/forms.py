from django import forms
from dal import autocomplete
from apl_euphoria.models import Proveedor, CategoriaProducto
import re
from django.urls import reverse_lazy
from apl_euphoria.validators import (
    validate_solo_digitos,
    validate_telefono,
    validate_solo_letras,
    validate_nombre_completo,
    validate_sin_especiales,
)

class ProveedorForm(forms.ModelForm):
    # ✅ Campo múltiple para categorías
    productos_servicios = forms.ModelMultipleChoiceField(
        queryset=CategoriaProducto.objects.all().order_by('nombre'),
        widget=autocomplete.ModelSelect2Multiple(
            url=reverse_lazy('apl_euphoria:categoria-autocomplete'),
            attrs={
                'class': 'form-control',
                'data-placeholder': 'Selecciona una o más categorías',
                'data-minimum-input-length': 0,
            }
        ),
        required=True,
        label='Productos/Servicios'
    )

    class Meta:
        model = Proveedor
        fields = [
            'nombre_Empresa', 'Nit', 'representante', 'direccion',
            'telefono', 'correo', 'ciudad', 'productos_servicios'
        ]
        widgets = {
            'nombre_Empresa': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del proveedor',
                'onkeydown': r'return !/[<>"\'/\\;=&%$#@!*\^`~|{}()\[\]]/.test(event.key)',
            }),
            'Nit': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'NIT del proveedor',
                'onkeydown': r"if(['Backspace','Delete','ArrowLeft','ArrowRight','Tab','Home','End'].includes(event.key)) return true; return !/[eE+\-a-zA-Z]/.test(event.key)",
                'inputmode': 'numeric',
            }),
            'representante': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Representante de la Empresa',
                'onkeydown': r'return !/[0-9<>"\'/\\;=&%$#@!*\^`~|{}()\[\]]/.test(event.key)',
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dirección del proveedor',
                'onkeydown': r'return !/[<>"\'/\\;=&%$#@!*\^`~|{}()\[\]]/.test(event.key)',
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Teléfono del proveedor',
                'onkeydown': r"if(['Backspace','Delete','ArrowLeft','ArrowRight','Tab','Home','End'].includes(event.key)) return true; return !/[eE+\-a-zA-Z]/.test(event.key)",
                'inputmode': 'numeric',
            }),
            'correo': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Correo del proveedor'}),
            'ciudad': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ciudad del proveedor',
                'onkeydown': r'return !/[0-9<>"\'/\\;=&%$#@!*\^`~|{}()\[\]]/.test(event.key)',
            }),
        }

    def clean_nombre_Empresa(self):
        nombre_Empresa = self.cleaned_data.get('nombre_Empresa', '').strip()
        if not nombre_Empresa:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        validate_sin_especiales(nombre_Empresa)
        return nombre_Empresa

    def clean_Nit(self):
        nit = self.cleaned_data.get('Nit', '').strip()
        if not nit:
            raise forms.ValidationError("El campo NIT es obligatorio.")
        validate_solo_digitos(nit)
        if len(nit) < 5 or len(nit) > 20:
            raise forms.ValidationError("El NIT debe tener entre 5 y 20 dígitos.")
        return nit

    def clean_representante(self):
        representante = self.cleaned_data.get('representante', '').strip()
        if not representante:
            raise forms.ValidationError("El campo Representante es obligatorio.")
        validate_nombre_completo(representante)
        return representante

    def clean_direccion(self):
        direccion = self.cleaned_data.get('direccion', '').strip()
        if not direccion:
            raise forms.ValidationError("El campo Dirección es obligatorio.")
        validate_sin_especiales(direccion)
        return direccion

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono', '').strip()
        if not telefono:
            raise forms.ValidationError("El campo Teléfono es obligatorio.")
        validate_telefono(telefono)
        return telefono

    def clean_correo(self):
        correo = self.cleaned_data.get('correo', '').strip()
        if not correo:
            raise forms.ValidationError("El campo Correo es obligatorio.")
        patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(patron, correo):
            raise forms.ValidationError("El formato del correo no es válido.")
        return correo

    def clean_ciudad(self):
        ciudad = self.cleaned_data.get('ciudad', '').strip()
        if not ciudad:
            raise forms.ValidationError("El campo Ciudad es obligatorio.")
        validate_solo_letras(ciudad)
        return ciudad

