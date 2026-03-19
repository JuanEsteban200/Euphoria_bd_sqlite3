from django import forms
from django.core.exceptions import ValidationError
from apl_euphoria.models import Cliente
from django.contrib.auth.models import User
from apl_euphoria.validators import (
    validate_telefono, validate_documento,
    validate_nombre_completo, validate_sin_especiales,
)


class ClienteForm(forms.ModelForm):
    username = forms.CharField(label="Nombre de usuario")
    email = forms.EmailField(label="Correo electrónico")
    password = forms.CharField(
        widget=forms.PasswordInput,
        label="Contraseña",
        required=False
    )

    class Meta:
        model = Cliente
        fields = ['nombre_completo', 'Tipo_documento', 'numero_documento', 'numero_telefono']
        widgets = {
            'nombre_completo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre completo del cliente',
                'onkeypress': r"return /[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]/.test(event.key)",
            }),
            'Tipo_documento': forms.Select(attrs={'class': 'form-control'}),
            'numero_documento': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de documento (solo números)',
                'inputmode': 'numeric',
                'autocomplete': 'off',
                'data-numeric': '1',
            }),
            'numero_telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de teléfono (solo números)',
                'inputmode': 'numeric',
                'autocomplete': 'off',
                'data-numeric': '1',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            try:
                user = self.instance.user
                self.fields['username'].initial = user.username
                self.fields['email'].initial = user.email
            except Exception:
                pass

    def clean_nombre_completo(self):
        nombre = self.cleaned_data.get('nombre_completo', '').strip()
        if not nombre:
            raise forms.ValidationError("El nombre completo es obligatorio.")
        validate_nombre_completo(nombre)
        return nombre

    def clean_numero_documento(self):
        numero = self.cleaned_data.get('numero_documento', '').strip()
        if not numero:
            raise forms.ValidationError("El número de documento es obligatorio.")
        validate_documento(numero)
        return numero

    def clean_numero_telefono(self):
        telefono = self.cleaned_data.get('numero_telefono', '').strip()
        if telefono:
            validate_telefono(telefono)
        return telefono

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if not username:
            raise forms.ValidationError("El nombre de usuario es obligatorio.")
        validate_sin_especiales(username)
        cliente_user = getattr(self.instance, 'user', None)
        if cliente_user and cliente_user.username == username:
            return username
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError(f"El nombre de usuario '{username}' ya está en uso.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        if not email:
            raise forms.ValidationError("El correo electrónico es obligatorio.")
        if self.instance.pk and self.instance.user and self.instance.user.email == email:
            return email
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este correo electrónico ya está registrado.")
        return email

    def save(self, commit=True):
        from customlogin.models import UserRole
        from django.db import transaction

        cliente = super().save(commit=False)
        username = self.cleaned_data['username']
        email = self.cleaned_data['email']
        password = self.cleaned_data.get('password')

        if cliente.user_id:
            user = cliente.user
            user.username = username
            user.email = email
            if password:
                user.set_password(password)
            user.save()
            UserRole.objects.update_or_create(user=user, defaults={'role': 'CLIENTE'})
        else:
            if User.objects.filter(username=username).exists():
                raise forms.ValidationError(f"¡El nombre de usuario '{username}' ya está registrado.")
            with transaction.atomic():
                user = User.objects.create_user(username=username, email=email, password=password)
                cliente.user = user
                UserRole.objects.update_or_create(user=user, defaults={'role': 'CLIENTE'})

        if commit:
            cliente.save()
        return cliente


class ClienteExtraForm(forms.ModelForm):
    """Formulario para que el cliente complete sus datos desde la tienda."""
    class Meta:
        model = Cliente
        fields = ["Tipo_documento", "numero_documento", "numero_telefono"]
        widgets = {
            'Tipo_documento': forms.Select(attrs={'class': 'form-control'}),
            'numero_documento': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de documento (solo números)',
                'inputmode': 'numeric',
                'autocomplete': 'off',
                'data-numeric': '1',
            }),
            'numero_telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de teléfono (solo números)',
                'inputmode': 'numeric',
                'autocomplete': 'off',
                'data-numeric': '1',
            }),
        }

    def clean_numero_documento(self):
        numero = self.cleaned_data.get('numero_documento', '').strip()
        if not numero:
            raise forms.ValidationError("El número de documento es obligatorio.")
        validate_documento(numero)
        return numero

    def clean_numero_telefono(self):
        telefono = self.cleaned_data.get('numero_telefono', '').strip()
        if telefono:
            validate_telefono(telefono)
        return telefono

