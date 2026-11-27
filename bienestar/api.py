import json
import logging
import os
import urllib.request

from django.contrib.auth import (
    authenticate,
    get_user_model,
    login,
    logout,
    password_validation,
)
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.signing import BadSignature, SignatureExpired, dumps, loads
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from .models import HistorialBienestar, PerfilUsuario

User = get_user_model()


def enviar_correo_brevo(destinatario, asunto, mensaje):
    api_key = os.environ.get("BREVO_API_KEY")

    if not api_key:
        raise RuntimeError("No está configurada BREVO_API_KEY.")

    payload = json.dumps({
        "sender": {
            "name": "Mente en Equilibrio",
            "email": "soportementeenequilibrio@gmail.com",
        },
        "to": [
            {"email": destinatario}
        ],
        "subject": asunto,
        "textContent": mensaje,
    }).encode("utf-8")

    solicitud = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=payload,
        headers={
            "api-key": api_key,
            "accept": "application/json",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(solicitud, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def _json_body(request):
    try:
        data = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None

    return data if isinstance(data, dict) else None


def _error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def _usuario_json(user, perfil):
    return {
        "name": user.get_full_name() or user.username,
        "username": user.username,
        "email": user.email,
        "mood": perfil.mood,
        "habits": perfil.habits,
        "activities": perfil.activities,
        "reflections": perfil.reflections,
        "diary": perfil.diary,
        "mentalReflection": perfil.mental_reflection,
        "chosenHabit": perfil.chosen_habit,
        "darkMode": perfil.dark_mode,
    }


@require_POST
def registro(request):
    data = _json_body(request)

    if data is None:
        return _error("La solicitud debe contener JSON válido.")

    name = str(data.get("name", "")).strip()
    username = str(data.get("username", "")).strip().lower()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not name or not username or not email or not isinstance(password, str):
        return _error("Completa todos los campos.")

    if len(username) < 3:
        return _error("El usuario debe tener al menos 3 caracteres.")

    if len(name) > 150 or len(username) > 150 or len(email) > 254:
        return _error("Uno de los campos excede la longitud permitida.")

    if User.objects.filter(username__iexact=username).exists():
        return _error("Ese usuario ya existe.", 409)

    if User.objects.filter(email__iexact=email).exists():
        return _error("Ese correo ya está registrado.", 409)

    candidate = User(
        username=username,
        email=email,
        first_name=name,
    )

    try:
        candidate.full_clean(
            exclude=["password", "last_login", "date_joined"]
        )
    except ValidationError as exc:
        messages = [
            message
            for values in exc.message_dict.values()
            for message in values
        ]

        return _error(
            messages[0] if messages else "Revisa los datos de la cuenta."
        )

    try:
        password_validation.validate_password(password, candidate)
    except ValidationError as exc:
        return _error(
            exc.messages[0] if exc.messages else "La contraseña no es válida."
        )

    try:
        with transaction.atomic():
            candidate.set_password(password)
            candidate.is_active = False
            candidate.save()
            PerfilUsuario.objects.create(user=candidate)

    except IntegrityError:
        return _error("El usuario o el correo ya están registrados.", 409)

    token = dumps(
        {"user_id": candidate.pk, "email": candidate.email},
        salt="bienestar.email.verification",
    )

    confirmation_url = request.build_absolute_uri(
        reverse("confirmar_correo", kwargs={"token": token})
    )

    try:
        enviar_correo_brevo(
            destinatario=candidate.email,
            asunto="Confirma tu correo | Mente en Equilibrio",
            mensaje=(
                f"Hola {candidate.first_name or candidate.username},\n\n"
                "Gracias por registrarte en Mente en Equilibrio. "
                "Para activar tu cuenta, abre este enlace "
                "(válido durante 24 horas):\n\n"
                f"{confirmation_url}\n\n"
                "Si no solicitaste esta cuenta, puedes ignorar este mensaje."
            ),
        )

    except Exception:
        logging.getLogger("bienestar.email").exception(
            "Fallo al enviar correo mediante Brevo: %s",
            candidate.email,
        )

        candidate.delete()

        return _error(
            "No se pudo enviar el correo de verificación. Inténtalo más tarde.",
            503,
        )

    return JsonResponse(
        {
            "message": (
                "Cuenta creada. Revisa tu correo y confirma tu dirección "
                "para activar tu cuenta."
            )
        },
        status=201,
    )


def confirmar_correo(request, token):
    try:
        payload = loads(
            token,
            salt="bienestar.email.verification",
            max_age=60 * 60 * 24,
        )

        user = User.objects.get(
            pk=payload["user_id"],
            email__iexact=payload["email"],
        )

    except (
        BadSignature,
        SignatureExpired,
        KeyError,
        TypeError,
        ValueError,
        User.DoesNotExist,
    ):
        return HttpResponse(
            "<h1>Enlace no válido o vencido</h1>"
            "<p>Solicita un nuevo registro o contacta al administrador.</p>",
            status=400,
        )

    if not user.is_active:
        user.is_active = True
        user.save(update_fields=["is_active"])

        message = (
            "¡Correo verificado! Tu cuenta ya está activada. "
            "Ya puedes iniciar sesión."
        )
    else:
        message = "Tu correo ya estaba verificado. Ya puedes iniciar sesión."

    return HttpResponse(
        "<!doctype html><html lang='es'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Verificación | Mente en Equilibrio</title>"
        "<body style='margin:0;min-height:100vh;display:grid;"
        "place-items:center;background:#f2f7f5;font-family:Arial,sans-serif;"
        "color:#23443b'>"
        "<main style='max-width:480px;margin:24px;padding:36px;"
        "background:white;border-radius:18px;text-align:center;"
        "box-shadow:0 8px 30px #163c2a18'>"
        "<h1 style='color:#28785b'>Mente en Equilibrio</h1>"
        "<h2>Verificación de correo</h2>"
        f"<p>{message}</p>"
        "<a href='/' style='display:inline-block;margin-top:18px;"
        "padding:12px 22px;border-radius:9px;background:#28785b;"
        "color:white;text-decoration:none'>Ir al inicio de sesión</a>"
        "</main></body></html>"
    )


@require_POST
def iniciar_sesion(request):
    data = _json_body(request)

    if data is None:
        return _error("La solicitud debe contener JSON válido.")

    identificador = str(data.get("login", "")).strip()
    password = data.get("password", "")

    if not identificador or not isinstance(password, str) or not password:
        return _error("Escribe tu usuario o correo y contraseña.", 400)

    user_match = User.objects.filter(
        Q(username__iexact=identificador)
        | Q(email__iexact=identificador)
    ).first()

    user = authenticate(
        request,
        username=user_match.username if user_match else identificador,
        password=password,
    )

    if user is None:
        if (
            user_match
            and not user_match.is_active
            and user_match.check_password(password)
        ):
            return _error(
                "Tu cuenta todavía no está verificada. "
                "Revisa tu correo y abre el enlace de confirmación.",
                403,
            )

        return _error(
            "El usuario/correo o la contraseña son incorrectos.",
            401,
        )

    login(request, user)
    perfil, _ = PerfilUsuario.objects.get_or_create(user=user)

    return JsonResponse({"user": _usuario_json(user, perfil)})


@require_POST
def cerrar_sesion(request):
    logout(request)
    return JsonResponse({"message": "Sesión cerrada."})


@require_http_methods(["GET", "PATCH"])
def perfil(request):
    if not request.user.is_authenticated:
        return _error("Inicia sesión para continuar.", 401)

    profile, _ = PerfilUsuario.objects.get_or_create(user=request.user)

    if request.method == "GET":
        return JsonResponse({
            "user": _usuario_json(request.user, profile)
        })

    data = _json_body(request)

    if data is None:
        return _error("La solicitud debe contener JSON válido.")

    fields = {
        "mood": ("mood", str, 30),
        "habits": ("habits", list, None),
        "activities": ("activities", int, None),
        "reflections": ("reflections", int, None),
        "diary": ("diary", str, 100000),
        "mentalReflection": ("mental_reflection", str, 5000),
        "chosenHabit": ("chosen_habit", str, 200),
        "darkMode": ("dark_mode", bool, None),
    }

    previous = {
        "mood": profile.mood,
        "habits": list(profile.habits or []),
        "activities": profile.activities,
        "reflections": profile.reflections,
        "diary": profile.diary,
        "mentalReflection": profile.mental_reflection,
        "chosenHabit": profile.chosen_habit,
        "darkMode": profile.dark_mode,
    }

    changed = []

    for public_name, (model_name, expected_type, max_length) in fields.items():
        if public_name not in data:
            continue

        value = data[public_name]
        valid = isinstance(value, expected_type)

        if expected_type is int:
            valid = valid and not isinstance(value, bool) and value >= 0

        if expected_type is list:
            valid = (
                valid
                and len(value) == 5
                and all(isinstance(item, bool) for item in value)
            )

        if max_length is not None:
            valid = valid and len(value) <= max_length

        if not valid:
            return _error(f"El valor de {public_name} no es válido.")

        setattr(profile, model_name, value)
        changed.append(model_name)

    if not changed:
        return _error("No se recibieron datos para guardar.")

    profile.save(update_fields=[*changed, "updated_at"])

    registros = []

    if "mood" in data and profile.mood != previous["mood"] and profile.mood:
        registros.append((
            "Estado de ánimo",
            profile.mood.capitalize(),
            "Registrado",
            "",
        ))

    if "habits" in data:
        nombres = [
            "Tomé suficiente agua",
            "Hice una pausa",
            "Me moví durante el día",
            "Tuve un momento sin pantallas",
            "Me preparé para descansar",
        ]

        antes = previous["habits"]
        despues = list(profile.habits or [])

        for indice, nombre in enumerate(nombres):
            anterior = (
                bool(antes[indice]) if indice < len(antes) else False
            )
            actual = (
                bool(despues[indice]) if indice < len(despues) else False
            )

            if anterior != actual:
                registros.append((
                    "Hábito",
                    nombre,
                    "Completado" if actual else "Pendiente",
                    "",
                ))

    if (
        "diary" in data
        and profile.diary != previous["diary"]
        and profile.diary.strip()
    ):
        registros.append((
            "Diario",
            "Entrada del diario personal",
            "Guardado",
            profile.diary,
        ))

    if (
        "mentalReflection" in data
        and profile.mental_reflection != previous["mentalReflection"]
        and profile.mental_reflection.strip()
    ):
        registros.append((
            "Reflexión",
            "Reflexión personal",
            "Guardada",
            profile.mental_reflection,
        ))

    if (
        "chosenHabit" in data
        and profile.chosen_habit != previous["chosenHabit"]
        and profile.chosen_habit.strip()
    ):
        registros.append((
            "Objetivo",
            profile.chosen_habit,
            "Elegido",
            "",
        ))

    if "activities" in data and profile.activities > previous["activities"]:
        for _ in range(min(
            profile.activities - previous["activities"],
            30,
        )):
            registros.append((
                "Actividad",
                "Actividad de bienestar completada",
                "Realizada",
                "La aplicación registró una actividad.",
            ))

    if (
        "reflections" in data
        and profile.reflections > previous["reflections"]
        and "diary" not in data
    ):
        for _ in range(min(
            profile.reflections - previous["reflections"],
            30,
        )):
            registros.append((
                "Reflexión",
                "Reflexión personal",
                "Guardada",
                "",
            ))

    if registros:
        HistorialBienestar.objects.bulk_create([
            HistorialBienestar(
                user=request.user,
                tipo=tipo,
                descripcion=descripcion,
                estado=estado,
                detalle=detalle,
            )
            for tipo, descripcion, estado, detalle in registros
        ])

    return JsonResponse({
        "user": _usuario_json(request.user, profile)
    })