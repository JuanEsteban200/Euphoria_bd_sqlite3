from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from dal import autocomplete
from django_select2.forms import Select2Widget
from decimal import Decimal, InvalidOperation
from apl_euphoria.models import (
    Pedido, DetallePedido, Cliente, Vendedor
)
from apl_euphoria.validators import (
    validate_telefono, validate_numero_positivo, validate_cantidad_entera,
    validate_sin_especiales,
)


class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = [
            'id_cliente', 'fecha', 'estado_envio', 'metodo_pago', 'observaciones',
            'fecha_entrega_estimada', 'direccion_entrega', 'telefono_contacto',
            'id_vendedor', 'motivo_cancelacion',
        ]
        widgets = {
            'id_cliente': autocomplete.ModelSelect2(
                url='cliente-autocomplete',
                attrs={'class': 'form-control'}
            ),
            'fecha': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'estado_envio': autocomplete.ModelSelect2(
                url='estado_envio-autocomplete',
                attrs={'class': 'form-control'}
            ),
            'metodo_pago': autocomplete.ModelSelect2(
                url='metodo-pago-autocomplete',
                attrs={'class': 'form-control'}
            ),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'fecha_entrega_estimada': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'direccion_entrega': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono_contacto': forms.TextInput(attrs={
                'class': 'form-control',
                'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
                'inputmode': 'numeric',
            }),
            'id_vendedor': autocomplete.ModelSelect2(
                url='vendedor-autocomplete',
                attrs={'class': 'form-control'}
            ),
            'motivo_cancelacion': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Explique el motivo de cancelación...',
                'rows': 3,
                'style': 'display:none;'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['id_cliente'].queryset = Cliente.objects.all().order_by('nombre_completo')
        self.fields['id_cliente'].empty_label = "Seleccione un cliente"
        try:
            self.fields['id_vendedor'].queryset = Vendedor.objects.filter(estado='A').order_by('nombre_completo')
            self.fields['id_vendedor'].empty_label = "Seleccione un responsable (opcional)"
        except Exception:
            self.fields['id_vendedor'].queryset = Vendedor.objects.none()
            self.fields['id_vendedor'].empty_label = "No hay vendedores disponibles"

    def clean_fecha(self):
        fecha = self.cleaned_data.get('fecha')
        if not fecha:
            raise forms.ValidationError("La fecha del pedido es obligatoria.")
        today = timezone.localdate()
        if fecha < today:
            raise forms.ValidationError("No puedes registrar un pedido en una fecha pasada.")
        if fecha > today + timezone.timedelta(days=60):
            raise forms.ValidationError("No puedes registrar un pedido a más de 60 días en el futuro.")
        return fecha

    def clean_fecha_entrega_estimada(self):
        fecha = self.cleaned_data.get('fecha_entrega_estimada')
        if not fecha:
            raise forms.ValidationError("La fecha de entrega es obligatoria.")
        today = timezone.localdate()
        if fecha < today:
            raise forms.ValidationError("La fecha de entrega no puede ser anterior a hoy.")
        if fecha > today + timezone.timedelta(days=60):
            raise forms.ValidationError("La fecha de entrega no puede superar los 60 días desde hoy.")
        return fecha

    def clean_telefono_contacto(self):
        telefono = self.cleaned_data.get('telefono_contacto')
        if telefono:
            validate_telefono(str(telefono).strip())
        return telefono

    def clean_direccion_entrega(self):
        direccion = self.cleaned_data.get('direccion_entrega')
        if not direccion or not direccion.strip():
            raise forms.ValidationError("La dirección de entrega es obligatoria.")
        validate_sin_especiales(direccion)
        return direccion.strip()

    def clean_observaciones(self):
        obs = self.cleaned_data.get('observaciones')
        if obs:
            validate_sin_especiales(obs)
        return obs

    def clean(self):
        cleaned_data = super().clean()
        estado = cleaned_data.get("estado_envio")
        motivo = cleaned_data.get("motivo_cancelacion")
        cliente = cleaned_data.get("id_cliente")
        fecha = cleaned_data.get("fecha")
        fecha_entrega = cleaned_data.get("fecha_entrega_estimada")

        if estado not in ['pendiente', 'en_transito', 'entregado', 'devuelto', 'cancelado']:
            raise forms.ValidationError("Estado de envío no válido.")

        if estado == "cancelado" and not motivo:
            self.add_error("motivo_cancelacion", "Debe especificar el motivo de cancelación.")

        if estado != "cancelado":
            cleaned_data["motivo_cancelacion"] = None

        if cliente and fecha and not self.instance.pk:
            if Pedido.objects.filter(id_cliente=cliente, fecha__date=fecha).exists():
                raise forms.ValidationError(
                    "Ya existe un pedido registrado para este cliente en esa fecha."
                )

        if fecha_entrega and fecha and fecha_entrega < fecha:
            raise forms.ValidationError(
                "La fecha de entrega no puede ser anterior a la fecha del pedido."
            )
        return cleaned_data

    def save(self, commit=True):
        pedido = super().save(commit=False)
        pedido.activo = (pedido.estado_envio in ['pendiente', 'en_transito', 'entregado'])
        if commit:
            pedido.save()
        return pedido


class PedidoAdminForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = '__all__'
        widgets = {
            'id_cliente': autocomplete.ModelSelect2(url='cliente-autocomplete', attrs={'class': 'form-control'}),
            'estado': autocomplete.ModelSelect2(url='estado-autocomplete', attrs={'class': 'form-control'}),
            'metodo_pago': autocomplete.ModelSelect2(url='metodo-pago-autocomplete', attrs={'class': 'form-control'}),
            'id_vendedor': autocomplete.ModelSelect2(url='vendedor-autocomplete', attrs={'class': 'form-control'}),
            'fecha': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'fecha_entrega_estimada': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'fecha_entrega_real': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'direccion_entrega': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono_contacto': forms.TextInput(attrs={
                'class': 'form-control',
                'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
                'inputmode': 'numeric',
            }),
            'referencia_direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'notas_internas': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'origen': forms.Select(attrs={'class': 'form-control'}),
            'activo': forms.CheckboxInput(),
            'requiere_factura': forms.CheckboxInput(),
            'motivo_cancelacion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Explique el motivo de cancelación...',
                'style': 'display:none;'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['estado_anterior'].disabled = True
        self.fields['total'].disabled = True
        if 'id_vendedor' in self.fields:
            self.fields['id_vendedor'].queryset = Vendedor.objects.filter(estado='A')
        if self.instance and self.instance.estado == 'X':
            self.fields['motivo_cancelacion'].widget.attrs['style'] = ''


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
                'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
            }),
            'precio_unitario': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '100',
                'min': '100',
                'onkeydown': r'return !/[eE+\-a-zA-Z]/.test(event.key)',
                'oninput': "let value = parseFloat(this.value); if (value < 100 || value % 100 !== 0) this.value = Math.max(100, Math.floor(value / 100) * 100 || 100);",
            }),
        }
        labels = {'precio_unitario': 'Precio Unitario (Mínimo $100)'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fecha_entrega'].widget.attrs['min'] = timezone.now().date().strftime('%Y-%m-%d')
        if self.instance and self.instance.pk:
            self.fields['fecha_entrega'].initial = self.instance.fecha_entrega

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
                    f"La cantidad no puede exceder el stock disponible ({self.cleaned_data['producto'].cantidades}).")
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

