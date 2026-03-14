from django import forms
from django.utils import timezone
from apl_euphoria.models import Venta, DetalleVenta, Pedido, Cliente, MetodoPago
from apl_euphoria.validators import validate_numero_positivo, validate_cantidad_entera


class DetalleVentaForm(forms.ModelForm):
    class Meta:
        model = DetalleVenta
        fields = ['producto', 'cantidad', 'precio_unitario']
        widgets = {
            'producto': forms.Select(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
            }),
            'precio_unitario': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
            }),
        }

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is not None:
            validate_cantidad_entera(str(cantidad))
        return cantidad

    def clean_precio_unitario(self):
        precio = self.cleaned_data.get('precio_unitario')
        if precio is not None:
            validate_numero_positivo(str(precio))
        return precio


class VentaForm(forms.ModelForm):
    class Meta:
        model = Venta
        fields = ['id_vendedor', 'id_cliente', 'metodo_pago', 'estado_pago', 'fecha', 'id_pedido']
        widgets = {
            'id_vendedor': forms.Select(attrs={'class': 'form-control'}),
            'id_cliente': forms.Select(attrs={'class': 'form-control'}),
            'metodo_pago': forms.Select(attrs={'class': 'form-control'}),
            'estado_pago': forms.Select(attrs={'class': 'form-control'}),
            'fecha': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'id_pedido': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        self.es_venta_pedido = kwargs.pop('es_venta_pedido', False)
        super().__init__(*args, **kwargs)

        self.fields['id_cliente'].required = self.es_venta_pedido
        self.fields['id_pedido'].required = self.es_venta_pedido
        self.fields['estado_pago'].required = True

        if 'metodo_pago' in self.fields:
            metodo_pago_choices = [choice for choice in MetodoPago.choices if choice[0] != 'CE']
            self.fields['metodo_pago'].widget.choices = [('', '---------')] + metodo_pago_choices

        pedidos_disponibles = Pedido.objects.filter(
            estado_pago__in=['P', 'C']
        ).exclude(
            id_pedido__in=Venta.objects.filter(
                id_pedido__isnull=False
            ).exclude(
                id_venta=self.instance.id_venta if self.instance and hasattr(self.instance, 'id_venta') else None
            ).values_list('id_pedido', flat=True)
        ).order_by('-fecha')

        self.fields['id_pedido'].queryset = pedidos_disponibles
        self.fields['id_pedido'].empty_label = "Seleccione un pedido"
        self.fields['id_cliente'].empty_label = "Seleccionar cliente (opcional para venta presencial)"
        self.fields['id_cliente'].queryset = Cliente.objects.all().order_by('nombre_completo')

        if self.es_venta_pedido and self.instance and self.instance.id_pedido:
            self.initial['id_pedido'] = self.instance.id_pedido

        if self.instance and self.instance.fecha:
            self.initial['fecha'] = self.instance.fecha.strftime('%Y-%m-%d')

    def clean_fecha(self):
        fecha = self.cleaned_data.get('fecha')
        if not fecha:
            raise forms.ValidationError("La fecha es obligatoria.")

        if not self.instance.pk:
            hoy = timezone.localtime(timezone.now()).date()
            if fecha < hoy:
                raise forms.ValidationError("La fecha de la venta no puede ser en el pasado.")
        return fecha

    def clean(self):
        cleaned_data = super().clean()
        id_cliente = cleaned_data.get('id_cliente')
        id_pedido = cleaned_data.get('id_pedido')
        estado_pago = cleaned_data.get('estado_pago')

        tipo_venta = self.data.get('tipo_venta_hidden')
        es_venta_pedido_field = self.data.get('es_venta_pedido')
        if tipo_venta:
            es_venta_pedido = tipo_venta == 'pedido'
        elif es_venta_pedido_field:
            es_venta_pedido = es_venta_pedido_field == 'true'
        else:
            es_venta_pedido = self.es_venta_pedido

        if not estado_pago:
            self.add_error('estado_pago', 'Debe seleccionar un estado de pago.')

        if es_venta_pedido:
            if not id_pedido:
                self.add_error('id_pedido', 'Debe seleccionar un pedido para este tipo de venta.')
            if not id_cliente:
                self.add_error('id_cliente', 'Debe seleccionar un cliente para ventas por pedido.')
            if id_pedido and id_pedido.estado_pago not in ['P', 'C']:
                self.add_error('id_pedido',
                               f'El pedido seleccionado está en estado "{id_pedido.get_estado_pago_display()}" y no se puede procesar.')
            if id_pedido:
                venta_existente = Venta.objects.filter(id_pedido=id_pedido).exclude(
                    id_venta=self.instance.id_venta if self.instance and hasattr(self.instance, 'id_venta') else None
                ).first()
                if venta_existente:
                    self.add_error('id_pedido',
                                   f'Este pedido ya fue procesado en la venta #{venta_existente.id_venta}.')
        else:
            if id_pedido:
                self.add_error('id_pedido', 'Las ventas presenciales no deben tener pedido asociado.')

        return cleaned_data


DetalleVentaFormSet = forms.inlineformset_factory(
    Venta, DetalleVenta, form=DetalleVentaForm, extra=1, can_delete=True
)

