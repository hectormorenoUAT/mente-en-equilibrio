from django.contrib import admin

from .models import PerfilUsuario


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ("user", "mood", "activities", "reflections", "dark_mode", "updated_at")
    search_fields = ("user__username", "user__email", "user__first_name")
    readonly_fields = ("created_at", "updated_at")

from .models import HistorialBienestar


@admin.register(HistorialBienestar)
class HistorialBienestarAdmin(admin.ModelAdmin):
    list_display = ("user", "tipo", "descripcion", "estado", "fecha")
    list_filter = ("tipo", "estado", "fecha")
    search_fields = ("user__username", "descripcion", "detalle")
    readonly_fields = ("fecha",)
