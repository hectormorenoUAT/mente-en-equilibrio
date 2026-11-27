from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def migrar_datos_existentes(apps, schema_editor):
    Perfil = apps.get_model("bienestar", "PerfilUsuario")
    Historial = apps.get_model("bienestar", "HistorialBienestar")

    nombres = [
        "Tomé suficiente agua",
        "Hice una pausa",
        "Me moví durante el día",
        "Tuve un momento sin pantallas",
        "Me preparé para descansar",
    ]

    for perfil in Perfil.objects.select_related("user").iterator():
        usuario = perfil.user
        registros = []

        mood = (perfil.mood or "").strip()

        if mood:
            registros.append(
                Historial(
                    user_id=usuario.pk,
                    tipo="Estado de ánimo",
                    descripcion=mood.capitalize(),
                    estado="Registrado",
                )
            )

        for i, valor in enumerate(perfil.habits or []):
            if i < len(nombres) and valor is True:
                registros.append(
                    Historial(
                        user_id=usuario.pk,
                        tipo="Hábito",
                        descripcion=nombres[i],
                        estado="Completado",
                    )
                )

        if (perfil.diary or "").strip():
            registros.append(
                Historial(
                    user_id=usuario.pk,
                    tipo="Diario",
                    descripcion="Entrada del diario personal",
                    estado="Guardado",
                    detalle=perfil.diary,
                )
            )

        if (perfil.mental_reflection or "").strip():
            registros.append(
                Historial(
                    user_id=usuario.pk,
                    tipo="Reflexión",
                    descripcion="Reflexión personal",
                    estado="Guardada",
                    detalle=perfil.mental_reflection,
                )
            )

        if (perfil.chosen_habit or "").strip():
            registros.append(
                Historial(
                    user_id=usuario.pk,
                    tipo="Objetivo",
                    descripcion=perfil.chosen_habit,
                    estado="Elegido",
                )
            )

        if registros:
            Historial.objects.bulk_create(registros)


def crear_vista_legible(apps, schema_editor):
    Historial = apps.get_model("bienestar", "HistorialBienestar")
    Usuario = apps.get_model(*settings.AUTH_USER_MODEL.split("."))

    q = schema_editor.quote_name

    tabla_historial = q(Historial._meta.db_table)
    tabla_usuario = q(Usuario._meta.db_table)

    campo_usuario = q(Usuario._meta.pk.column)
    campo_username = q(Usuario._meta.get_field("username").column)

    campo_id_usuario = q(
        Historial._meta.get_field("user").column
    )

    sql = f"""
        CREATE VIEW bienestar_historial_legible AS
        SELECT
            u.{campo_username} AS usuario,
            h.tipo AS tipo,
            h.descripcion AS descripcion,
            h.estado AS estado,
            h.detalle AS detalle,
            h.fecha AS fecha_hora
        FROM {tabla_historial} h
        INNER JOIN {tabla_usuario} u
            ON u.{campo_usuario} = h.{campo_id_usuario}
    """

    with schema_editor.connection.cursor() as cursor:
        cursor.execute(sql)


def eliminar_vista_legible(apps, schema_editor):
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            "DROP VIEW IF EXISTS bienestar_historial_legible"
        )


class Migration(migrations.Migration):

    dependencies = [
        ("bienestar", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="HistorialBienestar",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "tipo",
                    models.CharField(
                        max_length=40,
                        verbose_name="tipo de registro",
                    ),
                ),
                (
                    "descripcion",
                    models.CharField(
                        max_length=250,
                        verbose_name="descripción",
                    ),
                ),
                (
                    "estado",
                    models.CharField(
                        blank=True,
                        max_length=40,
                        verbose_name="estado",
                    ),
                ),
                (
                    "detalle",
                    models.TextField(
                        blank=True,
                        verbose_name="detalle",
                    ),
                ),
                (
                    "fecha",
                    models.DateTimeField(
                        auto_now_add=True,
                        db_index=True,
                        verbose_name="fecha y hora",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="historial_bienestar",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="usuario",
                    ),
                ),
            ],
            options={
                "verbose_name": "registro de bienestar",
                "verbose_name_plural": "historial de bienestar",
                "ordering": ["-fecha", "-id"],
            },
        ),
        migrations.RunPython(
            migrar_datos_existentes,
            migrations.RunPython.noop,
        ),
        migrations.RunPython(
            crear_vista_legible,
            eliminar_vista_legible,
        ),
    ]