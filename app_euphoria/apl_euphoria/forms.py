from django import forms
from apl_euphoria.models import Cliente, CategoriaProducto, MarcaCosmetico, Producto, Pedido, Venta, Vendedor, Administrador, DetallePedido
from django.utils import timezone
from decimal import Decimal
from django.core.exceptions import ValidationError
class ClienteForm(forms.Form):
    nombre = forms.CharField(label='Nombre', max_length=100, required=True)
    apellido = forms.CharField(label='Apellido', max_length=100, required=True)
    email = forms.EmailField(label='Email', required=True)
    telefono = forms.CharField(label='Teléfono', max_length=15, required=False)
   

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if not email:
            raise forms.ValidationError("El campo Email es obligatorio.")
        return email
    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and not telefono.isdigit():
            raise forms.ValidationError("El campo Teléfono debe contener solo números.")
        return telefono
    def save(self):
        cliente = Cliente(
            nombre=self.cleaned_data['nombre'],
            apellido=self.cleaned_data['apellido'],
            email=self.cleaned_data['email'],
            telefono=self.cleaned_data.get('telefono', ''),
            direccion=self.cleaned_data.get('direccion', '')
        )
        cliente.save()
        return cliente
    
#  Formulario para crear o editar una categoría de producto
class CategoriaProductoForm(forms.ModelForm):
    class Meta:
        model = CategoriaProducto
        fields = ['nombre', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
    
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre
    
# forms de marca  
class MarcaCosmeticoForm(forms.ModelForm):
    class Meta:
        model = MarcaCosmetico
        fields = ['nombre', 'detalles', 'precio', 'cantidades']  # quitar 'descripcion'
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'detalles': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'precio': forms.NumberInput(attrs={'class': 'form-control'}),
            'cantidades': forms.NumberInput(attrs={'class': 'form-control'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre

    
# Formulario para crear o editar un producto  
class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ['nombre', 'precio', 'stock', 'categoria', 'marca']  

        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control'}),
            'id_categoria': forms.Select(attrs={'class': 'form-control'}),
            'id_marca': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ['id_cliente', 'fecha']
        widgets = {
            'id_cliente': forms.Select(attrs={'class': 'form-control'}),
            
            'fecha': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def clean_fecha(self):
        fecha = self.cleaned_data.get('fecha')

        if not fecha:
            raise forms.ValidationError("El campo Fecha es obligatorio.")

       
        today = timezone.localdate()  
        if fecha < today:
            raise forms.ValidationError("No puedes registrar un pedido en una fecha pasada.")

        return fecha

    def clean(self):
        cleaned_data = super().clean()
        cliente = cleaned_data.get("id_cliente")
        fecha = cleaned_data.get("fecha")

      
        if cliente and fecha:
            if Pedido.objects.filter(id_cliente=cliente, fecha=fecha).exists():
                raise forms.ValidationError("Ya existe un pedido para este cliente en esta fecha.")

        return cleaned_data
class VentaForm(forms.ModelForm):
    class Meta:
        model = Venta
        fields = [
            'id_vendedor',  'total', 'subtotal', 'fecha',
            'cantidad', 'id_administrador', 'id_pedido', 'id_producto', 'detalles'
        ]
        widgets = {
            'id_vendedor': forms.Select(attrs={'class': 'form-control'}),
            'total': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'subtotal': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
           
            'fecha': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'id_administrador': forms.Select(attrs={'class': 'form-control'}),
            'id_pedido': forms.Select(attrs={'class': 'form-control'}),
            'id_producto': forms.Select(attrs={'class': 'form-control'}),
            'detalles': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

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

    def clean(self):
        cleaned_data = super().clean()
        subtotal = cleaned_data.get('subtotal')
        total = cleaned_data.get('total')
        cantidad = cleaned_data.get('cantidad')
        producto = cleaned_data.get('id_producto')

        
        if subtotal is not None and subtotal <= 0:
            self.add_error('subtotal', "El subtotal debe ser mayor que 0.")
        if total is not None and total <= 0:
            self.add_error('total', "El total debe ser mayor que 0.")

       
        if total is not None and subtotal is not None and total < subtotal:
            self.add_error('total', "El total no puede ser menor que el subtotal.")

      
        if producto and cantidad:
            if producto.stock < cantidad:
                self.add_error('cantidad', f"No hay suficiente stock. Stock disponible: {producto.stock}.")

        
        if subtotal and cantidad and total:
            esperado = subtotal * Decimal(cantidad)
            if total != esperado:
                self.add_error('total', f"El total debería ser {esperado} según el subtotal y cantidad.")

        return cleaned_data
class DetallePedidoForm(forms.ModelForm):
    class Meta:
        model = DetallePedido
        fields = ['id_pedido', 'id_producto', 'cantidad', 'precio_unitario']
        widgets = {
            'id_pedido': forms.Select(attrs={'class': 'form-control'}),
            'id_producto': forms.Select(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control', 'min': '0.01'}),
        }

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is None or cantidad <= 0:
            raise ValidationError("La cantidad debe ser mayor que 0.")
        return cantidad

    def clean_precio_unitario(self):
        precio = self.cleaned_data.get('precio_unitario')
        if precio is None or precio <= 0:
            raise ValidationError("El precio unitario debe ser mayor que 0.")
        return precio

    def clean(self):
        cleaned_data = super().clean()
        pedido = cleaned_data.get("id_pedido")
        producto = cleaned_data.get("id_producto")
        cantidad = cleaned_data.get("cantidad")

        # Evitar duplicados en el mismo pedido
        if pedido and producto:
            if DetallePedido.objects.filter(id_pedido=pedido, id_producto=producto).exists():
                raise ValidationError("Este producto ya está en el pedido.")

        # Validar stock disponible
        if producto and cantidad:
            if cantidad > producto.stock:
                raise ValidationError(f"No hay suficiente stock. Solo hay {producto.stock} unidades disponibles.")

        return cleaned_data
    
class DetallePedidoForm(forms.ModelForm):
    class Meta:
        model = DetallePedido
        fields = ['id_pedido', 'id_producto', 'cantidad', 'precio_unitario']
        widgets = {
            'id_pedido': forms.Select(attrs={'class': 'form-control'}),
            'id_producto': forms.Select(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
        }

    
    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is None or cantidad <= 0:
            raise ValidationError("La cantidad debe ser mayor que 0.")
        return cantidad

    
    def clean_precio_unitario(self):
        precio = self.cleaned_data.get('precio_unitario')
        if precio is None or precio <= 0:
            raise ValidationError("El precio unitario debe ser mayor que 0.")
        return precio

    
    def clean(self):
        cleaned_data = super().clean()
        pedido = cleaned_data.get("id_pedido")
        producto = cleaned_data.get("id_producto")
        cantidad = cleaned_data.get("cantidad")
        precio_unitario = cleaned_data.get("precio_unitario")

        
        if pedido and producto:
            if DetallePedido.objects.filter(id_pedido=pedido, id_producto=producto).exists():
                raise ValidationError("Este producto ya está en el pedido.")

        
        if producto and cantidad:
            if cantidad > producto.stock:
                raise ValidationError(f"No hay suficiente stock. Solo hay {producto.stock} unidades disponibles.")

      
        if precio_unitario and cantidad:
            if precio_unitario * Decimal(cantidad) <= 0:
                raise ValidationError("El total del detalle debe ser mayor que 0.")

        return cleaned_data