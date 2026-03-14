from django import forms
from django.contrib.auth.models import User


class UserAdminForm(forms.Form):
    email = forms.EmailField(
        label='Correo electrónico',
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    is_active = forms.BooleanField(
        label='Cuenta activa',
        required=False,
        initial=True,
        widget=forms.CheckboxInput()
    )
    password = forms.CharField(
        label='Contraseña (nuevo)',
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )

    def __init__(self, *args, **kwargs):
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

