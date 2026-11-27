# Mente en Equilibrio — Django + SQLite

La aplicación usa **SQLite**, una base de datos local compatible con **DB Browser for SQLite**. Django crea y administra el archivo; las vistas del proyecto se guardan en plantillas independientes.

## Páginas

- Inicio: `/`
- Estrés: `/estres/`
- Descanso: `/descanso/`
- Técnicas: `/tecnicas/`
- Hábitos: `/habitos/`
- Mi diario: `/diario/`

## Instalar y ejecutar en Windows

Abre PowerShell en la carpeta `Pag_django` y ejecuta:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
py manage.py migrate
py manage.py runserver
```

Abre `http://127.0.0.1:8000/`. El ZIP incluye una `db.sqlite3` inicializada con las tablas; `migrate` crea o actualiza el esquema si hace falta. Deja la ventana del servidor corriendo mientras usas la aplicación.

### Abrir la base con DB Browser for SQLite

1. Instala y abre **DB Browser for SQLite**.
2. Elige **Open Database** y selecciona `Pag_django\db.sqlite3`.
3. Abre la pestaña **Browse Data**.
4. Para ver cuentas, selecciona `auth_user`. Para ver los datos de bienestar guardados, selecciona `bienestar_perfilusuario`. Django puede crear también tablas como `django_session`.
5. Después de crear una cuenta, guardar cambios o el diario en la web, vuelve a DB Browser y pulsa **Refresh** para ver los datos actualizados.

Conviene inspeccionar la base desde DB Browser; no edites ni borres manualmente registros mientras el servidor está activo. Usa la aplicación para crear y modificar datos.

## Datos que persiste

El registro crea una cuenta Django en `auth_user` y su perfil en `bienestar_perfilusuario`. Las contraseñas se guardan mediante el hasher de Django, no como texto legible. El perfil guarda el estado de ánimo, cinco hábitos, contadores, el texto del diario, la reflexión, el hábito elegido y el tema oscuro. Las acciones y el perfil usan endpoints Django protegidos por sesión y CSRF.

> **Cuentas anteriores:** cualquier cuenta o diario guardado en `localStorage` por la versión previa del proyecto no se transfiere automáticamente a SQLite. Deben registrarse de nuevo en esta versión. No copies contraseñas a mano a la tabla: deben procesarse a través de Django para que queden protegidas.

## Pruebas

```powershell
py manage.py check
py manage.py test
```

## Despliegue básico

Configura `DJANGO_SECRET_KEY` con un secreto aleatorio, `DJANGO_ALLOWED_HOSTS` con los dominios permitidos y `DJANGO_DEBUG=false`. Después ejecuta `py manage.py collectstatic` y sirve los estáticos con un servidor web. Para iniciar Gunicorn en un entorno Linux:

```bash
gunicorn config.wsgi:application
```


## Verificación de correo al registrarse

Las cuentas nuevas quedan inactivas hasta que la persona confirma el enlace enviado a su correo. El enlace vence en 24 horas. Después de confirmar, el inicio de sesión funciona normalmente y no vuelve a pedir verificación.

Para configurarlo en Windows, copia `.env.example` y renombra la copia a `.env` dentro de `Pag_django` (junto a `manage.py`). Completa las variables con el correo emisor y una contraseña de aplicación de Gmail (usa una contraseña de aplicación, nunca tu contraseña normal). El archivo `.env` no se debe compartir ni subir a repositorios:

```env
DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=true
EMAIL_HOST_USER=tu-cuenta@gmail.com
EMAIL_HOST_PASSWORD=tu_contrasena_de_aplicacion
DEFAULT_FROM_EMAIL=Mente en Equilibrio <tu-cuenta@gmail.com>
```

En desarrollo puedes usar `DJANGO_EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` para imprimir el mensaje y el enlace en la terminal sin enviarlo realmente.

Antes de probar el registro desde la web, verifica el SMTP de manera independiente: activa el entorno virtual y ejecuta `py manage.py test_email TU_CORREO_DESTINO`. Si funciona, el problema no es la conexión SMTP. Si falla, la terminal muestra el tipo y detalle del error. Los errores de registro también quedan impresos en la terminal, pero la página no muestra detalles sensibles.

## Historial de bienestar y consulta en SQLite

La migración `bienestar.0002_historial_bienestar` crea el historial cronológico y conserva los datos actuales del perfil. Los cambios nuevos en estado de ánimo, hábitos, diario, reflexión personal y objetivo se registran como entradas independientes. Los registros antiguos que todavía están guardados en el perfil se copian al historial al aplicar la migración.

Después de ejecutar `py manage.py migrate`, abre la base de datos con DB Browser for SQLite y ejecuta las consultas de `documentacion/consultas_historial.sql`. La vista `bienestar_historial_legible` muestra el nombre de usuario y los valores descriptivos, sin exponer los identificadores internos ni los valores booleanos de hábitos.

No reemplaces tu archivo `db.sqlite3` por uno incluido en un ZIP. Conserva tu base actual y haz una copia de seguridad antes de migrar. El archivo `.env` tampoco se incluye; conserva tu `.env` actual.
