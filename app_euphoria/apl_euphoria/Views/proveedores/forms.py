from django import forms
from dal import autocomplete
from apl_euphoria.models import Proveedor, CategoriaProducto
import re
from django.urls import reverse_lazy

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
            'nombre_Empresa': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del proveedor'}),
            'Nit': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'NIT del proveedor'}),
            'representante': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Representante de la Empresa'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dirección del proveedor'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Teléfono del proveedor'}),
            'correo': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Correo del proveedor'}),
            'ciudad': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ciudad del proveedor'}),
        }

    def clean_nombre_Empresa(self):
        nombre_Empresa = self.cleaned_data.get('nombre_Empresa')
        if not nombre_Empresa:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre_Empresa

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and not telefono.isdigit():
            raise forms.ValidationError("El campo Teléfono debe contener solo números.")
        return telefono

    def clean_correo(self):
        correo = self.cleaned_data.get('correo')
        if not correo:
            raise forms.ValidationError("El campo Correo es obligatorio.")
        patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(patron, correo):
            raise forms.ValidationError("El formato del correo no es válido.")
        return correo