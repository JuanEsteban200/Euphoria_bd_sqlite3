"""
Formularios centralizados de autenticación para customlogin.
Maneja formularios de login, registro y gestión de perfil.
"""
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.validators import EmailValidator
from django.core.exceptions import ValidationError
from django_recaptcha.fields import ReCaptchaField
from django_recaptcha.widgets import ReCaptchaV2Checkbox

from apl_euphoria.models import Cliente
from apl_euphoria.validators import (
    validate_telefono,
    validate_documento,
    validate_nombre_completo,
    validate_sin_especiales,
)


class CustomLoginForm(AuthenticationForm):
    """
    Formulario personalizado de login.
    Permite autenticarse con username o email.
    """
    username = forms.CharField(
        max_length=150,
        label='Usuario o Email',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nombre de usuario o correo',
            'autocomplete': 'username'
        })
    )
    password = forms.CharField(
        label='Contraseña',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Contraseña',
            'autocomplete': 'current-password'
        })
    )
    captcha = ReCaptchaField(widget=ReCaptchaV2Checkbox())


class CustomRegistroForm(UserCreationForm):
    """
    Formulario personalizado de registro.
    Crea un nuevo usuario con username, email y contraseña.
    """
    email = forms.EmailField(
        required=True,
        label='Correo electrónico',
        validators=[EmailValidator()],
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Correo electrónico',
            'autocomplete': 'email'
        })
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de usuario',
                'autocomplete': 'username'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Contraseña',
            'autocomplete': 'new-password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirmar contraseña',
            'autocomplete': 'new-password'
        })

    def clean_email(self):
        """Valida que el email no esté registrado"""
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Este correo electrónico ya está registrado.')
        return email

    def clean_username(self):
        """Valida que el username no esté registrado"""
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('Este nombre de usuario ya está en uso.')
        return username


class PerfilClienteUpdateForm(forms.ModelForm):
    """Permite al cliente editar su perfil desde customlogin (nombre, doc, teléfono y email)."""

    email = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Correo electrónico',
            'autocomplete': 'email'
        })
    )

    class Meta:
        model = Cliente
        fields = [
            'nombre_completo',
            'Tipo_documento',
            'numero_documento',
            'numero_telefono',
        ]
        widgets = {
            'nombre_completo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre completo',
                'onkeypress': r"return /[a-zA-ZáéíóúÁÉÍÓÚüÜñÑ\s]/.test(event.key)",
                'autocomplete': 'name',
            }),
            'Tipo_documento': forms.Select(attrs={'class': 'form-control'}),
            'numero_documento': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de documento (solo números)',
                'oninput': "this.value=this.value.replace(/[^0-9]/g,'')",
                'inputmode': 'numeric',
                'autocomplete': 'off',
            }),
            'numero_telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de teléfono (solo números)',
                'oninput': "this.value=this.value.replace(/[^0-9]/g,'')",
                'inputmode': 'numeric',
                'autocomplete': 'tel',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and getattr(self.instance, 'user_id', None):
            self.fields['email'].initial = self.instance.user.email

    def clean_nombre_completo(self):
        nombre = (self.cleaned_data.get('nombre_completo') or '').strip()
        if not nombre:
            raise ValidationError("El nombre completo es obligatorio.")
        validate_nombre_completo(nombre)
        return nombre

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()
        if not email:
            raise ValidationError("El correo electrónico es obligatorio.")

        cliente_user = getattr(self.instance, 'user', None)
        if cliente_user and (cliente_user.email or '').lower() == email.lower():
            return email
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Este correo electrónico ya está registrado.")
        return email

    def clean_numero_documento(self):
        numero = (self.cleaned_data.get('numero_documento') or '').strip()
        if not numero:
            raise ValidationError("El número de documento es obligatorio.")
        validate_documento(numero)
        return numero

    def clean_numero_telefono(self):
        telefono = (self.cleaned_data.get('numero_telefono') or '').strip()
        if not telefono:
            raise ValidationError("El número de teléfono es obligatorio.")
        validate_telefono(telefono)
        return telefono

    def save(self, commit=True):
        cliente = super().save(commit=False)
        if not getattr(cliente, 'user_id', None):
            raise ValidationError("No se encontró el usuario asociado al cliente.")

        user = cliente.user
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            cliente.save()
        return cliente


