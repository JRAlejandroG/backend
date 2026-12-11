from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse
from django.views.decorators.http import require_POST
from rest_framework import viewsets
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.models import Group
from .forms import (
    RegistroForm,
    ReservaForm,
    ReservaAventureroForm,
    HuespedAventureroForm,
    GrupoForm
)
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
    UserPassesTestMixin
)
from django.contrib.auth.decorators import login_required, permission_required
from rest_framework.permissions import BasePermission, DjangoModelPermissions
from rest_framework.authentication import SessionAuthentication
from django.db import transaction

from .models import Hotel, Habitacion, Huesped, Reserva

from .serializer import (
    HotelSerializer,
    HabitacionSerializer,
    HuespedSerializer,
    ReservaSerializer
)


@login_required
def home(request):
    return render(request, 'hoteles/index.html')


def pagina_no_encontrada(request, exception):
    return render(request, 'hoteles/404.html', status=404)

def acceso_prohibido(request, exception):

    rol = 'Visitante'

    if request.user.is_authenticated:

        if request.user.is_superuser:
            rol = 'Administradora Sancho'
        else:
            grupos = list(
                request.user.groups.exclude(
                    name='Aventurero'
                ).values_list('name', flat=True)
            )

            rol = ', '.join(grupos) if grupos else 'Aventurero'

    return render(request, 'hoteles/403.html', {
        'rol': rol
    }, status=403)

# acceso rechazado por csrf
def acceso_forastero(request, reason=""):
    return render(request, 'hoteles/403_forastero.html', status=403)

class PermisosAPI(DjangoModelPermissions):
    perms_map = {
        **DjangoModelPermissions.perms_map,
        'GET': ['%(app_label)s.view_%(model_name)s'],
        'HEAD': ['%(app_label)s.view_%(model_name)s'],
    }


class SoloSuperusuario(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.is_superuser)


class HotelViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication]
    permission_classes = [SoloSuperusuario, PermisosAPI]
    queryset = Hotel.objects.all()
    serializer_class = HotelSerializer



class HabitacionViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication]
    permission_classes = [SoloSuperusuario, PermisosAPI]
    queryset = Habitacion.objects.all()
    serializer_class = HabitacionSerializer


class ReservaViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication]
    permission_classes = [SoloSuperusuario, PermisosAPI]
    queryset = Reserva.objects.all()
    serializer_class = ReservaSerializer


class HuespedViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication]
    permission_classes = [SoloSuperusuario, PermisosAPI]
    queryset = Huesped.objects.all()
    serializer_class = HuespedSerializer


class HotellistView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    permission_required = 'hoteles.view_hotel'
    model = Hotel
    template_name = 'hoteles/lista_hoteles.html'
    context_object_name = 'hoteles'
    queryset = Hotel.objects.all()

    
class HotelConsultaView(LoginRequiredMixin, ListView):
    model = Hotel
    template_name = 'hoteles/consulta_hoteles.html'
    context_object_name = 'hoteles'
    queryset = Hotel.objects.filter(activo=True)



class HotelCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    permission_required = 'hoteles.add_hotel'
    model = Hotel
    template_name = 'hoteles/crear_hotel.html'
    fields = [
        'nombre',
        'direccion',
        'categoria_estrellas',
        'telefono',
        'email_contacto',
        'descripcion',
    ]
    success_url = '/hoteles/lista/'


class HotelUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    permission_required = 'hoteles.change_hotel'
    model = Hotel
    template_name = 'hoteles/editar_hotel.html'
    fields = [
        'nombre',
        'direccion',
        'categoria_estrellas',
        'telefono',
        'email_contacto',
        'descripcion',
    ]
    success_url = '/hoteles/lista/'

@login_required
@permission_required('hoteles.change_hotel', raise_exception=True)
@require_POST
def cambiar_estado_hotel(request, pk):
    hotel = get_object_or_404(Hotel, pk=pk)
    hotel.activo = not hotel.activo
    hotel.save()

    return redirect('lista_hoteles')

@login_required
@permission_required(('hoteles.view_hotel', 'hoteles.view_habitacion'), raise_exception=True)
def gestion_hotel(request, pk):
    hotel = get_object_or_404(Hotel, pk=pk)

    habitaciones = hotel.habitaciones.all().order_by('-piso', 'numero')

    pisos = {}
    for habitacion in habitaciones:
        pisos.setdefault(habitacion.piso, []).append(habitacion)

    return render(request, 'hoteles/gestion_hotel.html', {
        'hotel': hotel,
        'pisos': pisos,
    })


class HabitacionCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    permission_required = 'hoteles.add_habitacion'
    model = Habitacion
    template_name = 'hoteles/crear_habitacion.html'
    fields = [
        'numero',
        'piso',
        'tipo',
        'estado',
        'capacidad_personas',
        'precio_por_noche',
        'detalles',
    ]

    def form_valid(self, form):
        hotel = get_object_or_404(Hotel, pk=self.kwargs['pk'])
        form.instance.hotel = hotel
        form.instance.disponible = form.instance.estado == 'DIS'
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('gestion_hotel', kwargs={'pk': self.kwargs['pk']})


class HabitacionUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    permission_required = 'hoteles.change_habitacion'
    model = Habitacion
    template_name = 'hoteles/editar_habitacion.html'
    fields = [
        'numero',
        'piso',
        'tipo',
        'estado',
        'capacidad_personas',
        'precio_por_noche',
        'detalles',
    ]

    def form_valid(self, form):
        form.instance.disponible = form.instance.estado == 'DIS'
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('gestion_hotel', kwargs={
            'pk': self.object.hotel.pk
        })


class HabitacionDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    permission_required = 'hoteles.delete_habitacion'
    model = Habitacion
    template_name = 'hoteles/eliminar_habitacion.html'

    def get_success_url(self):
        return reverse('gestion_hotel', kwargs={
            'pk': self.object.hotel.pk
        })  


def registro(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST)

        if form.is_valid():
            usuario = form.save()

            # Obtener o crear el grupo Aventurero
            aventureros, _ = Group.objects.get_or_create(
                name='Aventurero'
            )

            # Asignar el grupo al nuevo usuario
            usuario.groups.add(aventureros)

            # Iniciar sesión automáticamente
            login(request, usuario)

            messages.success(
                request,
                '¡Bienvenido a LaManchaland, Aventurero!'
            )

            return redirect('home')

    else:
        form = RegistroForm()

    return render(request, 'registration/registro.html', {
        'form': form
    })

class HuespedListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    permission_required = 'hoteles.view_huesped'
    model = Huesped
    template_name = 'hoteles/lista_huespedes.html'
    context_object_name = 'huespedes'
    queryset = Huesped.objects.all().order_by('-created_at')


class HuespedCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    permission_required = 'hoteles.add_huesped'
    model = Huesped
    template_name = 'hoteles/crear_huesped.html'
    fields = ['nombre', 'apellido', 'documento_identidad', 'email', 'telefono']
    success_url = '/hoteles/huespedes/gestion/'


class HuespedUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    permission_required = 'hoteles.change_huesped'
    model = Huesped
    template_name = 'hoteles/editar_huesped.html'
    fields = ['nombre', 'apellido', 'documento_identidad', 'email', 'telefono']
    success_url = '/hoteles/huespedes/gestion/'



class HuespedDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    permission_required = 'hoteles.delete_huesped'
    model = Huesped
    template_name = 'hoteles/eliminar_huesped.html'
    success_url = '/hoteles/huespedes/gestion/'

    def form_valid(self, form):
        from django.contrib import messages
        from django.db.models import ProtectedError

        try:
            respuesta = super().form_valid(form)
            messages.success(self.request, 'Huésped eliminado correctamente.')
            return respuesta

        except ProtectedError:
            messages.error(
                self.request,
                'No se puede eliminar este huésped porque tiene reservas asociadas.'
            )
            return redirect(self.success_url)

#reservas

class ReservaListView(LoginRequiredMixin, ListView):
    model = Reserva
    template_name = 'hoteles/lista_reservas.html'
    context_object_name = 'reservas'

    def get_queryset(self):
        reservas = Reserva.objects.select_related(
            'huesped',
            'habitacion',
            'habitacion__hotel'
        ).order_by('-created_at')

        if self.request.user.has_perm('hoteles.view_reserva'):
            return reservas

        return reservas.filter(
            usuario_creador=self.request.user
        )

class ReservaCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    permission_required = 'hoteles.add_reserva'
    model = Reserva
    form_class = ReservaForm
    template_name = 'hoteles/crear_reserva.html'
    success_url = '/hoteles/reservas/gestion/'

    def form_valid(self, form):
        reserva = form.save(commit=False)
        reserva.usuario_creador = self.request.user
        noches = (reserva.fecha_fin - reserva.fecha_inicio).days
        reserva.total_pago = noches * reserva.habitacion.precio_por_noche
        reserva.save()
        return redirect(self.success_url)


class ReservaUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    permission_required = 'hoteles.change_reserva'
    model = Reserva
    form_class = ReservaForm
    template_name = 'hoteles/editar_reserva.html'
    success_url = '/hoteles/reservas/gestion/'

    def get_queryset(self):
        return Reserva.objects.all()

    def form_valid(self, form):
        reserva = form.save(commit=False)

        noches = (reserva.fecha_fin - reserva.fecha_inicio).days
        reserva.total_pago = noches * reserva.habitacion.precio_por_noche

        reserva.save()

        return redirect(self.success_url)

@login_required
def reserva_aventurero(request):

    # obtener hotel seleccionado
    hotel_id = request.GET.get('hotel')

    if not hotel_id or not hotel_id.isdecimal():
        return redirect('consulta_hoteles')

    hotel = get_object_or_404(
        Hotel,
        pk=hotel_id,
        activo=True
    )

    if request.method == 'POST':

        form_reserva = ReservaAventureroForm(
            request.POST,
            hotel=hotel
        )

        form_huesped = HuespedAventureroForm(
            request.POST,
            usuario=request.user
        )

        if form_reserva.is_valid() and form_huesped.is_valid():

            with transaction.atomic():

                # registrar huesped
                huesped = form_huesped.save()

                # crear reserva
                reserva = form_reserva.save(commit=False)
                reserva.huesped = huesped
                reserva.usuario_creador = request.user
                reserva.estado = 'PEN'

                # calcular total
                noches = (reserva.fecha_fin - reserva.fecha_inicio).days
                reserva.total_pago = noches * reserva.habitacion.precio_por_noche

                reserva.save()

            messages.success(
                request,
                '¡Vuestra reserva ha sido registrada, noble aventurero!'
            )

            return redirect('lista_reservas')

    else:

        form_reserva = ReservaAventureroForm(hotel=hotel)

        form_huesped = HuespedAventureroForm(
            usuario=request.user,
            initial={
                'nombre': request.user.first_name,
                'apellido': request.user.last_name,
                'email': request.user.email,
            }
        )

    return render(request, 'hoteles/reserva_aventurero.html', {
        'form_reserva': form_reserva,
        'form_huesped': form_huesped,
        'hotel': hotel,
    })

@login_required
@permission_required('hoteles.change_reserva', raise_exception=True)
@require_POST
def cambiar_estado_reserva(request, pk):

    nuevo_estado = request.POST.get('estado')

    # validar estado
    if nuevo_estado not in ['CON', 'CAN']:
        messages.error(request, 'Estado no válido.')
        return redirect('lista_reservas')

    # actualizar reserva pendiente
    actualizada = Reserva.objects.filter(
        pk=pk,
        estado='PEN'
    ).update(estado=nuevo_estado)

    if not actualizada:
        messages.error(request, 'La reserva ya no está pendiente.')
        return redirect('lista_reservas')

    if nuevo_estado == 'CON':
        messages.success(
            request,
            '¡La estancia del noble aventurero ha sido aprobada!'
        )
    else:
        messages.success(
            request,
            '¡La solicitud del aventurero ha sido rechazada!'
        )

    return redirect('lista_reservas')   

# acceso exclusivo de administradores
class AdminGrupoMixin(LoginRequiredMixin, UserPassesTestMixin):

    def test_func(self):
        return self.request.user.is_superuser


# listar grupos
class GrupoListView(AdminGrupoMixin, ListView):
    model = Group
    template_name = 'hoteles/lista_grupos.html'
    context_object_name = 'grupos'
    ordering = ['name']


# crear grupo
class GrupoCreateView(AdminGrupoMixin, CreateView):
    model = Group
    form_class = GrupoForm
    template_name = 'hoteles/crear_grupo.html'

    def get_success_url(self):
        return reverse('lista_grupos')


# editar grupo
class GrupoUpdateView(AdminGrupoMixin, UpdateView):
    model = Group
    form_class = GrupoForm
    template_name = 'hoteles/editar_grupo.html'

    def get_success_url(self):
        return reverse('lista_grupos')


# eliminar grupo
class GrupoDeleteView(AdminGrupoMixin, DeleteView):
    model = Group
    template_name = 'hoteles/eliminar_grupo.html'

    def get_success_url(self):
        return reverse('lista_grupos')

    def form_valid(self, form):

        # proteger grupos principales
        if self.object.name in ['Aventurero', 'Administradora Sancho']:
            messages.error(
                self.request,
                'No se pueden eliminar los grupos principales.'
            )
            return redirect('lista_grupos')

        return super().form_valid(form)