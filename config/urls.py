from django.contrib import admin
from django.urls import path
from bienestar import api
from bienestar.views import pagina

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", pagina, {"apartado": "inicio"}, name="inicio"),
    path("estres/", pagina, {"apartado": "estres"}, name="estres"),
    path("descanso/", pagina, {"apartado": "descanso"}, name="descanso"),
    path("tecnicas/", pagina, {"apartado": "tecnicas"}, name="tecnicas"),
    path("habitos/", pagina, {"apartado": "habitos"}, name="habitos"),
    path("diario/", pagina, {"apartado": "diario"}, name="diario"),
    path("api/registro/", api.registro, name="api_registro"),
    path("confirmar-correo/<str:token>/", api.confirmar_correo, name="confirmar_correo"),
    path("api/iniciar-sesion/", api.iniciar_sesion, name="api_iniciar_sesion"),
    path("api/cerrar-sesion/", api.cerrar_sesion, name="api_cerrar_sesion"),
    path("api/perfil/", api.perfil, name="api_perfil"),
]
