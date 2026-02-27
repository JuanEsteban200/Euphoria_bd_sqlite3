import re
from django import forms
from django.urls import reverse_lazy
from django.utils.crypto import get_random_string

from apl_euphoria.models import *
from django.utils import timezone
from dal import autocomplete
from django.core.exceptions import ValidationError
from apl_euphoria.models import Cliente, CategoriaProducto, MarcaCosmetico, Producto, Promocion, Pedido, DetallePedido, \
    Venta
from django.utils import timezone
from django.forms import ModelForm, TextInput, NumberInput, NumberInput, EmailInput, Select, DateInput, Textarea, \
    CheckboxInput
from decimal import Decimal, InvalidOperation
from django.core.validators import validate_email
from datetime import date
from decimal import Decimal
from django_select2.forms import Select2Widget
from django.forms import inlineformset_factory
import random
import string
# Importar validadores personalizados para imágenes
from apl_euphoria.validators import validate_image_file, validate_image_size, validate_image_dimensions
from django.contrib.auth.models import User
from apl_euphoria.models import Pedido


# Formulario para crear o editar un vendedor
class VendedorForm(forms.ModelForm):
    # Campos de usuario para gestionar el User asociado (igual que ClienteForm)
    username = forms.CharField(label="Nombre de usuario", required=True)
    email = forms.EmailField(label="Correo electrónico", required=True)
    password = forms.CharField(
        widget=forms.PasswordInput,
        label="Contraseña",
        required=False
    )

    class Meta:
        model = Vendedor
        fields = ['nombre_completo', 'tipo_documento', 'numero_documento', 'telefono', 'direccion', 'estado']
        widgets = {
            'nombre_completo': forms.TextInput(attrs={'placeholder': 'Nombre del vendedor', 'required': False}),
            'tipo_documento': forms.Select(attrs={'class': 'form-control'}),
            'numero_documento': forms.TextInput(attrs={'placeholder': 'Número de documento'}),
            'telefono': forms.TextInput(attrs={'placeholder': 'Telefono del vendedor'}),
            'direccion': forms.TextInput(attrs={'placeholder': 'Direccion vendedor'}),
            'estado': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Si estamos editando un vendedor existente, rellenamos los campos del user
        if self.instance and getattr(self.instance, 'pk', None):
            try:
                user = self.instance.user
                self.fields['username'].initial = user.username
                self.fields['email'].initial = user.email
            except Exception:
                pass

    def clean_numero_documento(self):
        numero = self.cleaned_data.get('numero_documento')
        if not numero:
            raise forms.ValidationError("El campo Número de documento es obligatorio.")
        return numero

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and not telefono.isdigit():
            raise forms.ValidationError("El campo Teléfono debe contener solo números.")
        return telefono

    def clean_username(self):
        username = self.cleaned_data.get('username')
        # Si estamos editando y es el mismo usuario, permitirlo
        vendedor = getattr(self.instance, 'user', None)
        if vendedor and vendedor.username == username:
            return username

        if User.objects.filter(username=username).exists():
            raise forms.ValidationError(
                f"El nombre de usuario '{username}' ya está en uso."
            )
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if not email:
            raise forms.ValidationError("Debes ingresar un correo electrónico.")

        if self.instance.pk and self.instance.user and self.instance.user.email == email:
            return email
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este correo electrónico ya está registrado.")
        return email

    def save(self, commit=True):
        from customlogin.models import UserRole
        from django.db import transaction

        vendedor = super().save(commit=False)

        # Datos del formulario
        username = self.cleaned_data['username']
        email = self.cleaned_data['email']
        password = self.cleaned_data.get('password') or get_random_string(10)

        # Si el vendedor ya tiene un usuario → editar
        if getattr(vendedor, 'user_id', None):
            user = vendedor.user
            user.username = username
            user.email = email
            if password:
                user.set_password(password)
            user.save()

            # Asegurar que tiene rol VENDEDOR usando update_or_create (FUERZA el rol correcto)
            user_role, created = UserRole.objects.update_or_create(
                user=user,
                defaults={'role': 'VENDEDOR'}
            )
        else:
            # Crear nuevo usuario → VALIDAR QUE EL USERNAME NO EXISTA
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError(
                    f"¡Error! El nombre de usuario '{username}' ya está registrado. "
                    "Prueba con otro o usa tu correo como nombre de usuario."
                )

            # Usar transacción atómica para garantizar consistencia
            with transaction.atomic():
                # Crear usuario
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )
                vendedor.user = user

                # Asignar rol VENDEDOR FORZOSAMENTE (sobrescribe cualquier rol asignado por el signal)
                # IMPORTANTE: El signal puede haber creado un UserRole con rol CLIENTE
                # Por eso usamos update_or_create que SIEMPRE actualiza el rol a VENDEDOR
                user_role, created = UserRole.objects.update_or_create(
                    user=user,
                    defaults={'role': 'VENDEDOR'}
                )
                # update_or_create garantiza que el rol sea VENDEDOR sin importar qué existía antes

        if commit:
            vendedor.save()

        return vendedor


# Si no existe un AdministradorForm, lo definimos con la misma lógica
class AdministradorForm(forms.ModelForm):
    username = forms.CharField(label="Nombre de usuario", )
    email = forms.EmailField(label="Correo electrónico")
    password = forms.CharField(
        widget=forms.PasswordInput,
        label="Contraseña",
        required=False  # no obligamos a cambiarla al editar
    )

    class Meta:
        model = Administrador
        fields = ['nombre', 'tipo_documento', 'numero_documento', 'direccion', 'telefono']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del administrador'}),
            'tipo_documento': forms.Select(attrs={'class': 'form-control'}),
            'numero_documento': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Número de documento del administrador'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dirección del administrador'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Teléfono del administrador'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.user:
            user = self.instance.user
            self.fields['username'].initial = user.username
            self.fields['email'].initial = user.email

    def delete(self, *args, **kwargs):
        user = self.user
        super().delete(*args, **kwargs)
        user.delete()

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

    def clean_username(self):
        username = self.cleaned_data.get('username')

        if not username:
            raise forms.ValidationError("Debes ingresar un nombre de usuario.")

        # Si está editando y es el mismo, permitir
        if self.instance.pk and self.instance.user and self.instance.user.username == username:
            return username

        if User.objects.filter(username=username).exists():
            raise forms.ValidationError(f"El nombre de usuario '{username}' ya está en uso.")

        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if not email:
            raise forms.ValidationError("Debes ingresar un correo electrónico.")

        # Si está editando y es el mismo email del usuario actual → permitir
        if self.instance.pk and self.instance.user and self.instance.user.email == email:
            return email

        # Verificar que no exista otro usuario con ese email
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este correo electrónico ya está registrado.")

        return email

    def save(self, commit=True):
        from customlogin.models import UserRole
        from django.contrib.auth.models import User
        from django.db import transaction

        admin = super().save(commit=False)

        # Si ya existe el usuario, lo actualiza
        if admin.user_id:
            user = admin.user
            user.username = self.cleaned_data['username']
            user.email = self.cleaned_data['email']
            password = self.cleaned_data.get('password')

            if password:
                user.set_password(password)  # solo si se cambió
            user.save()

            # Forzar rol ADMIN
            UserRole.objects.update_or_create(user=user, defaults={'role': 'ADMIN'})

        # Si no existe (nuevo registro)
        else:
            username = self.cleaned_data['username']
            email = self.cleaned_data['email']
            password = self.cleaned_data.get('password') or get_random_string(10)

            with transaction.atomic():
                user = User.objects.create_user(username=username, email=email, password=password)
                admin.user = user

                # Crear/forzar rol ADMIN inmediatamente
                UserRole.objects.update_or_create(user=user, defaults={'role': 'ADMIN'})

        if commit:
            admin.save()

        return admin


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
    CheckboxInput)
from django.urls import reverse_lazy
from django.core.validators import validate_email


class ClienteForm(forms.ModelForm):
    username = forms.CharField(label="Nombre de usuario")
    email = forms.EmailField(label="Correo electrónico")
    password = forms.CharField(
        widget=forms.PasswordInput,
        label="Contraseña",
        required=False  # no obligamos a cambiarla al editar
    )

    class Meta:
        model = Cliente
        fields = ['nombre_completo', 'Tipo_documento', 'numero_documento', 'numero_telefono']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Si estamos editando un cliente existente, rellenamos los campos del user
        if self.instance and self.instance.pk:
            user = self.instance.user
            self.fields['username'].initial = user.username
            self.fields['email'].initial = user.email

    def clean_username(self):
        username = self.cleaned_data.get('username')

        # Si estamos editando y es el mismo usuario, permitirlo
        cliente = getattr(self.instance, 'user', None)
        if cliente and cliente.username == username:
            return username

        if User.objects.filter(username=username).exists():
            raise forms.ValidationError(
                f"El nombre de usuario '{username}' ya está en uso."
            )
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if not email:
            raise forms.ValidationError("Debes ingresar un correo electrónico.")

        if self.instance.pk and self.instance.user and self.instance.user.email == email:
            return email
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este correo electrónico ya está registrado.")
        return email

    def save(self, commit=True):
        from customlogin.models import UserRole
        from django.db import transaction

        cliente = super().save(commit=False)

        # Si ya existe, actualiza el usuario
        if cliente.user_id:
            user = cliente.user
            user.username = self.cleaned_data['username']
            user.email = self.cleaned_data['email']
            password = self.cleaned_data.get('password')

            if password:
                user.set_password(password)  # solo si el usuario quiso cambiarla
            user.save()

            # Asegurar que tiene rol CLIENTE usando update_or_create (FUERZA el rol correcto)
            user_role, created = UserRole.objects.update_or_create(
                user=user,
                defaults={'role': 'CLIENTE'}
            )

        # Si no existe (registro nuevo)
        else:
            username = self.cleaned_data['username']
            email = self.cleaned_data['email']
            password = self.cleaned_data.get('password')

            # Validar username único
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError(
                    f"¡Error! El nombre de usuario '{username}' ya está registrado."
                )

            # Usar transacción atómica para garantizar consistencia
            with transaction.atomic():
                # Crear usuario
                user = User.objects.create_user(username=username, email=email, password=password)
                cliente.user = user

                # Asignar rol CLIENTE FORZOSAMENTE (sobrescribe cualquier rol asignado por el signal)
                # IMPORTANTE: El signal puede haber creado un UserRole con rol por defecto
                # Por eso usamos update_or_create que SIEMPRE actualiza el rol a CLIENTE
                user_role, created = UserRole.objects.update_or_create(
                    user=user,
                    defaults={'role': 'CLIENTE'}
                )
                # update_or_create garantiza que el rol sea CLIENTE sin importar qué existía antes

        if commit:
            cliente.save()

        return cliente


#  Formulario para crear o editar una categoría de producto
class CategoriaProductoForm(forms.ModelForm):
    class Meta:
        model = CategoriaProducto
        fields = '__all__'
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre de la categoría'}),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Descripción de la categoría',
                'style': 'min-height: 180px; resize: vertical;'
            }),
            'estado': forms.Select(attrs={'class': 'form-control'})
        }

    # validacion para que no se pueda crear una categoria con el mismo nombre
    def clean_nombre(self):

        nombre_categoria = self.cleaned_data['nombre'].strip()

        # Ignora la validación si se está editando la misma instancia
        try:
            categoria_existente = CategoriaProducto.objects.get(nombre__iexact=nombre_categoria)
            if self.instance and self.instance.pk == categoria_existente.pk:
                pass  # Es la misma instancia, no hay conflicto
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
            'detalles': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Detalles de la marca',
                'style': 'min-height: 180px; resize: vertical;'
            }),

        }

    # validacion para evitar creacion de marca con el mismo nombre
    def clean_nombre(self):

        nombre_marca = self.cleaned_data['nombre'].strip()

        # Ignora la validación si se está editando la misma instancia
        try:
            marca_existente = MarcaCosmetico.objects.get(nombre__iexact=nombre_marca)
            if self.instance and self.instance.pk == marca_existente.pk:
                pass  # Es la misma instancia, no hay conflicto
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
                'step': '100',  # Cambiado de 0.01 a 100
                'min': '0'
            }),
            'cantidades': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese la cantidad',
                'min': '0'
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
                url=reverse_lazy('apl_euphoria:marca-autocomplete'),  # Asegúrate que 'apl_euphoria' es tu app_name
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
        # Detectar si estamos en modo edición
        is_edit_mode = kwargs.pop('is_edit_mode', False)
        super().__init__(*args, **kwargs)

        # Si estamos editando, bloquear el campo cantidades
        if is_edit_mode or self.instance.pk:
            self.fields['cantidades'].widget.attrs['readonly'] = True
            self.fields['cantidades'].widget.attrs['class'] += ' bg-light'
            self.fields['cantidades'].help_text = '⚠️ La cantidad solo puede modificarse desde "Ajustar Inventario"'

        # ...existing code...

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
    def clean_cantidades(self):
        cantidades = self.cleaned_data.get('cantidades')

        if cantidades is None or cantidades <= 0:
            raise forms.ValidationError("La cantidad debe ser mayor a 0.")

        return cantidades

    # validacion para que no se pueda crear un producto con el mismo nombre
    def clean_nombre(self):

        nombre_producto = self.cleaned_data['nombre'].strip()

        # Ignora la validación si se está editando la misma instancia
        try:
            producto_existente = Producto.objects.get(nombre__iexact=nombre_producto)
            if self.instance and self.instance.pk == producto_existente.pk:
                pass  # Es la misma instancia, no hay conflicto
            else:
                # El nombre ya existe para otro producto
                raise ValidationError(f'Ya existe un producto con el nombre "{nombre_producto}".')
        except Producto.DoesNotExist:
            # Si no existe, todo está bien
            pass

        return nombre_producto

    def clean_imagen(self):
        """
        Validar el campo de imagen para asegurar que:
        - Solo se suban archivos de imagen
        - El tamaño no exceda 5MB
        - Las dimensiones sean apropiadas
        """
        imagen = self.cleaned_data.get('imagen')

        # Si no hay imagen y estamos editando, no validar (mantener la imagen existente)
        if not imagen:
            if self.instance and self.instance.pk and self.instance.imagen:
                return self.instance.imagen
            return imagen

        # Si hay una nueva imagen, aplicar validaciones
        if imagen:
            # Validar que sea un archivo de imagen válido
            validate_image_file(imagen)

            # Validar el tamaño del archivo (máx 5MB)
            validate_image_size(imagen)

            # Validar las dimensiones de la imagen
            validate_image_dimensions(imagen)

        return imagen

    def clean_imagen_2(self):
        """Validar imagen_2 con las mismas reglas que imagen"""
        imagen_2 = self.cleaned_data.get('imagen_2')

        if not imagen_2:
            if self.instance and self.instance.pk and self.instance.imagen_2:
                return self.instance.imagen_2
            return imagen_2

        if imagen_2:
            validate_image_file(imagen_2)
            validate_image_size(imagen_2)
            validate_image_dimensions(imagen_2)

        return imagen_2

    def clean_imagen_3(self):
        """Validar imagen_3 con las mismas reglas que imagen"""
        imagen_3 = self.cleaned_data.get('imagen_3')

        if not imagen_3:
            if self.instance and self.instance.pk and self.instance.imagen_3:
                return self.instance.imagen_3
            return imagen_3

        if imagen_3:
            validate_image_file(imagen_3)
            validate_image_size(imagen_3)
            validate_image_dimensions(imagen_3)

        return imagen_3


# Formulario restringido para vendedores: puede ingresar precio al CREAR, pero no al EDITAR
class ProductoVendedorForm(ProductoForm):
    """
    Formulario de producto para vendedores.
    - CREAR: el vendedor puede ingresar el precio libremente (mínimo 100).
    - EDITAR: el precio queda bloqueado (solo lectura); solo el Administrador puede cambiarlo.
    - CANTIDADES: disponibles en creación; bloqueadas en edición (igual que el form normal).
    """

    def __init__(self, *args, **kwargs):
        is_edit_mode = kwargs.get('is_edit_mode', False)
        super().__init__(*args, **kwargs)

        en_edicion = is_edit_mode or (self.instance and self.instance.pk)

        if en_edicion:
            # EDICIÓN: bloquear precio — el vendedor no puede cambiarlo
            self.fields['precio'].widget.attrs['readonly'] = True
            self.fields['precio'].widget.attrs['class'] += ' bg-light'
            self.fields['precio'].help_text = '🔒 El precio solo puede ser modificado por el Administrador.'

            # Bloquear cantidades igual que el form normal
            self.fields['cantidades'].widget.attrs['readonly'] = True
            self.fields['cantidades'].widget.attrs['class'] += ' bg-light'
            self.fields['cantidades'].help_text = '⚠️ La cantidad solo puede modificarse desde "Ajustar Inventario"'
        else:
            # CREACIÓN: precio libre (editable), solo indicar el mínimo
            self.fields['precio'].help_text = 'Ingresa el precio del producto (mínimo 100, múltiplo de 100).'

    def clean_precio(self):
        """En edición conserva el precio original del DB ignorando el POST."""
        if self.instance and self.instance.pk:
            return self.instance.precio
        # Creación: validación normal (heredada de ProductoForm)
        return super().clean_precio()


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

            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Descripción de la promoción',
                'style': 'min-height: 180px; resize: vertical;'
            }),
            'fecha_inicio': forms.DateTimeInput(
                attrs={
                    'type': 'datetime-local',
                    'min': timezone.now().strftime('%Y-%m-%dT00:00')  # Permite cualquier hora del día actual
                },
                format='%Y-%m-%dT%H:%M'
            ),
            'fecha_fin': forms.DateTimeInput(
                attrs={
                    'type': 'datetime-local',
                    'min': timezone.now().strftime('%Y-%m-%dT00:00')  # Permite cualquier hora del día actual
                },
                format='%Y-%m-%dT%H:%M'
            ),
            'descuento': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Descuento en porcentaje'}),
            'producto': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:producto-autocomplete'),  # Asegúrate que 'apl_euphoria' es tu app_name
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un producto',
                    'data-minimum-input-length': 0,
                }
            ),
            'requisitos': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Requisitos de la promoción'}),
        }

    # validacion para que no se pueda rellenar el formulario con una fecha anterior
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        return nombre

    # validacion para la fecha de inicio y fin
    def clean_fecha_inicio(self):
        fecha_inicio = self.cleaned_data.get("fecha_inicio")
        if fecha_inicio and fecha_inicio < timezone.now().replace(hour=0, minute=0, second=0, microsecond=0):
            raise forms.ValidationError("La fecha de inicio no puede ser anterior al día actual.")
        return fecha_inicio

    def clean_fecha_fin(self):
        fecha_inicio = self.cleaned_data.get("fecha_inicio")
        fecha_fin = self.cleaned_data.get("fecha_fin")

        if fecha_inicio and fecha_fin and fecha_fin < fecha_inicio:
            raise forms.ValidationError("La fecha de fin no puede ser anterior a la fecha de inicio.")
        return fecha_fin


class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = [
            'id_cliente',
            'fecha',
            'estado_envio',
            'metodo_pago',
            'observaciones',
            'fecha_entrega_estimada',
            'direccion_entrega',
            'telefono_contacto',
            'id_vendedor',
            'motivo_cancelacion',  # NUEVO
        ]

        widgets = {
            'id_cliente': autocomplete.ModelSelect2(
                url='cliente-autocomplete',
                attrs={'class': 'form-control'}
            ),
            'fecha': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}
            ),
            'estado_envio': autocomplete.ModelSelect2(
                url='estado_envio-autocomplete',
                attrs={'class': 'form-control'}
            ),
            'metodo_pago': autocomplete.ModelSelect2(
                url='metodo-pago-autocomplete',
                attrs={'class': 'form-control'}
            ),
            'observaciones': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'fecha_entrega_estimada': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}
            ),
            'direccion_entrega': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'telefono_contacto': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'id_vendedor': autocomplete.ModelSelect2(
                url='vendedor-autocomplete',
                attrs={'class': 'form-control'}
            ),
            'motivo_cancelacion': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Explique el motivo de cancelación...',
                    'rows': 3,
                    'style': 'display:none;'  # oculto por defecto
                }
            ),
        }

    # -----------------------------------------------------------
    # INICIALIZACIÓN
    # -----------------------------------------------------------
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['id_cliente'].queryset = Cliente.objects.all().order_by('nombre_completo')
        self.fields['id_cliente'].empty_label = "Seleccione un cliente"

        try:
            self.fields['id_vendedor'].queryset = Vendedor.objects.filter(
                estado='A'
            ).order_by('nombre_completo')
            self.fields['id_vendedor'].empty_label = "Seleccione un responsable (opcional)"
        except Exception:
            self.fields['id_vendedor'].queryset = Vendedor.objects.none()
            self.fields['id_vendedor'].empty_label = "No hay vendedores disponibles"

    # -----------------------------------------------------------
    # VALIDACIONES INDIVIDUALES
    # -----------------------------------------------------------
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
            telefono_str = str(telefono).strip()

            if not telefono_str.replace('+', '').replace(' ', '').isdigit():
                raise forms.ValidationError("El teléfono debe contener solo números.")

            if len(telefono_str) < 7:
                raise forms.ValidationError("El teléfono es demasiado corto.")

        return telefono

    def clean_direccion_entrega(self):
        direccion = self.cleaned_data.get('direccion_entrega')

        if not direccion or not direccion.strip():
            raise forms.ValidationError("La dirección de entrega es obligatoria.")

        return direccion.strip()

    # -----------------------------------------------------------
    # VALIDACIÓN GLOBAL (UN SOLO CLEAN)
    # -----------------------------------------------------------
    def clean(self):
        cleaned_data = super().clean()

        estado = cleaned_data.get("estado_envio")
        motivo = cleaned_data.get("motivo_cancelacion")
        cliente = cleaned_data.get("id_cliente")
        fecha = cleaned_data.get("fecha")
        fecha_entrega = cleaned_data.get("fecha_entrega_estimada")

        # VALIDACIÓN DEL ESTADO
        if estado not in ['pendiente', 'en_transito', 'entregado', 'devuelto', 'cancelado']:
            raise forms.ValidationError("Estado de envío no válido.")

        # Si CANCELADO → requiere motivo
        if estado == "cancelado" and not motivo:
            self.add_error("motivo_cancelacion", "Debe especificar el motivo de cancelación.")

        # Si NO es cancelado → motivo debe ir vacío
        if estado != "cancelado":
            cleaned_data["motivo_cancelacion"] = None

        # Evitar duplicados (solo creación)
        if cliente and fecha and not self.instance.pk:
            if Pedido.objects.filter(id_cliente=cliente, fecha__date=fecha).exists():
                raise forms.ValidationError(
                    "Ya existe un pedido registrado para este cliente en esa fecha."
                )

        # Fecha entrega >= fecha pedido
        if fecha_entrega and fecha and fecha_entrega < fecha:
            raise forms.ValidationError(
                "La fecha de entrega no puede ser anterior a la fecha del pedido."
            )

        return cleaned_data

    # -----------------------------------------------------------
    # SAVE
    # -----------------------------------------------------------
    def save(self, commit=True):
        pedido = super().save(commit=False)

        # Activar solo si está en estados válidos
        pedido.activo = (pedido.estado_envio in ['pendiente', 'en_transito', 'entregado'])

        if commit:
            pedido.save()

        return pedido


# ===================================================================
# FORMULARIO PARA ADMIN (NO TOCAR - SOLO PARA VISTAS DE PEDIDOS)
# ===================================================================
class PedidoAdminForm(forms.ModelForm):
    class Meta:
        model = Pedido
        fields = '__all__'

        widgets = {

            # Autocomplete Cliente
            'id_cliente': autocomplete.ModelSelect2(
                url='cliente-autocomplete',
                attrs={'class': 'form-control'}
            ),

            # Autocomplete Estado
            'estado': autocomplete.ModelSelect2(
                url='estado-autocomplete',
                attrs={'class': 'form-control'}
            ),

            # Autocomplete Método de pago
            'metodo_pago': autocomplete.ModelSelect2(
                url='metodo-pago-autocomplete',
                attrs={'class': 'form-control'}
            ),

            # Autocomplete Vendedor
            'id_vendedor': autocomplete.ModelSelect2(
                url='vendedor-autocomplete',
                attrs={'class': 'form-control'}
            ),

            # Fechas
            'fecha': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'}
            ),

            'fecha_entrega_estimada': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'}
            ),

            'fecha_entrega_real': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'}
            ),

            # Textos
            'direccion_entrega': forms.TextInput(
                attrs={'class': 'form-control'}
            ),

            'telefono_contacto': forms.TextInput(
                attrs={'class': 'form-control'}
            ),

            'referencia_direccion': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 2}
            ),

            'observaciones': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),

            'notas_internas': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),

            # NUEVO → Origen
            'origen': forms.Select(attrs={'class': 'form-control'}),

            # NUEVO → Activo
            'activo': forms.CheckboxInput(),

            # NUEVO → Requiere factura
            'requiere_factura': forms.CheckboxInput(),

            # Motivo cancelación (oculto por defecto)
            'motivo_cancelacion': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Explique el motivo de cancelación...',
                    'style': 'display:none;'
                }
            ),
        }

    # ---------------------------------------------------------------------

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # ❌ Campos que NO debe editar el admin
        self.fields['estado_anterior'].disabled = True
        self.fields['total'].disabled = True

        # SOLO vendedores activos
        if 'id_vendedor' in self.fields:
            self.fields['id_vendedor'].queryset = Vendedor.objects.filter(estado='A')

        # Mostrar campo de cancelación si el pedido YA está cancelado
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
                'step': '1'
            }),
            'precio_unitario': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '100',
                'min': '100',
                'oninput': "let value = parseFloat(this.value); if (value < 100 || value % 100 !== 0) this.value = Math.max(100, Math.floor(value / 100) * 100 || 100);"
            }),
        }
        labels = {
            'precio_unitario': 'Precio Unitario (Mínimo $100)'
        }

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


class DetalleVentaForm(forms.ModelForm):
    class Meta:
        model = DetalleVenta
        fields = ['producto', 'cantidad', 'precio_unitario']
        widgets = {
            'producto': forms.Select(attrs={'class': 'form-control'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'precio_unitario': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
        }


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

        # Estado de pago siempre es requerido
        self.fields['estado_pago'].required = True

        # Filtrar método de pago: quitar "Contra entrega" (CE) para ventas presenciales
        if 'metodo_pago' in self.fields:
            # Obtener todas las opciones excepto 'CE'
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

        # Validar estado de pago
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


# Formsets
DetalleVentaFormSet = forms.inlineformset_factory(Venta, DetalleVenta, form=DetalleVentaForm, extra=1, can_delete=True)
DetallePedidoFormSet = forms.inlineformset_factory(Pedido, DetallePedido, form=DetallePedidoForm, extra=1,
                                                   can_delete=True)


# Formulario básico para Factura (ajusta según necesites)

class FacturaForm(forms.ModelForm):
    class Meta:
        model = Factura
        fields = ['nombre_cliente', 'identificacion', 'email', 'telefono',
                  'direccion', 'subtotal', 'impuesto', 'total', 'estado']
        widgets = {
            'nombre_cliente': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'identificacion': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'readonly': 'readonly'}),
            'subtotal': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'impuesto': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'total': forms.NumberInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
            'estado': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Hacer todos los campos requeridos excepto estado
        for field in self.fields:
            if field != 'estado':
                self.fields[field].required = True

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
        model = PagoNuevo
        fields = [
            'venta',
            'cliente',
            'metodo_pago',
            'monto_total',
            'fecha_pago',
            'numero_transaccion',
            'banco_origen',
            'numero_cuenta_origen',
            'observaciones'
        ]
        widgets = {
            'fecha_pago': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control'
                }
            ),
            'monto_total': NumberInput(
                attrs={
                    'min': '100',
                    'step': '100',
                    'placeholder': 'Ingrese el monto',
                    'inputmode': 'decimal',
                    'class': 'form-control',
                    'readonly': True  # Solo lectura, se calcula automáticamente
                }
            ),
            'metodo_pago': forms.Select(
                attrs={
                    'class': 'form-control'
                }
            ),
            'numero_transaccion': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Número de transacción (opcional)'
                }
            ),
            'banco_origen': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Ej: Bancolombia, Banco de Bogotá'
                }
            ),
            'numero_cuenta_origen': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Últimos 4 dígitos',
                    'maxlength': '4'
                }
            ),
            'observaciones': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Observaciones adicionales...'
                }
            ),
            'venta': forms.Select(
                attrs={
                    'class': 'form-control'
                }
            ),
            'cliente': forms.Select(
                attrs={
                    'class': 'form-control'
                }
            )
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
        help_texts = {
            'numero_transaccion': 'Opcional: Número de referencia del pago',
            'banco_origen': 'Requerido para transferencias bancarias',
            'numero_cuenta_origen': 'Opcional: Para identificar la cuenta origen'
        }

    def __init__(self, *args, **kwargs):
        venta_id = kwargs.pop('venta_id', None)
        super(PagoForm, self).__init__(*args, **kwargs)
        # Aplicar clase form-control a todos los campos
        for field in self.fields.values():
            if 'class' not in field.widget.attrs:
                field.widget.attrs['class'] = 'form-control'
        # Si se proporciona una venta específica
        if venta_id:
            try:
                venta = Venta.objects.get(id_venta=venta_id)
                self.fields['venta'].initial = venta
                self.fields['venta'].widget.attrs['readonly'] = True
                self.fields['cliente'].initial = venta.id_cliente
                self.fields['cliente'].widget.attrs['readonly'] = True
                self.fields['monto_total'].initial = venta.total
                # Filtrar solo ventas pendientes de pago
                self.fields['venta'].queryset = Venta.objects.filter(
                    id_venta=venta_id
                )
            except Venta.DoesNotExist:
                pass
        else:
            # POR esto (filtro alternativo):
            self.fields['venta'].queryset = Venta.objects.all()  # Muestra todas las ventas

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

        if monto_total <= 0:
            raise forms.ValidationError("El monto debe ser mayor a cero.")

        # Validar que no exceda el total de la venta
        if venta and monto_total > venta.total:
            raise forms.ValidationError(
                f"El monto no puede exceder el total de la venta (${venta.total})"
            )

        return monto_total

    def clean_numero_cuenta_origen(self):
        numero_cuenta = self.cleaned_data.get('numero_cuenta_origen')
        if numero_cuenta and not numero_cuenta.isdigit():
            raise forms.ValidationError("Solo se permiten números.")
        return numero_cuenta

    def clean(self):
        cleaned_data = super().clean()
        metodo_pago = cleaned_data.get('metodo_pago')
        banco_origen = cleaned_data.get('banco_origen')

        # Validar campos requeridos según método de pago
        if metodo_pago == 'transferencia' and not banco_origen:
            raise forms.ValidationError({
                'banco_origen': 'El banco de origen es obligatorio para transferencias.'
            })

        return cleaned_data


class PagoRapidoForm(forms.Form):
    """Formulario simplificado para pagos rápidos desde la lista de ventas"""
    metodo_pago = forms.ChoiceField(
        choices=[],  # Se llenarán dinámicamente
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
            'maxlength': '4'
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
        from .models import metodoPago
        super().__init__(*args, **kwargs)
        self.fields['metodo_pago'].choices = metodoPago.choices

    def clean_numero_cuenta_origen(self):
        numero_cuenta = self.cleaned_data.get('numero_cuenta_origen')
        if numero_cuenta and not numero_cuenta.isdigit():
            raise forms.ValidationError("Solo se permiten números.")
        return numero_cuenta


class ActualizarEstadoPagoForm(forms.ModelForm):
    """Formulario para actualizar el estado de un pago"""

    class Meta:
        model = PagoNuevo
        fields = ['estado', 'observaciones']
        widgets = {
            'estado': forms.Select(attrs={'class': 'form-control'}),
            'observaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            })
        }
        labels = {
            'estado': 'Estado del Pago',
            'observaciones': 'Observaciones'
        }


# -------------------------------
# Formulario de Factura
# -------------------------------


from apl_euphoria.models import Proveedor


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ['nombre_Empresa', 'Nit', 'representante', 'direccion', 'telefono', 'correo', 'ciudad',
                  'productos_servicios']
        widgets = {
            'nombre_Empresa': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del proveedor'}),
            'Nit': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'NIT del proveedor'}),
            'representante': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Representante de la Empresa'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dirección del proveedor'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Teléfono del proveedor'}),
            'correo': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Correo del proveedor'}),
            'ciudad': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ciudad del proveedor'}),
            'productos_servicios': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:categoria-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona una categoria',
                    'data-minimum-input-length': 0,
                }
            ),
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

            # Expresión regular para validar el formato del correo
            patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(patron, correo):
                raise forms.ValidationError("El formato del correo no es válido.")

            return correo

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


# Formulario (solo UNA vez)
class PqrForm(forms.ModelForm):
    class Meta:
        model = Pqr
        fields = ['nombre', 'correo_cliente', 'tipo_solicitud', 'estado', 'comentario']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Tu nombre completo',
            }),
            'correo_cliente': forms.EmailInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'ejemplo@correo.com',
            }),
            'tipo_solicitud': forms.Select(attrs={
                'class': 'form-control form-control-lg',
            }),
            'estado': forms.Select(attrs={
                'class': 'form-control form-control-lg',
            }),
            'comentario': forms.Textarea(attrs={
                'class': 'form-control form-control-lg',
                'rows': 4,
                'placeholder': 'Describe tu solicitud...',
            }),
        }
        labels = {
            'nombre': 'Nombre completo',
            'correo_cliente': 'Correo electrónico',
            'tipo_solicitud': 'Tipo de solicitud',
            'comentario': 'Comentario',
        }


class CompraForm(forms.ModelForm):
    class Meta:
        model = Compra
        fields = [
            'proveedor',
            'producto',
            'cantidad',
            'precio_unitario',
            'fecha_compra',
            'administrador',
            'estado',
            'metodo_pago',
            'numero_factura',
            'observaciones',
        ]
        widgets = {
            'cantidad': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese la cantidad',
                'min': '1',
                'step': '1',
            }),
            'precio_unitario': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese el precio unitario',
                'min': '0',
                'step': '100',
            }),
            'fecha_compra': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }, format='%Y-%m-%d'),
            'producto': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:producto-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un producto',
                    'data-minimum-input-length': 0,
                }
            ),
            'proveedor': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:proveedor-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un proveedor',
                    'data-minimum-input-length': 0,
                }
            ),
            'administrador': autocomplete.ModelSelect2(
                url=reverse_lazy('apl_euphoria:administrador-autocomplete'),
                attrs={
                    'class': 'form-control',
                    'data-placeholder': 'Selecciona un administrador',
                    'data-minimum-input-length': 0,
                }
            ),
            'estado': forms.Select(attrs={
                'class': 'form-control',
            }),
            'metodo_pago': forms.Select(attrs={
                'class': 'form-control metodo-pago-field',
            }),
            'numero_factura': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: FAC-2024-001',
            }),
            'observaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Observaciones adicionales (opcional)',
                'rows': 3,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Si es creación, establecer fecha de hoy
        if not self.instance.pk:
            self.initial['fecha_compra'] = timezone.localdate()
            self.initial['estado'] = 'recibida'
            self.initial['metodo_pago'] = 'efectivo'
        else:
            # Si es edición, hacer readonly la fecha de compra
            if self.instance.fecha_compra:
                self.initial['fecha_compra'] = self.instance.fecha_compra
            self.fields['fecha_compra'].widget.attrs.update({
                'readonly': 'readonly',
                'class': 'form-control bg-readonly',
            })

        # Hacer opcional el número de factura y observaciones
        self.fields['numero_factura'].required = False
        self.fields['observaciones'].required = False

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')
        if cantidad is None:
            raise forms.ValidationError("La cantidad es obligatoria.")
        if cantidad <= 0:
            raise forms.ValidationError("La cantidad debe ser mayor a 0.")
        if not isinstance(cantidad, int) and not cantidad.is_integer():
            raise forms.ValidationError("La cantidad debe ser un número entero.")
        return int(cantidad)

    def clean_precio_unitario(self):
        precio = self.cleaned_data.get('precio_unitario')
        if precio is None:
            raise forms.ValidationError("El precio unitario es obligatorio.")
        if precio < 0:
            raise forms.ValidationError("El precio unitario no puede ser negativo.")
        return precio

    def clean_fecha_compra(self):
        fecha = self.cleaned_data.get('fecha_compra')
        if not fecha:
            raise forms.ValidationError("El campo fecha de compra es obligatorio.")

        today = timezone.localdate()

        # Para creación: permitir fecha de hoy o fechas pasadas
        if not self.instance.pk:
            if fecha > today:
                raise forms.ValidationError("No puedes registrar compras con fechas futuras.")
        # Para edición: la fecha no debe cambiar
        else:
            if fecha != self.instance.fecha_compra:
                raise forms.ValidationError("No puedes modificar la fecha de una compra existente.")

        return fecha

    def clean_numero_factura(self):
        """Validar que el número de factura sea único (opcional)"""
        numero_factura = self.cleaned_data.get('numero_factura')

        if numero_factura:
            # Verificar que no exista otra compra con el mismo número de factura
            query = Compra.objects.filter(numero_factura=numero_factura)
            if self.instance.pk:
                query = query.exclude(pk=self.instance.pk)

            if query.exists():
                raise forms.ValidationError(f"Ya existe una compra con el número de factura '{numero_factura}'.")

        return numero_factura

    def clean(self):
        cleaned_data = super().clean()
        proveedor = cleaned_data.get('proveedor')
        producto = cleaned_data.get('producto')
        fecha = cleaned_data.get('fecha_compra')

        if proveedor and producto and fecha:
            # Excluir la instancia actual si estamos editando
            query = Compra.objects.filter(proveedor=proveedor, producto=producto, fecha_compra=fecha)
            if self.instance.pk:
                query = query.exclude(pk=self.instance.pk)

            if query.exists():
                raise forms.ValidationError("Ya existe una compra registrada con este proveedor, producto y fecha.")

        return cleaned_data


# forms.py

class ClienteExtraForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["Tipo_documento", "numero_documento", "numero_telefono"]
        widgets = {
            'Tipo_documento': forms.Select(attrs={'class': 'form-control'}),
            'numero_documento': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Número de documento'}),
            'numero_telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Número de teléfono'}),
        }

    def clean_numero_documento(self):
        numero_documento = self.cleaned_data.get('numero_documento')
        if not numero_documento:
            raise forms.ValidationError("El campo Número de documento es obligatorio.")
        if not numero_documento.isdigit():
            raise forms.ValidationError("El campo Número de documento debe contener solo números.")
        if len(numero_documento) < 5 or len(numero_documento) > 20:
            raise forms.ValidationError("El campo Número de documento debe tener entre 5 y 20 dígitos.")
        return numero_documento


# Formulario para administración de User desde el panel de administración interno
class UserAdminForm(forms.Form):
    email = forms.EmailField(label='Correo electrónico', required=True,
                             widget=forms.EmailInput(attrs={'class': 'form-control'}))
    is_active = forms.BooleanField(label='Cuenta activa', required=False, initial=True, widget=forms.CheckboxInput())
    password = forms.CharField(label='Contraseña (nuevo)', required=False,
                               widget=forms.PasswordInput(attrs={'class': 'form-control'}))

    def __init__(self, *args, **kwargs):
        # opcional: recibir un user_instance para validar unicidad de email
        self.user_instance = kwargs.pop('user_instance', None)
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data.get('email')
        qs = User.objects.filter(email__iexact=email)
        if self.user_instance:
            qs = qs.exclude(pk=self.user_instance.pk)
        if qs.exists():
            raise forms.ValidationError('Este correo ya está en uso por otro usuario.')
        return email


# Formulario para subir copias de seguridad
class SubirRespaldoForm(forms.Form):
    archivo_respaldo = forms.FileField(
        label='Archivo de copia de seguridad (ENCRIPTADO)',
        required=True,
        help_text='Seleccione un archivo .encrypted descargado del sistema',
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.encrypted,.enc,application/octet-stream,*'
        })
    )

    password_desencriptacion = forms.CharField(
        label='Contraseña de Desencriptación',
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese la contraseña proporcionada al descargar'
        }),
        help_text='⚠️ Contraseña necesaria para desencriptar el archivo'
    )

    descripcion = forms.CharField(
        label='Descripción',
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Descripción opcional del respaldo (ej: Respaldo antes de actualización)'
        })
    )

    def clean_archivo_respaldo(self):
        archivo = self.cleaned_data.get('archivo_respaldo')
        if archivo:
            # Validar extensión - ser más flexible
            nombre = archivo.name.lower()

            # Permitir archivos sin validación estricta de extensión
            # La validación real se hará al intentar desencriptar
            if nombre.endswith('.sql'):
                raise forms.ValidationError(
                    'Este archivo parece ser un SQL sin encriptar. '
                    'Solo se permiten archivos encriptados (.encrypted)'
                )

            # Validar tamaño (máximo 500MB)
            max_size = 500 * 1024 * 1024  # 500MB en bytes
            if archivo.size > max_size:
                raise forms.ValidationError(f'El archivo es demasiado grande. Tamaño máximo: 500MB')

        return archivo

    def clean_password_desencriptacion(self):
        password = self.cleaned_data.get('password_desencriptacion')
        if not password or len(password) < 8:
            raise forms.ValidationError('La contraseña debe tener al menos 8 caracteres')
        return password


class RestaurarRespaldoForm(forms.Form):
    """
    Formulario para restaurar una copia de seguridad
    """
    respaldo_id = forms.IntegerField(
        widget=forms.HiddenInput(),
        required=True
    )

    password = forms.CharField(
        label='Contraseña de desencriptación',
        required=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese la contraseña si el respaldo está encriptado'
        }),
        help_text='Solo requerido si la copia de seguridad está encriptada'
    )

    confirmar = forms.BooleanField(
        label='Confirmo que quiero restaurar este respaldo',
        required=False,  # Validación manual en la vista
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'

        }),
        help_text='Debe confirmar que entiende que esto reemplazará la base de datos actual'
    )

    confirmacion_texto = forms.CharField(
        label='Confirmación',
        required=True,
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Escriba: CONFIRMAR',
            'style': 'text-transform: uppercase;'
        }),
        help_text='Escriba exactamente "CONFIRMAR" para confirmar'
    )

    forzar_restauracion = forms.BooleanField(
        label='Forzar restauración',
        required=False,
        help_text='Activar para forzar la restauración incluso con advertencias',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )

    def clean_backup_id(self):
        backup_id = self.cleaned_data.get('backup_id')
        if not backup_id or backup_id <= 0:
            raise forms.ValidationError('ID de backup inválido')
        return backup_id

    def clean_confirmacion_texto(self):
        confirmacion = self.cleaned_data.get('confirmacion_texto', '').strip().upper()
        if confirmacion != 'CONFIRMAR':
            raise forms.ValidationError('Debe escribir exactamente "CONFIRMAR" para confirmar la restauración')
        return confirmacion


class AjusteInventarioForm(forms.Form):
    """
    Formulario para ajustar la cantidad de inventario de un producto
    """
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
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'id_tipo_ajuste'
        })
    )

    cantidad = forms.IntegerField(
        required=True,
        min_value=0,
        label='Cantidad',
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingrese la cantidad',
            'min': '0',
            'id': 'id_cantidad'
        })
    )

    motivo = forms.CharField(
        required=True,
        label='Motivo del Ajuste',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Ej: Inventario físico, producto dañado, corrección de error, recepción de mercancía, etc.',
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

    def clean(self):
        cleaned_data = super().clean()
        tipo_ajuste = cleaned_data.get('tipo_ajuste')
        cantidad = cleaned_data.get('cantidad')

        if tipo_ajuste and cantidad is not None:
            # Validaciones específicas según el tipo de ajuste
            if tipo_ajuste == 'establecer':
                if cantidad < 0:
                    raise forms.ValidationError("La cantidad no puede ser negativa")

            elif tipo_ajuste == 'incrementar':
                if cantidad <= 0:
                    raise forms.ValidationError("El incremento debe ser mayor a 0")

            elif tipo_ajuste == 'decrementar':
                if cantidad <= 0:
                    raise forms.ValidationError("El decremento debe ser mayor a 0")

                # Verificar que no se exceda el stock disponible
                if self.producto and cantidad > self.producto.cantidades:
                    raise forms.ValidationError(
                        f"No se puede decrementar {cantidad} unidades. "
                        f"Stock actual: {self.producto.cantidades} unidades"
                    )

        return cleaned_data
