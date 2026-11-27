from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie


PAGINAS = {
    "inicio": {
        "titulo": "Inicio",
        "descripcion": "Bienestar personal, emociones y hábitos saludables para encontrar pequeños momentos de calma durante el día.",
    },
    "estres": {
        "titulo": "Estrés",
        "descripcion": "Aprende a reconocer señales de estrés y explora actividades para hacer una pausa y cuidar tu bienestar.",
    },
    "descanso": {
        "titulo": "Descanso",
        "descripcion": "Información sobre descanso, hábitos de sueño y actividades para preparar una rutina nocturna.",
    },
    "tecnicas": {
        "titulo": "Técnicas",
        "descripcion": "Explora ejercicios de respiración y técnicas de relajación y atención al presente.",
    },
    "habitos": {
        "titulo": "Hábitos",
        "descripcion": "Elige pequeños hábitos cotidianos para apoyar tu bienestar personal.",
    },
    "diario": {
        "titulo": "Mi diario",
        "descripcion": "Un espacio personal para registrar emociones, reflexiones y avances en tus hábitos.",
    },
}


@ensure_csrf_cookie
def pagina(request, apartado):
    """Renderiza solo el apartado solicitado en su propia URL y plantilla."""
    datos = PAGINAS[apartado]
    return render(
        request,
        f"bienestar/paginas/{apartado}.html",
        {
            "active_page": apartado,
            "page_title": datos["titulo"],
            "page_description": datos["descripcion"],
        },
    )
