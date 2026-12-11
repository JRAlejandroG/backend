from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Huesped, Habitacion, Reserva
from django.contrib.auth.models import Group, Permission
from django.contrib.auth import get_user_model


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
    model = get_user_model()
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

# traducir permisos
class PermisoChoiceField(forms.ModelMultipleChoiceField):

    def label_from_instance(self, permiso):

        acciones = {
            'add': 'Crear',
            'change': 'Editar',
            'delete': 'Eliminar',
            'view': 'Consultar',
        }

        modelos = {
            'hotel': 'hoteles',
            'habitacion': 'habitaciones',
            'huesped': 'huéspedes',
            'reserva': 'reservas',
        }

        accion = permiso.codename.split('_', 1)[0]
        modelo = permiso.content_type.model

        return (
            f'{acciones.get(accion, accion)} '
            f'{modelos.get(modelo, modelo)}'
        )


class GrupoForm(forms.ModelForm):

    permissions = PermisoChoiceField(
        queryset=Permission.objects.filter(
            content_type__app_label='hoteles'
        ).order_by('content_type__model', 'codename'),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label='Permisos'
    )

    usuarios = forms.ModelMultipleChoiceField(
        queryset=get_user_model().objects.filter(
            is_superuser=False,
            is_staff=False
        ).order_by('username'),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label='Integrantes del grupo'
    )

    class Meta:
        model = Group
        fields = [
            'name',
            'permissions',
            'usuarios',
        ]

        labels = {
            'name': 'Nombre del grupo',
        }

        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'Nombre del grupo',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # cargar integrantes
        if self.instance.pk:
            self.fields['usuarios'].initial = (
                self.instance.user_set.filter(
                    is_superuser=False,
                    is_staff=False
                )
            )

        # proteger grupos principales
        if self.instance.pk and self.instance.name in [
            'Aventurero',
            'Administradora Sancho'
        ]:
            self.fields['name'].disabled = True
            self.fields['permissions'].disabled = True
            self.fields['usuarios'].disabled = True

        # agrupar permisos por modelo
    def permisos_agrupados(self):

        categorias = {
            'hotel': 'Hoteles',
            'habitacion': 'Habitaciones',
            'huesped': 'Huéspedes',
            'reserva': 'Reservas',
        }

        orden = {
            'view': 0,
            'add': 1,
            'change': 2,
            'delete': 3,
        }

        opciones = {
            str(opcion.data['value']): opcion
            for opcion in self['permissions']
        }

        grupos = []

        for modelo, nombre in categorias.items():

            permisos = self.fields['permissions'].queryset.filter(
                content_type__model=modelo
            )

            permisos = sorted(
                permisos,
                key=lambda p: orden.get(
                    p.codename.split('_', 1)[0], 99
                )
            )

            grupos.append({
                'nombre': nombre,
                'permisos': [
                    opciones[str(permiso.pk)]
                    for permiso in permisos
                ],
            })

        return grupos

    def save(self, commit=True):
        grupo = super().save(commit=commit)

        if commit:
            # conservar administradores
            administradores = grupo.user_set.filter(
                is_superuser=True
            )

            protegidos = grupo.user_set.filter(
                is_staff=True
            )

            integrantes = set(self.cleaned_data['usuarios'])
            integrantes.update(administradores)
            integrantes.update(protegidos)

            # actualizar integrantes
            grupo.user_set.set(integrantes)

        return grupo    