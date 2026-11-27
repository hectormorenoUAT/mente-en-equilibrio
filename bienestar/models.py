from django.conf import settings
from django.db import models


def habitos_iniciales():
    return [False, False, False, False, False]


class PerfilUsuario(models.Model):
    """Datos de bienestar asociados a una cuenta del sistema de Django."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil_bienestar",
    )
    mood = models.CharField("estado de ánimo", max_length=30, blank=True)
    habits = models.JSONField("hábitos completados", default=habitos_iniciales)
    activities = models.PositiveIntegerField("actividades", default=0)
    reflections = models.PositiveIntegerField("reflexiones", default=0)
    diary = models.TextField("diario personal", blank=True)
    mental_reflection = models.TextField("reflexión personal", blank=True)
    chosen_habit = models.CharField("hábito elegido", max_length=200, blank=True)
    dark_mode = models.BooleanField("tema oscuro", default=False)
    created_at = models.DateTimeField("fecha de creación", auto_now_add=True)
    updated_at = models.DateTimeField("última actualización", auto_now=True)

    class Meta:
        verbose_name = "perfil de bienestar"
        verbose_name_plural = "perfiles de bienestar"

    def __str__(self):
        return f"Perfil de {self.user.username}"


class HistorialBienestar(models.Model):
    """Registro cronológico de acciones y datos de bienestar de cada usuario."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="historial_bienestar",
        verbose_name="usuario",
    )
    tipo = models.CharField("tipo de registro", max_length=40)
    descripcion = models.CharField("descripción", max_length=250)
    estado = models.CharField("estado", max_length=40, blank=True)
    detalle = models.TextField("detalle", blank=True)
    fecha = models.DateTimeField("fecha y hora", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "registro de bienestar"
        verbose_name_plural = "historial de bienestar"
        ordering = ["-fecha", "-id"]

    def __str__(self):
        return f"{self.user.username} | {self.tipo} | {self.descripcion}"
