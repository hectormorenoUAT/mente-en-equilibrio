from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse


PAGINAS = {
    "inicio": ("Inicio | Mente en Equilibrio", "inicio"),
    "estres": ("Estrés | Mente en Equilibrio", "estres"),
    "descanso": ("Descanso | Mente en Equilibrio", "descanso"),
    "tecnicas": ("Técnicas | Mente en Equilibrio", "tecnicas"),
    "habitos": ("Hábitos | Mente en Equilibrio", "habitos"),
    "diario": ("Mi diario | Mente en Equilibrio", "diario"),
}


class PaginasSeparadasTests(TestCase):
    def test_cada_apartado_tiene_su_propia_pagina(self):
        for nombre, (titulo, active_page) in PAGINAS.items():
            with self.subTest(apartado=nombre):
                response = self.client.get(reverse(nombre))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, f"<title>{titulo}</title>", html=True)
                self.assertEqual(response.context["active_page"], active_page)
                self.assertContains(response, "name=\"description\"")
                self.assertContains(response, 'class="page active"')

    def test_inicio_mantiene_la_interfaz_y_los_recursos(self):
        response = self.client.get(reverse("inicio"))
        self.assertContains(response, "Mente en")
        self.assertContains(response, "Bienestar personal")
        self.assertContains(response, "/static/bienestar/estilos.css")
        self.assertContains(response, "/static/bienestar/script.js")

    def test_recursos_estaticos_se_encuentran(self):
        self.assertIsNotNone(finders.find("bienestar/estilos.css"))
        self.assertIsNotNone(finders.find("bienestar/script.js"))

    def test_paginas_no_incluyen_los_contenidos_de_los_otros_apartados(self):
        response = self.client.get(reverse("estres"))
        self.assertContains(response, 'id="estres"')
        self.assertNotContains(response, 'id="descanso"')
        self.assertNotContains(response, 'id="tecnicas"')
        self.assertNotContains(response, 'id="habitos"')
        self.assertNotContains(response, 'id="diario"')


class PersistenciaEnBaseDatosTests(TestCase):
    def crear_cuenta(self, confirmar=True):
        from django.core import mail
        from urllib.parse import urlsplit

        response = self.client.post(
            reverse("api_registro"),
            data={
                "name": "Alex Ejemplo",
                "username": "alexdb",
                "email": "alexdb@example.test",
                "password": "ClaveSegura2026!",
            },
            content_type="application/json",
        )
        if confirmar and response.status_code == 201:
            link = next(line for line in mail.outbox[-1].body.splitlines() if "/confirmar-correo/" in line)
            self.client.get(urlsplit(link).path)
        return response

    def test_registro_crea_usuario_y_perfil_en_sqlite(self):
        from django.contrib.auth import get_user_model
        from bienestar.models import PerfilUsuario

        response = self.crear_cuenta()
        self.assertEqual(response.status_code, 201, response.content)

        user = get_user_model().objects.get(username="alexdb")
        self.assertTrue(user.check_password("ClaveSegura2026!"))
        self.assertTrue(user.is_active)
        self.assertNotEqual(user.password, "ClaveSegura2026!")
        profile = PerfilUsuario.objects.get(user=user)
        self.assertEqual(profile.habits, [False, False, False, False, False])

    def test_registro_envia_correo_y_bloquea_login_hasta_confirmar(self):
        from django.contrib.auth import get_user_model
        from django.core import mail

        response = self.crear_cuenta(confirmar=False)
        self.assertEqual(response.status_code, 201, response.content)
        user = get_user_model().objects.get(username="alexdb")
        self.assertFalse(user.is_active)
        self.assertEqual(len(mail.outbox), 1)
        denied = self.client.post(
            reverse("api_iniciar_sesion"),
            data={"login": "alexdb", "password": "ClaveSegura2026!"},
            content_type="application/json",
        )
        self.assertEqual(denied.status_code, 403)
        self.assertIn("verificada", denied.json()["error"])

    def test_inicio_sesion_y_actualizacion_de_diario_persisten(self):
        from bienestar.models import PerfilUsuario

        self.assertEqual(self.crear_cuenta().status_code, 201)
        response = self.client.post(
            reverse("api_iniciar_sesion"),
            data={"login": "alexdb@example.test", "password": "ClaveSegura2026!"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["user"]["username"], "alexdb")

        saved = self.client.patch(
            reverse("api_perfil"),
            data={
                "diary": "Hoy me siento tranquilo.",
                "mood": "tranquilo",
                "habits": [True, False, True, False, False],
                "darkMode": True,
            },
            content_type="application/json",
        )
        self.assertEqual(saved.status_code, 200, saved.content)

        profile = PerfilUsuario.objects.get(user__username="alexdb")
        self.assertEqual(profile.diary, "Hoy me siento tranquilo.")
        self.assertEqual(profile.mood, "tranquilo")
        self.assertEqual(profile.habits, [True, False, True, False, False])
        self.assertTrue(profile.dark_mode)

        reloaded = self.client.get(reverse("api_perfil"))
        self.assertEqual(reloaded.status_code, 200)
        self.assertEqual(reloaded.json()["user"]["diary"], "Hoy me siento tranquilo.")

    def test_perfil_requiere_sesion(self):
        response = self.client.get(reverse("api_perfil"))
        self.assertEqual(response.status_code, 401)

    def test_cierre_de_sesion_revoca_el_acceso_al_perfil(self):
        self.assertEqual(self.crear_cuenta().status_code, 201)
        login_response = self.client.post(
            reverse("api_iniciar_sesion"),
            data={"login": "alexdb", "password": "ClaveSegura2026!"},
            content_type="application/json",
        )
        self.assertEqual(login_response.status_code, 200)
        logout_response = self.client.post(
            reverse("api_cerrar_sesion"),
            data="{}",
            content_type="application/json",
        )
        self.assertEqual(logout_response.status_code, 200)
        self.assertEqual(self.client.get(reverse("api_perfil")).status_code, 401)


    def test_todos_los_datos_del_perfil_se_guardan_y_se_recuperan(self):
        from bienestar.models import PerfilUsuario

        self.assertEqual(self.crear_cuenta().status_code, 201)
        login_response = self.client.post(
            reverse("api_iniciar_sesion"),
            data={"login": "alexdb", "password": "ClaveSegura2026!"},
            content_type="application/json",
        )
        self.assertEqual(login_response.status_code, 200)

        payload = {
            "mood": "feliz",
            "habits": [True, True, False, True, False],
            "activities": 7,
            "reflections": 3,
            "diary": "Entrada de prueba del diario.",
            "mentalReflection": "Hoy identifiqué cómo me siento.",
            "chosenHabit": "Caminar 15 minutos",
            "darkMode": True,
        }
        saved = self.client.patch(
            reverse("api_perfil"), data=payload, content_type="application/json"
        )
        self.assertEqual(saved.status_code, 200, saved.content)

        profile = PerfilUsuario.objects.get(user__username="alexdb")
        self.assertEqual(profile.mood, payload["mood"])
        self.assertEqual(profile.habits, payload["habits"])
        self.assertEqual(profile.activities, payload["activities"])
        self.assertEqual(profile.reflections, payload["reflections"])
        self.assertEqual(profile.diary, payload["diary"])
        self.assertEqual(profile.mental_reflection, payload["mentalReflection"])
        self.assertEqual(profile.chosen_habit, payload["chosenHabit"])
        self.assertTrue(profile.dark_mode)

        loaded = self.client.get(reverse("api_perfil")).json()["user"]
        for key, value in payload.items():
            self.assertEqual(loaded[key], value)

    def test_api_rechaza_datos_invalidos_sin_modificar_el_perfil(self):
        from bienestar.models import PerfilUsuario

        self.assertEqual(self.crear_cuenta().status_code, 201)
        self.client.post(
            reverse("api_iniciar_sesion"),
            data={"login": "alexdb", "password": "ClaveSegura2026!"},
            content_type="application/json",
        )
        response = self.client.patch(
            reverse("api_perfil"),
            data={"habits": [True, False]},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        profile = PerfilUsuario.objects.get(user__username="alexdb")
        self.assertEqual(profile.habits, [False, False, False, False, False])



class RegistroCorreoFallidoTests(TestCase):
    def test_fallo_smtp_regresa_error_y_no_deja_usuario_inactivo(self):
        from django.contrib.auth import get_user_model
        from unittest.mock import patch

        with patch("bienestar.api.send_mail", side_effect=RuntimeError("SMTP simulado")):
            response = self.client.post(
                reverse("api_registro"),
                data={
                    "name": "Prueba SMTP",
                    "username": "pruebasmtp",
                    "email": "smtp@example.test",
                    "password": "ClaveSegura2026!",
                },
                content_type="application/json",
            )
        self.assertEqual(response.status_code, 503)
        self.assertFalse(get_user_model().objects.filter(username="pruebasmtp").exists())



class ProteccionCsrfTests(TestCase):
    def test_registro_requiere_y_acepta_token_csrf(self):
        from django.test import Client

        client = Client(enforce_csrf_checks=True)
        client.get(reverse("inicio"))
        token = client.cookies["csrftoken"].value
        payload = {
            "name": "María Prueba",
            "username": "mariacsrftest",
            "email": "maria-csrf@example.test",
            "password": "OtraClave2026!",
        }
        denied = client.post(
            reverse("api_registro"),
            data=payload,
            content_type="application/json",
        )
        self.assertEqual(denied.status_code, 403)
        accepted = client.post(
            reverse("api_registro"),
            data=payload,
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(accepted.status_code, 201, accepted.content)
