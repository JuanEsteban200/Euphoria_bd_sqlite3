from django import forms
from dal import autocomplete
from django.urls import reverse_lazy
from django.core.exceptions import ValidationError
from apl_euphoria.models import Cliente,CategoriaProducto, MarcaCosmetico, Producto, Promocion,Pedido
from django.utils import timezone
from decimal import Decimal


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
    
# formulario de marca  para crear o editar una marca de cosmético
class MarcaCosmeticoForm(forms.ModelForm):
    class Meta:
        model = MarcaCosmetico
        fields = '__all__'
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre de la marca'}),
            'detalles': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Detalles de la marca'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Precio de la marca'}),
            'cantidades': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Cantidad de productos'}),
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
        fields = '__all__'
        
        widgets = {
           
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del producto'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Precio del producto'}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Stock del producto'}),
            'categoria': forms.Select(attrs={'class': 'form-control', 'placeholder': 'Categoría del producto'}),
            'marca': forms.Select(attrs={'class': 'form-control', 'placeholder': 'Marca del producto'})
        }
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre
    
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
           
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'fecha_inicio': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'descuento': forms.NumberInput(attrs={'class': 'form-control'}),
            'producto': forms.Select(attrs={'class': 'form-control'}),
            'requisitos': forms.TextInput(attrs={'class': 'form-control'}),
            'rendimiento': forms.TextInput(attrs={'class': 'form-control'}),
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
    
    






    
