"""Adresses du site Green Dev Africa.

Ce fichier ne fait que distribuer : chaque application tient la liste de ses
propres adresses dans son fichier `urls.py`.
"""

from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path

from credits.views import tarifs


def sante(request):
    """Vérification de santé de l'hébergeur : rapide, sans base ni gabarit."""
    return HttpResponse("ok", content_type="text/plain")


def sante_base(request):
    """Vérifie que la base répond, avec une requête minimale.

    Appelée chaque jour par .github/workflows/maintien-activite.yml : sur le
    plan gratuit, Supabase met le projet en pause après 7 jours sans activité,
    et le site ne peut alors plus connecter personne.
    """
    from django.db import connection

    try:
        with connection.cursor() as curseur:
            curseur.execute("SELECT 1")
    except Exception:
        return HttpResponse("base indisponible", status=503, content_type="text/plain")
    return HttpResponse("ok", content_type="text/plain")


urlpatterns = [
    path("sante/", sante, name="sante"),
    path("sante/base/", sante_base, name="sante_base"),
    path("admin/", admin.site.urls),
    path("tarifs/", tarifs, name="tarifs"),
    path("comptes/", include("comptes.urls")),
    path("credits/", include("credits.urls")),
    path("", include("analyses.urls")),
    # Les projets en dernier : leur adresse "" est le tableau de bord.
    path("", include("projets.urls")),
]
