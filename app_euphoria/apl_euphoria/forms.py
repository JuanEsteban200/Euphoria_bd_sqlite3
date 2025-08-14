
from django import forms
<<<<<<< HEAD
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
=======
from django.urls import reverse_lazy
from apl_euphoria.models import *
from django.utils import timezone
from dal import autocomplete
from django.urls import reverse_lazy
from django.core.exceptions import ValidationError
from apl_euphoria.models import Cliente,CategoriaProducto, MarcaCosmetico, Producto, Promocion,Pedido,DetallePedido,Venta
from django.utils import timezone
from django.forms import ModelForm, TextInput, NumberInput, Textarea
from decimal import Decimal, InvalidOperation
from django.core.validators import validate_email
from datetime import date
from decimal import Decimal
from django_select2.forms import Select2Widget

# Formulario para crear o editar un vendedor
class VendedorForm(forms.ModelForm):
    class Meta:
        model = Vendedor
        fields = ['nombre', 'telefono', 'correo', 'direccion']
        widgets = {
            'nombre': forms.TextInput(attrs={  'placeholder':'Nombre del vendedor'}),
            'telefono': forms.TextInput(attrs={ 'placeholder':'Telefono del vendedor'}),
            'correo': forms.EmailInput(attrs={ 'placeholder':'Correo del vendedor'}),
            'direccion': forms.TextInput(attrs={ 'placeholder':'Direccion vendedor'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and not telefono.isdigit():
            raise forms.ValidationError("El campo Teléfono debe contener solo números.")
        return telefono

    def clean_correo(self):
        correo = self.cleaned_data.get('correo')
        if not correo:
            raise forms.ValidationError("El campo Correo es obligatorio.")
        return correo
from django import forms
from dal import autocomplete
from django.urls import reverse_lazy
from django.core.exceptions import ValidationError
from django.forms import (
    
    TextInput,
    NumberInput,
    EmailInput,
    Select,
    DateInput,
    Textarea,
    CheckboxInput )
from django.urls import reverse_lazy
from django.core.validators import validate_email

class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nombre', 'correo', 'numero_telefono']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Nombre del cliente'}),
            'correo': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Correo electrónico'}),
            'numero_telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Número de teléfono'}),
        }

    def clean_numero_telefono(self):
        numero_telefono = self.cleaned_data.get('numero_telefono')
        if numero_telefono and not numero_telefono.isdigit():
            raise forms.ValidationError("El campo Teléfono debe contener solo números.")
        return numero_telefono
    
    def clean_correo(self):
        correo = self.cleaned_data.get('correo')
        if not correo:
            raise forms.ValidationError("El campo Correo es obligatorio.")
        return correo
    
#  Formulario para crear o editar una categoría de producto
class CategoriaProductoForm(forms.ModelForm):
    class Meta:
        model = CategoriaProducto
        fields = '__all__'
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre de la categoría'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Descripción de la categoría'})
        }
    
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre
    # validacion para que no se pueda crear una categoria con el mismo nombre
    def clean_nombre(self):
       
        nombre_categoria = self.cleaned_data['nombre'].strip()
        
        # Ignora la validación si se está editando la misma instancia
        try:
            categoria_existente = CategoriaProducto.objects.get(nombre__iexact=nombre_categoria)
            if self.instance and self.instance.pk == categoria_existente.pk:
                pass # Es la misma instancia, no hay conflicto
            else:
                # El nombre ya existe para otra categoría
                raise ValidationError(f'Ya existe una categoría con el nombre "{nombre_categoria}".')
        except CategoriaProducto.DoesNotExist:
            # Si no existe, todo está bien
            pass
        
        return nombre_categoria

    
# formulario de marca  para crear o editar una marca de cosmético
class MarcaCosmeticoForm(forms.ModelForm):
    class Meta:
        model = MarcaCosmetico
        fields = '__all__'
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre de la marca'}),
            'detalles': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Detalles de la marca'}),
            'cantidades': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Cantidad de productos'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre

    
    def clean_cantidades(self):
        cantidades = self.cleaned_data.get('cantidades')

        if cantidades is not None and cantidades <= 0:
            raise forms.ValidationError("El stock no puede ser menor o igual a 0.")
        return cantidades
    
    # validacion para evitar creacion de marca con el mismo nombre
    def clean_nombre(self):
       
        nombre_marca = self.cleaned_data['nombre'].strip()
        
        # Ignora la validación si se está editando la misma instancia
        try:
            marca_existente = MarcaCosmetico.objects.get(nombre__iexact=nombre_marca)
            if self.instance and self.instance.pk == marca_existente.pk:
                pass # Es la misma instancia, no hay conflicto
            else:
                # El nombre ya existe para otra marca
                raise ValidationError(f'Ya existe una marca con el nombre "{nombre_marca}".')
        except MarcaCosmetico.DoesNotExist:
            # Si no existe, todo está bien
            pass
        
        return nombre_marca
    
    
# Formulario para crear o editar un producto  
class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ['nombre', 'precio', 'stock', 'categoria', 'marca']
        
        widgets = {
           
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del producto'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Precio del producto'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Stock del producto'}),
            'categoria': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:categoria-autocomplete'), 
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona una categoria',
                    'data-minimum-input-length': 0,
                }
            ),
             'marca': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:marca-autocomplete'), # Asegúrate que 'apl_euphoria' es tu app_name
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona una marca',
                    'data-minimum-input-length': 0,
                }
            ),
        
        }
     # validacion del nombre   
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre
    # validacion para que el precio sea mayor a 100
    def clean_precio(self):
       
        precio = self.cleaned_data.get('precio')

        if precio is not None and precio < 100:
            raise forms.ValidationError("El precio no puede ser menor de 100.")
        return precio
    # validacion para que el stock no sea menor a 0
    def clean_stock(self):
        stock = self.cleaned_data.get('stock')

        if stock is not None and stock <= 0:
            raise forms.ValidationError("El stock no puede ser menor o igual a 0.")
        return stock
     # validacion para que no se pueda crear un producto con el mismo nombre
    def clean_nombre(self):
       
        nombre_producto = self.cleaned_data['nombre'].strip()
        
        # Ignora la validación si se está editando la misma instancia
        try:
            producto_existente = Producto.objects.get(nombre__iexact=nombre_producto)
            if self.instance and self.instance.pk == producto_existente.pk:
                pass # Es la misma instancia, no hay conflicto
            else:
                # El nombre ya existe para otro producto
                raise ValidationError(f'Ya existe un producto con el nombre "{nombre_producto}".')
        except Producto.DoesNotExist:
            # Si no existe, todo está bien
            pass
        
        return nombre_producto
    
# Formulario para crear o editar una promoción
class PromocionForm(forms.ModelForm):
    class Meta:
        model = Promocion
        # Ajuste del campo fecha para que sea un campo de fecha
        fecha = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
        fields = '__all__'
        widgets = {
           
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Descripción de la promoción'}),
            'fecha_inicio': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'descuento': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Descuento en porcentaje'}),
            'producto': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:producto-autocomplete'), # Asegúrate que 'apl_euphoria' es tu app_name
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un producto',
                    'data-minimum-input-length': 0,
                }
            ),
            'requisitos': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Requisitos de la promoción'}),
        }
    # validacion para que no se pueda rellenar el formulario con una fecha anterior    
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre
    def clean_fecha_inicio(self):
        
        fecha_inicio = self.cleaned_data.get('fecha_inicio')
        if fecha_inicio and fecha_inicio < date.today():
            raise forms.ValidationError("La fecha de inicio no puede ser anterior a la fecha actual.")
        return fecha_inicio

    def clean(self):
        
        cleaned_data = super().clean() # Llama al clean original de ModelForm
        fecha_inicio = cleaned_data.get('fecha_inicio')
        fecha_fin = cleaned_data.get('fecha_fin')

        # Solo valida si ambas fechas están presentes y son válidas hasta ahora
        if fecha_inicio and fecha_fin:
            if fecha_fin < fecha_inicio:
               
                self.add_error('fecha_fin', "La fecha de fin no puede ser anterior a la fecha de inicio.")
               

        return cleaned_data
    
class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ['id_cliente', 'fecha', 'estado', 'metodo_pago', 'observaciones']
        widgets = {
            'id_cliente': forms.Select(attrs={'class': 'form-control'}),
            'fecha': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'metodo_pago': forms.Select(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'estado': forms.Select(attrs={'class': 'form-control'}),
        }

    def clean_fecha(self):
        fecha = self.cleaned_data.get('fecha')
        if not fecha:
            raise forms.ValidationError("El campo Fecha es obligatorio.")
        today = timezone.localdate()
        if fecha < today:
            raise forms.ValidationError("No puedes registrar un pedido en una fecha pasada.")
        # Nueva validación: Máximo 60 días hacia el futuro
        if fecha > today + timezone.timedelta(days=60):
            raise forms.ValidationError("No puedes registrar un pedido a más de 60 días en el futuro.")
        return fecha

    def clean_id_cliente(self):
        id_cliente = self.cleaned_data.get('id_cliente')
        if not id_cliente:
            raise forms.ValidationError("El campo Id Cliente es obligatorio.")
        # Validación: Asegura que el cliente exista (asumiendo que id_cliente es un ForeignKey)
        if not id_cliente.pk:  # Verifica si el objeto es válido
            raise forms.ValidationError("El cliente seleccionado no es válido.")
        return id_cliente

    def clean_estado(self):
        estado = self.cleaned_data.get('estado')
        if not estado:
            raise forms.ValidationError("El campo Estado es obligatorio.")
        # Validación: Asegura que el estado sea uno de los valores permitidos
        if estado not in dict(Pedido.ESTADO_CHOICES).keys():
            raise forms.ValidationError("Estado no válido. Debe ser Pendiente, En proceso, Completado o Cancelado.")
        return estado

    def clean_metodo_pago(self):
        metodo_pago = self.cleaned_data.get('metodo_pago')
        if not metodo_pago:
            raise forms.ValidationError("El campo Método de pago es obligatorio.")
        # Validación: Asegura que el método de pago sea uno de los valores permitidos
        if metodo_pago not in dict(Pedido.METODO_PAGO_CHOICES).keys():
            raise forms.ValidationError("Método de pago no válido. Debe ser Efectivo, Tarjeta de crédito o Transferencia.")
        return metodo_pago

    def clean_observaciones(self):
        observaciones = self.cleaned_data.get('observaciones')
        if observaciones:
            # Validación: Límite de 500 caracteres para observaciones
            if len(observaciones) > 500:
                raise forms.ValidationError("Las observaciones no pueden exceder los 500 caracteres.")
            # Validación: Solo permite texto alfanumérico y algunos caracteres especiales comunes
            if not all(char.isalnum() or char in ' ,.-!?()' for char in observaciones):
                raise forms.ValidationError("Las observaciones solo pueden contener letras, números y caracteres básicos como ,.-!?().")
        return observaciones

    def clean(self):
        cleaned_data = super().clean()
        cliente = cleaned_data.get("id_cliente")
        fecha = cleaned_data.get("fecha")
        if cliente and fecha:
            if Pedido.objects.filter(id_cliente=cliente, fecha=fecha).exists():
                raise forms.ValidationError("Ya existe un pedido para este cliente en esta fecha.")
        return cleaned_data

    def save(self, *args, **kwargs):
        pedido = super().save(commit=False)
        pedido.activo = (pedido.estado == 'C')  # 'C' (Completado) como Activo
        pedido.save()
        return pedido
class DetallePedidoForm(forms.ModelForm):
    class Meta:
        model = DetallePedido
        fields = ['id_pedido', 'id_producto', 'cantidad', 'precio_unitario', 'fecha_entrega']
        widgets = {
            'id_pedido': Select2Widget(attrs={'class': 'form-control'}),
            'id_producto': Select2Widget(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'step': '1'
            }),
            'precio_unitario': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '100',  # Incremento de 100 en 100
                'min': '100',   # Mínimo de 100
                'oninput': "let value = parseFloat(this.value); if (value < 100 || value % 100 !== 0) this.value = Math.max(100, Math.floor(value / 100) * 100 || 100);"  # Forzar múltiplos de 100
            }),
            'fecha_entrega': forms.DateInput(attrs={
                'class': 'form-control date-input',
                'type': 'date',
                'min': timezone.now().date().strftime('%Y-%m-%d')
            }),
        }
        labels = {
            'precio_unitario': 'Precio Unitario (Mínimo $100)'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fecha_entrega'].widget.attrs['min'] = timezone.now().date().strftime('%Y-%m-%d')
        if self.instance and self.instance.pk:  # Si es una instancia existente (edición)
            self.fields['fecha_entrega'].initial = self.instance.fecha_entrega  # Poblar con el valor existente

    def clean_id_pedido(self):
        id_pedido = self.cleaned_data.get('id_pedido')
        if not id_pedido:
            raise ValidationError("El campo Id Pedido es obligatorio.")
        return id_pedido

    def clean_id_producto(self):
        id_producto = self.cleaned_data.get('id_producto')
        if not id_producto:
            raise ValidationError("El campo Id Producto es obligatorio.")
        return id_producto

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is None or cantidad <= 0:
            raise ValidationError("La cantidad debe ser mayor que 0.")
        if 'id_producto' in self.cleaned_data and self.cleaned_data['id_producto']:
            if cantidad > self.cleaned_data['id_producto'].stock:
                raise ValidationError(f"La cantidad no puede exceder el stock disponible ({self.cleaned_data['id_producto'].stock}).")
        return cantidad

    def clean_precio_unitario(self):
        precio = self.cleaned_data.get('precio_unitario')
        if precio is None:
            raise ValidationError("El precio unitario es obligatorio.")
        
        # Convertir a Decimal para precisión
        try:
            precio = Decimal(str(precio))  # Asegura que se convierta correctamente
        except (InvalidOperation, ValueError):
            raise ValidationError("Ingrese un número válido para el precio.")

        # Validar que sea al menos 100 y múltiplo de 100
        if precio < 100:
            raise ValidationError("El precio unitario debe ser de al menos 100.")
        if precio % 100 != 0:
            raise ValidationError("El precio unitario debe ser un múltiplo de 100 (ej. 100, 200, 300, etc.).")

        return precio

    def clean_fecha_entrega(self):
        fecha_entrega = self.cleaned_data.get('fecha_entrega')
        if not fecha_entrega:
            raise ValidationError("La fecha de entrega es obligatoria.")
        
        today = timezone.localdate()
        if fecha_entrega < today:
            raise ValidationError(
                "La fecha de entrega no puede ser anterior a hoy (%s)." % today.strftime('%d/%m/%Y')
            )
        if fecha_entrega > today + timezone.timedelta(days=60):
            raise ValidationError("La fecha de entrega no puede ser mayor a 60 días desde hoy.")
        return fecha_entrega

    def clean(self):
        cleaned_data = super().clean()
        id_pedido = cleaned_data.get('id_pedido')
        id_producto = cleaned_data.get('id_producto')
        if id_pedido and id_producto:
            if DetallePedido.objects.filter(id_pedido=id_pedido, id_producto=id_producto).exclude(id_detalle=self.instance.id_detalle if self.instance.pk else None).exists():
                raise ValidationError("Este producto ya está asociado a este pedido.")

        cantidad = cleaned_data.get('cantidad')
        precio_unitario = cleaned_data.get('precio_unitario')
        if cantidad and precio_unitario and (cantidad * precio_unitario <= 0):
            raise ValidationError("El subtotal debe ser mayor que 0.")

        return cleaned_data
class VentaForm(forms.ModelForm):
    class Meta:
        model = Venta
        fields = [
            'id_vendedor', 'id_cliente', 'id_factura', 'metodo_pago', 'fecha',
            'cantidad', 'precio_unitario', 'id_administrador', 'id_pedido', 'id_producto', 'total', 'detalles'
        ]
        widgets = {
            'id_vendedor': forms.Select(attrs={'class': 'form-control'}),
            'id_cliente': forms.Select(attrs={'class': 'form-control'}),
            'id_factura': forms.ModelChoiceField(queryset=Factura.objects.all(), empty_label="Seleccione una factura"),
            'metodo_pago': forms.Select(choices=MetodoPago.choices, attrs={'class': 'form-control'}),
            'fecha': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '100', 'min': '0'}),
            'id_administrador': forms.Select(attrs={'class': 'form-control'}),
            'id_pedido': forms.Select(attrs={'class': 'form-control'}),
            'id_producto': forms.Select(attrs={'class': 'form-control'}),
            'total': forms.NumberInput(attrs={'class': 'form-control', 'step': '100', 'readonly': 'readonly'}),
            'detalles': forms.Textarea(attrs={'class': 'form-control', 'rows': '2'}),
        }
        widgets['id_factura'] = forms.Select(attrs={'class': 'form-control'})

    def clean_fecha(self):
        fecha = self.cleaned_data.get('fecha')
        if not fecha:
            raise forms.ValidationError("La fecha es obligatoria.")
        hoy = timezone.localtime(timezone.now()).date()
        if fecha < hoy:
            raise forms.ValidationError("La fecha de la venta no puede ser en el pasado.")
        return fecha

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is None or cantidad <= 0:
            raise forms.ValidationError("La cantidad debe ser mayor que 0.")
        return cantidad

    def clean_precio_unitario(self):
        precio_unitario = self.cleaned_data.get('precio_unitario')
        if precio_unitario is not None and precio_unitario < 0:
            raise forms.ValidationError("El precio unitario no puede ser negativo.")
        return precio_unitario

    def clean(self):
        cleaned_data = super().clean()
        cantidad = cleaned_data.get('cantidad')
        precio_unitario = cleaned_data.get('precio_unitario')
        total = cleaned_data.get('total')

        if cantidad and precio_unitario:
            expected_total = cantidad * precio_unitario
            # Redondear al múltiplo de 100 más cercano
            rounded_total = Decimal(str(round(expected_total / 100) * 100))
            if total != rounded_total:
                self.instance.total = rounded_total  # Actualizar total automáticamente
                cleaned_data['total'] = rounded_total

        if total is not None:
            if total <= 0:
                self.add_error('total', "El total debe ser mayor que 0.")

        return cleaned_data


# Formulario básico para Factura (ajusta según necesites)
class FacturaForm(forms.ModelForm):
    class Meta:
        model = Factura
        fields = ['producto', 'fecha', 'cliente', 'correo', 'descripcion', 'metodo_pago', 'cantidad', 'precio_unitario', 'total']
        widgets = {
            'producto': forms.Select(attrs={'class': 'form-control'}),
            'fecha': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'cliente': forms.Select(attrs={'class': 'form-control'}),
            'correo': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': '2'}),
            'metodo_pago': forms.Select(choices=MetodoPago.choices, attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'total': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def clean_fecha(self):
        fecha = self.cleaned_data.get('fecha')
        if not fecha:
            raise forms.ValidationError("La fecha es obligatoria.")
        hoy = timezone.localtime(timezone.now()).date()
        if fecha < hoy:
            raise forms.ValidationError("La fecha de la factura no puede ser en el pasado.")
        return fecha

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is None or cantidad <= 0:
            raise forms.ValidationError("La cantidad debe ser mayor que 0.")
        return cantidad

    def clean_total(self):
        total = self.cleaned_data.get('total')
        cantidad = self.cleaned_data.get('cantidad')
        precio_unitario = self.cleaned_data.get('precio_unitario')
        if total is not None and cantidad and precio_unitario:
            expected_total = cantidad * precio_unitario
            if total != expected_total:
                self.add_error('total', f"El total debe ser {expected_total} (cantidad * precio unitario).")
        if total is not None and total <= 0:
            raise forms.ValidationError("El total debe ser mayor que 0.")
        return total
# -------------------------------
# Formulario de Pago
# -------------------------------

class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['id_pago', 'cliente','metodo_pago','monto','fecha_pago','confirmacion_pago']
        widgets = {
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
        }

    def _init_(self, *args, **kwargs):
        super(PagoForm, self)._init_(*args, **kwargs)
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
    def _init_(self, *args, **kwargs):
        super()._init_(*args, **kwargs)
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
        fields = ['id_factura', 'producto', 'fecha','cliente','correo','descripcion','metodo_pago',     'cantidad','precio_unitario','total']
        widgets = {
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






from apl_euphoria.models import Proveedor
class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ['nombre', 'direccion', 'telefono', 'correo']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del proveedor'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dirección del proveedor'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Teléfono del proveedor'}),
            'correo': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Correo del proveedor'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and not telefono.isdigit():
            raise forms.ValidationError("El campo Teléfono debe contener solo números.")
        return telefono

    def clean_correo(self):
        correo = self.cleaned_data.get('correo')
        if not correo:
            raise forms.ValidationError("El campo Correo es obligatorio.")
        return correo

class AdministradorForm(forms.ModelForm):
    class Meta:
        model = Administrador
        fields = ['nombre', 'correo', 'telefono']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del administrador'}),
            'correo': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Correo del administrador'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Teléfono del administrador'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre

    def clean_correo(self):
        correo = self.cleaned_data.get('correo')
        if not correo:
            raise forms.ValidationError("El campo Correo es obligatorio.")
        return correo
    
    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and not telefono.isdigit():
            raise forms.ValidationError("El campo Teléfono debe contener solo números.")
        return telefono
    
class PqrForm(forms.ModelForm):
    class Meta:
        model = Pqr
        fields = ['id_pqr','id_cliente', 'direccion_cliente', 'telefono_cliente', 'descripcion', 'id_administrador']
        widgets = {
            'id_pqr': forms.TextInput(attrs={'class': 'form-control', 'readonly': True}),
            'id_cliente': forms.Select(attrs={'class': 'form-control'}),
            'direccion_cliente': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dirección del cliente'}),
            'telefono_cliente': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Teléfono del cliente'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Descripción de la PQRS'}),
            'id_administrador': forms.Select(attrs={'class': 'form-control'}),
        }

    def clean_telefono_cliente(self):
        telefono = self.cleaned_data.get('telefono_cliente')
        if telefono and not telefono.isdigit():
            raise forms.ValidationError("El teléfono debe contener solo números.")
        return telefono

    def clean_descripcion(self):
        descripcion = self.cleaned_data.get('descripcion')
        if not descripcion:
            raise forms.ValidationError("La descripción es obligatoria.")
        return descripcion

    def clean(self):
        cleaned_data = super().clean()
        return cleaned_data
    
class CompraForm(forms.ModelForm):
    class Meta:
        model = Compra
        fields = ['id_proveedor', 'id_producto','cantidad', 'precio_unitario', 'fecha_compra', 'id_administrador']
        widgets = {
            'id_proveedor': forms.Select(attrs={'class': 'form-control'}),
            'id_producto': forms.Select(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control'}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'fecha_compra': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'id_administrador': forms.Select(attrs={'class': 'form-control'}),
        }

    def clean_fecha_compra(self):
        fecha = self.cleaned_data.get('fecha_compra')

        if not fecha:
            raise forms.ValidationError("El campo fecha de compra es obligatorio.")

        today = timezone.localdate()
        if fecha < today:
            raise forms.ValidationError("No puedes registrar una compra en una fecha pasada.")

        return fecha

    def clean(self):
        cleaned_data = super().clean()
        proveedor = cleaned_data.get('id_proveedor')
        producto = cleaned_data.get('id_producto')
        fecha = cleaned_data.get('fecha_compra')

        if proveedor and producto and fecha:
            if Compra.objects.filter(id_proveedor=proveedor, id_producto=producto, fecha_compra=fecha).exists():
                raise forms.ValidationError("Ya existe una compra registrada con este proveedor, producto y fecha.")

        return cleaned_data





    
>>>>>>> uni
