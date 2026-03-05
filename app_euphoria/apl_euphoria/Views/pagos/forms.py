from django import forms
from django.forms import NumberInput
from django.utils import timezone
from apl_euphoria.models import PagoNuevo, Venta
from apl_euphoria.validators import validate_numero_positivo, validate_solo_digitos, validate_sin_especiales


class PagoForm(forms.ModelForm):
    class Meta:
        model = PagoNuevo
        fields = [
            'venta', 'cliente', 'metodo_pago', 'monto_total',
            'fecha_pago', 'numero_transaccion', 'banco_origen',
            'numero_cuenta_origen', 'observaciones'
        ]
        widgets = {
            'fecha_pago': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'monto_total': NumberInput(attrs={
                'min': '100',
                'step': '100',
                'placeholder': 'Ingrese el monto',
                'inputmode': 'decimal',
                'class': 'form-control',
                'readonly': True,
                'onkeydown': r'return !/[eE+\-]/.test(event.key)',
            }),
            'metodo_pago': forms.Select(attrs={'class': 'form-control'}),
            'numero_transaccion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de transacción (opcional)'
            }),
            'banco_origen': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Bancolombia, Banco de Bogotá'
            }),
            'numero_cuenta_origen': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Últimos 4 dígitos',
                'maxlength': '4',
                'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
                'inputmode': 'numeric',
            }),
            'observaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Observaciones adicionales...'
            }),
            'venta': forms.Select(attrs={'class': 'form-control'}),
            'cliente': forms.Select(attrs={'class': 'form-control'}),
        }
        labels = {
            'venta': 'Venta',
            'cliente': 'Cliente',
            'metodo_pago': 'Método de Pago',
            'monto_total': 'Monto Total',
            'fecha_pago': 'Fecha de Pago',
            'numero_transaccion': 'Número de Transacción',
            'banco_origen': 'Banco de Origen',
            'numero_cuenta_origen': 'Últimos 4 dígitos de cuenta',
            'observaciones': 'Observaciones'
        }

    def __init__(self, *args, **kwargs):
        venta_id = kwargs.pop('venta_id', None)
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if 'class' not in field.widget.attrs:
                field.widget.attrs['class'] = 'form-control'
        if venta_id:
            try:
                venta = Venta.objects.get(id_venta=venta_id)
                self.fields['venta'].initial = venta
                self.fields['venta'].widget.attrs['readonly'] = True
                self.fields['cliente'].initial = venta.id_cliente
                self.fields['cliente'].widget.attrs['readonly'] = True
                self.fields['monto_total'].initial = venta.total
                self.fields['venta'].queryset = Venta.objects.filter(id_venta=venta_id)
            except Venta.DoesNotExist:
                pass
        else:
            self.fields['venta'].queryset = Venta.objects.all()

    def clean_fecha_pago(self):
        fecha_pago = self.cleaned_data.get('fecha_pago')
        if not fecha_pago:
            raise forms.ValidationError("El campo de fecha es obligatorio.")
        hoy = timezone.localdate()
        if fecha_pago < hoy:
            raise forms.ValidationError("No se pueden ingresar fechas pasadas.")
        return fecha_pago

    def clean_monto_total(self):
        monto_total = self.cleaned_data.get('monto_total')
        venta = self.cleaned_data.get('venta')
        if not monto_total:
            raise forms.ValidationError("El monto es obligatorio.")
        validate_numero_positivo(str(monto_total))
        if monto_total <= 0:
            raise forms.ValidationError("El monto debe ser mayor a cero.")
        if venta and monto_total > venta.total:
            raise forms.ValidationError(
                f"El monto no puede exceder el total de la venta (${venta.total})"
            )
        return monto_total

    def clean_numero_cuenta_origen(self):
        numero_cuenta = self.cleaned_data.get('numero_cuenta_origen')
        if numero_cuenta:
            validate_solo_digitos(numero_cuenta)
        return numero_cuenta

    def clean_banco_origen(self):
        banco = self.cleaned_data.get('banco_origen')
        if banco:
            validate_sin_especiales(banco)
        return banco

    def clean_numero_transaccion(self):
        num = self.cleaned_data.get('numero_transaccion')
        if num:
            validate_sin_especiales(num)
        return num

    def clean_observaciones(self):
        obs = self.cleaned_data.get('observaciones')
        if obs:
            validate_sin_especiales(obs)
        return obs

    def clean(self):
        cleaned_data = super().clean()
        metodo_pago = cleaned_data.get('metodo_pago')
        banco_origen = cleaned_data.get('banco_origen')
        if metodo_pago == 'transferencia' and not banco_origen:
            raise forms.ValidationError({
                'banco_origen': 'El banco de origen es obligatorio para transferencias.'
            })
        return cleaned_data


class PagoRapidoForm(forms.Form):
    """Formulario simplificado para pagos rápidos desde la lista de ventas."""
    metodo_pago = forms.ChoiceField(
        choices=[],
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Método de Pago'
    )
    numero_transaccion = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Número de transacción (opcional)'
        }),
        label='Número de Transacción'
    )
    banco_origen = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: Bancolombia, Banco de Bogotá'
        }),
        label='Banco de Origen'
    )
    numero_cuenta_origen = forms.CharField(
        required=False,
        max_length=4,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Últimos 4 dígitos',
            'maxlength': '4',
            'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
            'inputmode': 'numeric',
        }),
        label='Últimos 4 dígitos'
    )
    observaciones = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Observaciones adicionales...'
        }),
        label='Observaciones'
    )

    def __init__(self, *args, **kwargs):
        from apl_euphoria.models import metodoPago
        super().__init__(*args, **kwargs)
        self.fields['metodo_pago'].choices = metodoPago.choices

    def clean_numero_cuenta_origen(self):
        numero_cuenta = self.cleaned_data.get('numero_cuenta_origen')
        if numero_cuenta:
            validate_solo_digitos(numero_cuenta)
        return numero_cuenta


class ActualizarEstadoPagoForm(forms.ModelForm):
    """Formulario para actualizar el estado de un pago."""
    class Meta:
        model = PagoNuevo
        fields = ['estado', 'observaciones']
        widgets = {
            'estado': forms.Select(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
        }
        labels = {
            'estado': 'Estado del Pago',
            'observaciones': 'Observaciones'
        }



