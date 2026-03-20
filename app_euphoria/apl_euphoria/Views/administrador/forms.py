from django import forms
from django.utils.crypto import get_random_string
from apl_euphoria.models import Administrador
from django.contrib.auth.models import User
from apl_euphoria.validators import (
    validate_telefono, validate_documento,
    validate_nombre_completo, validate_sin_especiales,
)


class AdministradorForm(forms.ModelForm):
    username = forms.CharField(label="Nombre de usuario")
    email = forms.EmailField(label="Correo electrónico")
    password = forms.CharField(
        widget=forms.PasswordInput,
        label="Contraseña",
        required=False
    )

    class Meta:
        model = Administrador
        fields = ['nombre', 'tipo_documento', 'numero_documento', 'direccion', 'telefono']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre completo del administrador',
                'onkeypress': r"return /[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]/.test(event.key)",
            }),
            'tipo_documento': forms.Select(attrs={'class': 'form-control'}),
            'numero_documento': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de documento del administrador',
                'inputmode': 'numeric',
                'autocomplete': 'off',
                'data-numeric': '1',
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dirección del administrador',
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Teléfono del administrador',
                'inputmode': 'numeric',
                'autocomplete': 'off',
                'data-numeric': '1',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.user:
            user = self.instance.user
            self.fields['username'].initial = user.username
            self.fields['email'].initial = user.email

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not nombre:
            raise forms.ValidationError("El campo Nombre es obligatorio.")
        validate_nombre_completo(nombre)
        return nombre

    def clean_numero_documento(self):
        numero = self.cleaned_data.get('numero_documento')
        if numero:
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
        if not username:
            raise forms.ValidationError("Debes ingresar un nombre de usuario.")
        if self.instance.pk and self.instance.user and self.instance.user.username == username:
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

        admin = super().save(commit=False)

        if admin.user_id:
            user = admin.user
            user.username = self.cleaned_data['username']
            user.email = self.cleaned_data['email']
            password = self.cleaned_data.get('password')
            if password:
                user.set_password(password)
            user.save()
            UserRole.objects.update_or_create(user=user, defaults={'role': 'ADMIN'})
        else:
            username = self.cleaned_data['username']
            email = self.cleaned_data['email']
            password = self.cleaned_data.get('password') or get_random_string(10)
            with transaction.atomic():
                user = User.objects.create_user(username=username, email=email, password=password)
                admin.user = user
                UserRole.objects.update_or_create(user=user, defaults={'role': 'ADMIN'})

        if commit:
            admin.save()
        return admin

