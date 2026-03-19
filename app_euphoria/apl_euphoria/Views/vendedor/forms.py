import re  # noqa: F401
from django import forms
from django.utils.crypto import get_random_string
from apl_euphoria.models import Vendedor
from django.contrib.auth.models import User
from apl_euphoria.validators import (
    validate_telefono, validate_documento,
    validate_nombre_completo, validate_sin_especiales,
)


class VendedorForm(forms.ModelForm):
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
            'nombre_completo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre completo del vendedor',
                'onkeypress': r"return /[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]/.test(event.key)",
            }),
            'tipo_documento': forms.Select(attrs={'class': 'form-control'}),
            'numero_documento': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de documento',
                'inputmode': 'numeric',
                'autocomplete': 'off',
                'data-numeric': '1',
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Teléfono del vendedor',
                'inputmode': 'numeric',
                'autocomplete': 'off',
                'data-numeric': '1',
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dirección del vendedor',
            }),
            'estado': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and getattr(self.instance, 'pk', None):
            try:
                user = self.instance.user
                self.fields['username'].initial = user.username
                self.fields['email'].initial = user.email
            except Exception:
                pass

    def clean_nombre_completo(self):
        nombre = self.cleaned_data.get('nombre_completo')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        validate_nombre_completo(nombre)
        return nombre

    def clean_numero_documento(self):
        numero = self.cleaned_data.get('numero_documento')
        if not numero:
            raise forms.ValidationError("El campo Número de documento es obligatorio.")
        validate_documento(numero)
        return numero

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono:
            validate_telefono(telefono)
        return telefono

    def clean_direccion(self):
        direccion = self.cleaned_data.get('direccion')
        if direccion:
            validate_sin_especiales(direccion)
        return direccion

    def clean_username(self):
        username = self.cleaned_data.get('username')
        vendedor = getattr(self.instance, 'user', None)
        if vendedor and vendedor.username == username:
            return username
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError(f"El nombre de usuario '{username}' ya está en uso.")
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
        username = self.cleaned_data['username']
        email = self.cleaned_data['email']
        password = self.cleaned_data.get('password') or get_random_string(10)

        if getattr(vendedor, 'user_id', None):
            user = vendedor.user
            user.username = username
            user.email = email
            if password:
                user.set_password(password)
            user.save()
            UserRole.objects.update_or_create(user=user, defaults={'role': 'VENDEDOR'})
        else:
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError(f"¡Error! El nombre de usuario '{username}' ya está registrado.")
            with transaction.atomic():
                user = User.objects.create_user(username=username, email=email, password=password)
                vendedor.user = user
                UserRole.objects.update_or_create(user=user, defaults={'role': 'VENDEDOR'})

        if commit:
            vendedor.save()
        return vendedor

