from django import forms
from django.forms import TextInput, NumberInput
from decimal import Decimal, InvalidOperation
from apl_euphoria.models import Pago, Factura
from dal import autocomplete
from django.urls import reverse_lazy
from django.utils import timezone
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

# -------------------------------
# Formulario de Pago
# -------------------------------

class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['cliente','fecha_pago','monto','metodo_pago', 'confirmacion_pago']
        widgets = {
            'cliente': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:cliente-autocomplete'), 
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un cliente',
                    'data-minimum-input-length': 0,
                   
                }
            ),
            'fecha_pago': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control'
                }
            ),
            'monto': NumberInput(
                attrs={
                    'min': '100',
                    'step': '100',
                    'placeholder': 'Ingrese el monto',
                    'inputmode': 'decimal',
                    'lang': 'en',
                    'class': 'form-control'
                }
            ),
            'confirmacion_pago': forms.Select(attrs={'class': 'form-control'}),
        }
        
        

    def __init__(self, *args, **kwargs):
        super(PagoForm, self).__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, forms.DateInput) and not 'class' in field.widget.attrs:
                field.widget.attrs['class'] = 'form-control'

    def clean_fecha_pago(self):
        fecha_pago = self.cleaned_data.get('fecha_pago')

        if not fecha_pago:
            raise forms.ValidationError("El campo de fecha es obligatorio.")

        hoy = timezone.localdate()
        if fecha_pago < hoy:
            raise forms.ValidationError("No se pueden ingresar fechas pasadas.")

        return fecha_pago


# -------------------------------
# Formulario de Factura
# -------------------------------

class FacturaForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fecha'].widget.attrs['autofocus'] = True

        for field in self.visible_fields():
            field.field.widget.attrs['class'] = 'form-control'
            field.field.widget.attrs['autocomplete'] = 'off'

        if 'total' in self.fields:
            self.fields['total'].widget.attrs['readonly'] = True

    def clean_precio_unitario(self):
        data = self.data.get('precio_unitario')

        if data:
            data = data.replace('.', '.')
            try:
                precio = Decimal(data)
            except InvalidOperation:
                raise forms.ValidationError('Ingrese un número válido para el precio.')

            if precio < 100:
                raise forms.ValidationError('El precio unitario debe ser de al menos 100.')
            return precio

        raise forms.ValidationError('Este campo es obligatorio.')

    def clean_fecha(self):
        fecha = self.cleaned_data.get('fecha')

        if not fecha:
            raise forms.ValidationError("El campo de fecha es obligatorio.")

        hoy = timezone.localdate()
        if fecha < hoy:
            raise forms.ValidationError("La fecha no puede ser en el pasado.")

        return fecha

    def clean_correo(self):
        correo = self.cleaned_data.get('correo')

        if not correo:
            raise forms.ValidationError("El campo de correo es obligatorio.")

        try:
            validate_email(correo)
        except ValidationError:
            raise forms.ValidationError("Ingrese un correo electrónico válido (por ejemplo: nombre@gmail.com).")

        return correo

    def clean(self):
        cleaned_data = super().clean()
        cantidad = cleaned_data.get('cantidad')
        precio_unitario = cleaned_data.get('precio_unitario')

        if cantidad is not None and precio_unitario is not None:
            total = cantidad * precio_unitario
            cleaned_data['total'] = total
            self.instance.total = total

        return cleaned_data

    class Meta:
        model = Factura
        fields = '__all__'
        widgets = {
             'cliente': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:cliente-autocomplete'), 
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un cliente',
                    'data-minimum-input-length': 0,
                   
                }
            ),
            'precio_unitario': NumberInput(attrs={
                'min': '100',
                'step': '100',
                'placeholder': 'Ingrese el precio unitario',
                'inputmode': 'decimal',
                'lang': 'en'
            }),

            'correo': TextInput(attrs={
                'placeholder': 'Ingrese su correo',
            }),
            
             'producto': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:producto-autocomplete'), 
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un producto',
                    'data-minimum-input-length': 0,
                   
                }
            ),

            'descripcion': TextInput(attrs={
                'placeholder': 'Descripcion: ',
            }),

            'cantidad': NumberInput(attrs={
                'min': '1',
                'step': '1',
                'placeholder': 'Ingrese la cantidad',
            }),

            'fecha': TextInput(attrs={
                'placeholder': 'Seleccione la fecha',
                'type': 'date'
            }),

            'total': NumberInput(attrs={
                'placeholder': 'TOTAL',
            }),
        }
