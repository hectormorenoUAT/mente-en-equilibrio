from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Envía un correo de prueba para comprobar la configuración SMTP."

    def add_arguments(self, parser):
        parser.add_argument("destinatario", help="Correo al que se enviará la prueba")

    def handle(self, *args, **options):
        recipient = options["destinatario"]
        if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
            raise CommandError("Faltan EMAIL_HOST_USER o EMAIL_HOST_PASSWORD en el archivo .env")
        try:
            sent = send_mail(
                "Prueba SMTP | Mente en Equilibrio",
                "Este correo confirma que la configuración de envío funciona correctamente.",
                settings.DEFAULT_FROM_EMAIL,
                [recipient],
                fail_silently=False,
            )
        except Exception as exc:
            raise CommandError(f"Falló el envío SMTP: {type(exc).__name__}: {exc}") from exc
        if sent != 1:
            raise CommandError("Django no confirmó el envío del correo de prueba.")
        self.stdout.write(self.style.SUCCESS(f"Correo de prueba enviado a {recipient}."))
