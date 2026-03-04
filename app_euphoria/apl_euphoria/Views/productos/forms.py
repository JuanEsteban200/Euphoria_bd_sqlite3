from django import forms
from django.urls import reverse_lazy
from django.core.exceptions import ValidationError
from dal import autocomplete
from apl_euphoria.models import Producto
from apl_euphoria.validators import (
    validate_image_file, validate_image_size, validate_image_dimensions,
    validate_numero_positivo, validate_cantidad_entera, validate_sin_especiales,
)


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = [
            'nombre', 'precio', 'cantidades', 'categoria', 'marca',
            'descripcion_breve', 'estado', 'imagen', 'imagen_2', 'imagen_3'
        ]
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese el nombre del producto'
            }),
            'precio': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese el precio',
                'step': '100',
                'min': '0',
                'onkeydown': r"if(['Backspace','Delete','ArrowLeft','ArrowRight','Tab','Home','End'].includes(event.key)) return true; return !/[eE+\-a-zA-Z]/.test(event.key)",
            }),
            'cantidades': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese la cantidad',
                'min': '0',
                'onkeydown': r"if(['Backspace','Delete','ArrowLeft','ArrowRight','Tab','Home','End'].includes(event.key)) return true; return !/[eE+\-a-zA-Z]/.test(event.key)",
            }),
            'categoria': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:categoria-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona una categoria',
                    'data-minimum-input-length': 0,
                }
            ),
            'marca': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:marca-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona una marca',
                    'data-minimum-input-length': 0,
                }
            ),
            'descripcion_breve': forms.Textarea(attrs={
                'rows': 8,
                'class': 'form-control',
                'placeholder': 'Ingrese una descripción breve del producto',
                'style': 'min-height: 180px; resize: vertical;'
            }),
            'estado': forms.Select(attrs={'class': 'form-control'}),
            'imagen': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/jpeg,image/jpg,image/png,image/gif,image/webp,image/bmp',
            }),
            'imagen_2': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/jpeg,image/jpg,image/png,image/gif,image/webp,image/bmp',
            }),
            'imagen_3': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/jpeg,image/jpg,image/png,image/gif,image/webp,image/bmp',
            }),
        }

    def __init__(self, *args, **kwargs):
        self.is_edit_mode = kwargs.pop('is_edit_mode', False)
        super().__init__(*args, **kwargs)
        if self.is_edit_mode or (self.instance and self.instance.pk):
            # readonly: el navegador SÍ envía el valor al servidor
            self.fields['cantidades'].widget.attrs['readonly'] = 'readonly'
            self.fields['cantidades'].widget.attrs['class'] = 'form-control bg-light'
            self.fields['cantidades'].widget.attrs.pop('onkeydown', None)
            self.fields['cantidades'].widget.attrs['title'] = (
                'Para cambiar la cantidad vaya a Ajustar Inventario'
            )
            self.fields['cantidades'].help_text = (
                '⚠️ Para modificar la cantidad debe ir a <strong>Ajustar Inventario</strong>.'
            )

    def clean_precio(self):
        precio = self.cleaned_data.get('precio')
        if precio is None:
            raise forms.ValidationError("El precio es obligatorio.")
        # Convertir a string sin notación científica para validar
        try:
            precio_str = format(precio, 'f')
        except Exception:
            precio_str = str(precio)
        validate_numero_positivo(precio_str)
        if precio < 100:
            raise forms.ValidationError("El precio no puede ser menor de 100.")
        return precio

    def clean_cantidades(self):
        cantidades = self.cleaned_data.get('cantidades')
        # En modo edición, el campo es readonly → viene el valor del POST
        # Si por algún motivo no viene, preservar el de la instancia
        if self.is_edit_mode or (self.instance and self.instance.pk):
            if cantidades is None:
                return self.instance.cantidades
            # No validar ni permitir cambios — devolver siempre el valor original
            return self.instance.cantidades
        # Solo en CREACIÓN validar normalmente
        if cantidades is None or cantidades <= 0:
            raise forms.ValidationError("La cantidad debe ser mayor a 0.")
        validate_cantidad_entera(str(cantidades))
        return cantidades

    def clean_nombre(self):
        nombre_producto = self.cleaned_data['nombre'].strip()
        validate_sin_especiales(nombre_producto)
        try:
            producto_existente = Producto.objects.get(nombre__iexact=nombre_producto)
            if self.instance and self.instance.pk == producto_existente.pk:
                pass
            else:
                raise ValidationError(f'Ya existe un producto con el nombre "{nombre_producto}".')
        except Producto.DoesNotExist:
            pass
        return nombre_producto

    def clean_imagen(self):
        imagen = self.cleaned_data.get('imagen')
        if not imagen:
            if self.instance and self.instance.pk and self.instance.imagen:
                return self.instance.imagen
            return imagen
        validate_image_file(imagen)
        validate_image_size(imagen)
        validate_image_dimensions(imagen)
        return imagen

    def clean_imagen_2(self):
        imagen_2 = self.cleaned_data.get('imagen_2')
        if not imagen_2:
            if self.instance and self.instance.pk and self.instance.imagen_2:
                return self.instance.imagen_2
            return imagen_2
        validate_image_file(imagen_2)
        validate_image_size(imagen_2)
        validate_image_dimensions(imagen_2)
        return imagen_2

    def clean_imagen_3(self):
        imagen_3 = self.cleaned_data.get('imagen_3')
        if not imagen_3:
            if self.instance and self.instance.pk and self.instance.imagen_3:
                return self.instance.imagen_3
            return imagen_3
        validate_image_file(imagen_3)
        validate_image_size(imagen_3)
        validate_image_dimensions(imagen_3)
        return imagen_3


class ProductoVendedorForm(ProductoForm):
    """Formulario de producto para vendedores. El precio es de solo lectura."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # readonly para que el valor SÍ llegue al servidor
        self.fields['precio'].widget.attrs['readonly'] = 'readonly'
        self.fields['precio'].widget.attrs['class'] = 'form-control bg-light'
        self.fields['precio'].widget.attrs.pop('onkeydown', None)
        self.fields['precio'].help_text = '🔒 El precio solo puede ser modificado por el Administrador.'

    def clean_precio(self):
        # Preservar siempre el precio original de la BD para vendedores
        if self.instance and self.instance.pk:
            return self.instance.precio
        # En creación: validar normalmente
        precio = self.cleaned_data.get('precio')
        if precio is not None:
            try:
                precio_str = format(precio, 'f')
            except Exception:
                precio_str = str(precio)
            validate_numero_positivo(precio_str)
            if precio < 100:
                raise forms.ValidationError("El precio no puede ser menor de 100.")
        return precio


class AjusteInventarioForm(forms.Form):
    """Formulario para ajustar la cantidad de inventario de un producto."""
    TIPO_AJUSTE_CHOICES = [
        ('', 'Seleccione tipo de ajuste'),
        ('establecer', 'Establecer cantidad exacta'),
        ('incrementar', 'Incrementar stock (agregar)'),
        ('decrementar', 'Decrementar stock (retirar)'),
    ]

    tipo_ajuste = forms.ChoiceField(
        choices=TIPO_AJUSTE_CHOICES,
        required=True,
        label='Tipo de Ajuste',
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_tipo_ajuste'})
    )

    cantidad = forms.IntegerField(
        required=True,
        min_value=0,
        label='Cantidad',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese la cantidad',
            'min': '0',
            'id': 'id_cantidad',
            'onkeydown': r"if(['Backspace','Delete','ArrowLeft','ArrowRight','Tab','Home','End'].includes(event.key)) return true; return !/[eE+\-]/.test(event.key)",
        })
    )

    motivo = forms.CharField(
        required=True,
        label='Motivo del Ajuste',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Ej: Inventario físico, producto dañado, corrección de error...',
            'maxlength': '500'
        }),
        help_text='Explique la razón del ajuste de inventario (máximo 500 caracteres)'
    )

    def __init__(self, *args, producto=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.producto = producto
        if producto:
            self.fields['cantidad'].help_text = f'Stock actual: {producto.cantidades} unidades'

    def clean_tipo_ajuste(self):
        tipo_ajuste = self.cleaned_data.get('tipo_ajuste')
        if not tipo_ajuste:
            raise forms.ValidationError("Debe seleccionar un tipo de ajuste")
        return tipo_ajuste

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is not None:
            validate_cantidad_entera(str(cantidad))
        return cantidad

    def clean(self):
        cleaned_data = super().clean()
        tipo_ajuste = cleaned_data.get('tipo_ajuste')
        cantidad = cleaned_data.get('cantidad')
        if tipo_ajuste and cantidad is not None:
            if tipo_ajuste == 'establecer':
                if cantidad < 0:
                    raise forms.ValidationError("La cantidad no puede ser negativa")
            elif tipo_ajuste == 'incrementar':
                if cantidad <= 0:
                    raise forms.ValidationError("El incremento debe ser mayor a 0")
            elif tipo_ajuste == 'decrementar':
                if cantidad <= 0:
                    raise forms.ValidationError("El decremento debe ser mayor a 0")
                if self.producto and cantidad > self.producto.cantidades:
                    raise forms.ValidationError(
                        f"No se puede decrementar {cantidad} unidades. "
                        f"Stock actual: {self.producto.cantidades} unidades"
                    )
        return cleaned_data



