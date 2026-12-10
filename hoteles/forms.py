
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Huesped, Habitacion, Reserva



class RegistroForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=150,
        label='Nombre',
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Tu nombre',
        })
    )

    last_name = forms.CharField(
        max_length=150,
        label='Apellido',
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Tu apellido',
        })
    )

    email = forms.EmailField(
        label='Correo electrónico',
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'correo@ejemplo.com',
        })
    )

    class Meta(UserCreationForm.Meta):
        fields = ('username', 'first_name', 'last_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['username'].max_length = 50
        self.fields['username'].label = 'Nombre de usuario'
        self.fields['username'].help_text = (
            'Máximo 50 caracteres (letras, números o @/./+/-/_).'
        )
        self.fields['username'].widget.attrs.update({
            'maxlength': '50',
            'placeholder': 'Nombre de usuario',
        })

        self.fields['password1'].label = 'Contraseña'
        self.fields['password1'].help_text = (
            'Mínimo 8 caracteres. Evita claves comunes o solo números.'
        )
        self.fields['password1'].widget.attrs.update({
            'placeholder': 'Contraseña',
        })

        self.fields['password2'].label = 'Confirmar contraseña'
        self.fields['password2'].help_text = 'Repite la misma contraseña.'
        self.fields['password2'].widget.attrs.update({
            'placeholder': 'Confirmar contraseña',
        })

    def save(self, commit=True):
        usuario = super().save(commit=False)

        # Los registros públicos nunca reciben privilegios administrativos.
        usuario.is_active = True
        usuario.is_staff = False
        usuario.is_superuser = False

        if commit:
            usuario.save()

        return usuario


class ReservaForm(forms.ModelForm):

    class Meta:
        model = Reserva
        fields = [
            'huesped',
            'habitacion',
            'fecha_inicio',
            'fecha_fin',
            'estado',
        ]

        widgets = {
            'fecha_inicio': forms.DateInput(attrs={
                'type': 'date'
            }),
            'fecha_fin': forms.DateInput(attrs={
                'type': 'date'
            }),
        }

        labels = {
            'huesped': 'Huésped',
            'habitacion': 'Habitación',
            'fecha_inicio': 'Fecha de entrada',
            'fecha_fin': 'Fecha de salida',
            'estado': 'Estado de la reserva',
        }

    def clean(self):
        cleaned_data = super().clean()

        habitacion = cleaned_data.get('habitacion')
        fecha_inicio = cleaned_data.get('fecha_inicio')
        fecha_fin = cleaned_data.get('fecha_fin')

        # Validar fechas
        if fecha_inicio and fecha_fin:
            if fecha_inicio >= fecha_fin:
                self.add_error(
                    'fecha_fin',
                    'La salida debe ser posterior a la entrada.'
                )

        # Validar disponibilidad
        if habitacion and fecha_inicio and fecha_fin:
            reservas = Reserva.objects.filter(
                habitacion=habitacion,
                fecha_inicio__lt=fecha_fin,
                fecha_fin__gt=fecha_inicio,
            ).exclude(estado='CAN')

            if self.instance.pk:
                reservas = reservas.exclude(pk=self.instance.pk)

            if reservas.exists():
                self.add_error(
                    'habitacion',
                    'Esta habitación ya tiene una reserva para esas fechas.'
                )

        return cleaned_data

class ReservaAventureroForm(ReservaForm):

    class Meta(ReservaForm.Meta):
        fields = [
            'habitacion',
            'fecha_inicio',
            'fecha_fin',
        ]

    def __init__(self, *args, hotel=None, **kwargs):
        super().__init__(*args, **kwargs)

        # habitaciones disponibles
        habitaciones = Habitacion.objects.filter(
            estado='DIS',
            hotel__activo=True
        )

        # filtrar por hotel
        if hotel is not None:
            habitaciones = habitaciones.filter(hotel=hotel)
        else:
            habitaciones = habitaciones.none()

        self.fields['habitacion'].queryset = habitaciones

class HuespedAventureroForm(forms.ModelForm):

    class Meta:
        model = Huesped
        fields = [
            'nombre',
            'apellido',
            'documento_identidad',
            'email',
            'telefono',
        ]

        labels = {
            'nombre': 'Nombre',
            'apellido': 'Apellido',
            'documento_identidad': 'Documento de identidad',
            'email': 'Correo electrónico',
            'telefono': 'Teléfono',
        }

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario
        self.huesped_existente = None

    def clean_documento_identidad(self):
        documento = self.cleaned_data['documento_identidad']

        # buscar huesped existente
        huesped = Huesped.objects.filter(
            documento_identidad=documento
        ).first()

        if huesped:
            # comprobar reservas propias
            autorizado = Reserva.objects.filter(
                huesped=huesped,
                usuario_creador=self.usuario
            ).exists()

            if not autorizado:
                raise forms.ValidationError(
                    'No se puede utilizar este documento de identidad.'
                )

            self.huesped_existente = huesped

        return documento

    def validate_unique(self):
        if self.huesped_existente is None:
            super().validate_unique()

    def save(self, commit=True):
        # reutilizar huesped registrado
        if self.huesped_existente is not None:
            return self.huesped_existente

        return super().save(commit=commit)