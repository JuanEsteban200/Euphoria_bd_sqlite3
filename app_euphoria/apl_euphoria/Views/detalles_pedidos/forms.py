from django import forms
from django_select2.forms import Select2Widget
from decimal import Decimal, InvalidOperation
from django.core.exceptions import ValidationError
from apl_euphoria.models import DetallePedido, Pedido
from apl_euphoria.validators import validate_numero_positivo, validate_cantidad_entera


class DetallePedidoForm(forms.ModelForm):
    class Meta:
        model = DetallePedido
        fields = ['id_pedido', 'producto', 'cantidad', 'precio_unitario']
        widgets = {
            'id_pedido': Select2Widget(attrs={'class': 'form-control'}),
            'producto': Select2Widget(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'step': '1',
                'onkeydown': r'return !/[eE+\-]/.test(event.key)',
            }),
            'precio_unitario': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '100',
                'min': '100',
                'onkeydown': r'return !/[eE+\-]/.test(event.key)',
                'oninput': "let value = parseFloat(this.value); if (value < 100 || value % 100 !== 0) this.value = Math.max(100, Math.floor(value / 100) * 100 || 100);",
            }),
        }
        labels = {'precio_unitario': 'Precio Unitario (Mínimo $100)'}

    def clean_id_pedido(self):
        id_pedido = self.cleaned_data.get('id_pedido')
        if not id_pedido:
            raise ValidationError("El campo Id Pedido es obligatorio.")
        return id_pedido

    def clean_producto(self):
        producto = self.cleaned_data.get('producto')
        if not producto:
            raise ValidationError("El campo Producto es obligatorio.")
        return producto

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is None or cantidad <= 0:
            raise ValidationError("La cantidad debe ser mayor que 0.")
        validate_cantidad_entera(str(cantidad))
        if 'producto' in self.cleaned_data and self.cleaned_data['producto']:
            if cantidad > self.cleaned_data['producto'].cantidades:
                raise ValidationError(
                    f"La cantidad no puede exceder el stock disponible ({self.cleaned_data['producto'].cantidades})."
                )
        return cantidad

    def clean_precio_unitario(self):
        precio = self.cleaned_data.get('precio_unitario')
        if precio is None:
            raise ValidationError("El precio unitario es obligatorio.")
        try:
            precio = Decimal(str(precio))
        except (InvalidOperation, ValueError):
            raise ValidationError("Ingrese un número válido para el precio.")
        validate_numero_positivo(str(precio))
        if precio < 100:
            raise ValidationError("El precio unitario debe ser de al menos 100.")
        if precio % 100 != 0:
            raise ValidationError("El precio unitario debe ser un múltiplo de 100 (ej. 100, 200, 300, etc.).")
        return precio

    def clean(self):
        cleaned_data = super().clean()
        id_pedido = cleaned_data.get('id_pedido')
        producto = cleaned_data.get('producto')
        if id_pedido and producto:
            if DetallePedido.objects.filter(id_pedido=id_pedido, producto=producto).exclude(
                    id_detalle=self.instance.id_detalle if self.instance.pk else None).exists():
                raise ValidationError("Este producto ya está asociado a este pedido.")
        cantidad = cleaned_data.get('cantidad')
        precio_unitario = cleaned_data.get('precio_unitario')
        if cantidad and precio_unitario and (cantidad * precio_unitario <= 0):
            raise ValidationError("El subtotal debe ser mayor que 0.")
        return cleaned_data


DetallePedidoFormSet = forms.inlineformset_factory(
    Pedido, DetallePedido, form=DetallePedidoForm, extra=1, can_delete=True
)

