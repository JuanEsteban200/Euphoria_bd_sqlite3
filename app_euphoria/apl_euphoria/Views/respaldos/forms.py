from django import forms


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
            # Validar que el archivo no esté vacío
            if archivo.size == 0:
                raise forms.ValidationError(
                    '⚠️ El archivo seleccionado está vacío (0 bytes). '
                    'Por favor seleccione un archivo de respaldo válido.'
                )

            nombre = archivo.name.lower()
            if nombre.endswith('.sql'):
                raise forms.ValidationError(
                    'Este archivo parece ser un SQL sin encriptar. '
                    'Solo se permiten archivos encriptados (.encrypted)'
                )
            max_size = 500 * 1024 * 1024
            if archivo.size > max_size:
                raise forms.ValidationError('El archivo es demasiado grande. Tamaño máximo: 500MB')

            # Validar tamaño mínimo razonable (al menos 100 bytes para un archivo encriptado válido)
            if archivo.size < 100:
                raise forms.ValidationError(
                    f'El archivo es demasiado pequeño ({archivo.size} bytes). '
                    'No parece ser un archivo de respaldo encriptado válido.'
                )
        return archivo

    def clean_password_desencriptacion(self):
        password = self.cleaned_data.get('password_desencriptacion')
        if not password or len(password) < 8:
            raise forms.ValidationError('La contraseña debe tener al menos 8 caracteres')
        return password


class RestaurarRespaldoForm(forms.Form):
    respaldo_id = forms.IntegerField(widget=forms.HiddenInput(), required=True)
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
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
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
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    def clean_confirmacion_texto(self):
        confirmacion = self.cleaned_data.get('confirmacion_texto', '').strip().upper()
        if confirmacion != 'CONFIRMAR':
            raise forms.ValidationError('Debe escribir exactamente "CONFIRMAR" para confirmar la restauración')
        return confirmacion

