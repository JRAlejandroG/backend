from django.urls import path, include
from rest_framework import routers
from hoteles import views
from django.contrib.auth import views as auth_views

enrutador = routers.DefaultRouter()

enrutador.register(r'hotel', views.HotelViewSet)
enrutador.register(r'habitaciones', views.HabitacionViewSet)
enrutador.register(r'reservas', views.ReservaViewSet)
enrutador.register(r'huespedes', views.HuespedViewSet)

urlpatterns = [
    path('api/', include(enrutador.urls)),


    # Hoteles
    path('consulta/', views.HotelConsultaView.as_view(), name='consulta_hoteles'),  
    path('lista/', views.HotellistView.as_view(), name='lista_hoteles'),
    path('crear/', views.HotelCreateView.as_view(), name='crear_hotel'),
    path('editar/<int:pk>/', views.HotelUpdateView.as_view(), name='editar_hotel'),
    path('cambiar-estado/<int:pk>/', views.cambiar_estado_hotel, name='cambiar_estado_hotel'),
    path('reservas/aventurero/', views.reserva_aventurero, name='reserva_aventurero'),
    
    # Gestion del hotel
    path('gestion/<int:pk>/', views.gestion_hotel, name='gestion_hotel'),

    # Habitaciones
    path('gestion/<int:pk>/habitacion/crear/', views.HabitacionCreateView.as_view(), name='crear_habitacion'),
    path('habitacion/<int:pk>/editar/', views.HabitacionUpdateView.as_view(), name='editar_habitacion'),
    path('habitacion/<int:pk>/eliminar/', views.HabitacionDeleteView.as_view(), name='eliminar_habitacion'),

    # cuenta de usuario
    path('cuenta/', include('django.contrib.auth.urls')),
    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('registro/', views.registro, name='register'),

    # Gestion de huespedes
    path('huespedes/gestion/', views.HuespedListView.as_view(), name='lista_huespedes'),
    path('huespedes/gestion/crear/', views.HuespedCreateView.as_view(), name='crear_huesped'),
    path('huespedes/gestion/<int:pk>/editar/', views.HuespedUpdateView.as_view(), name='editar_huesped'),
    path('huespedes/gestion/<int:pk>/eliminar/', views.HuespedDeleteView.as_view(), name='eliminar_huesped'),    

    # Gestion de reservas
    path('reservas/gestion/', views.ReservaListView.as_view(), name='lista_reservas'),
    path('reservas/gestion/crear/', views.ReservaCreateView.as_view(), name='crear_reserva'),
    path('reservas/gestion/<int:pk>/editar/', views.ReservaUpdateView.as_view(), name='editar_reserva'),
    path(
    'reservas/<int:pk>/estado/',
    views.cambiar_estado_reserva,
    name='cambiar_estado_reserva'
),

# Gestion de grupos
path('grupos/', views.GrupoListView.as_view(), name='lista_grupos'),
path('grupos/crear/', views.GrupoCreateView.as_view(), name='crear_grupo'),
path('grupos/<int:pk>/editar/', views.GrupoUpdateView.as_view(), name='editar_grupo'),
path('grupos/<int:pk>/eliminar/', views.GrupoDeleteView.as_view(), name='eliminar_grupo'),
]