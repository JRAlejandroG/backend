from django.contrib import admin
from django.urls import include, path
from hoteles import views

from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework.permissions import IsAdminUser


# documentacion de la API
vista_esquema = get_schema_view(
    openapi.Info(
        title='API LaManchaland Hotel',
        default_version='v1.0.0',
        description='Sistema de gestion de hoteles, habitaciones, huespedes y reservas de LaManchaland Hotel.',
        contact=openapi.Contact(
            name='LaManchaland Hotel'
        ),
    ),
    public=True,
    permission_classes=[IsAdminUser],
)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('hoteles/', include('hoteles.url')),

    # documentacion
    path('swagger/', vista_esquema.with_ui('swagger'), name='swagger'),
    path('redoc/', vista_esquema.with_ui('redoc'), name='redoc'),
]


# error 404
handler404 = 'hoteles.views.pagina_no_encontrada'

# error 403
handler403 = 'hoteles.views.acceso_prohibido'