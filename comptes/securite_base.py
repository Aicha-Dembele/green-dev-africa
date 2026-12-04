"""Fermer l'API publique de Supabase sur les tables de Django.

Supabase expose automatiquement le schéma `public` par son API REST : sans
Row-Level Security (RLS), toute personne qui connaît l'URL du projet et la
clé publique (anon) peut lire, modifier ou effacer les tables, y compris
celle des utilisateurs et de leurs mots de passe hachés.

Le site n'utilise pas cette API : Django se connecte directement à
PostgreSQL avec le rôle propriétaire des tables, que la RLS ne concerne pas
(elle n'est pas forcée). Activer la RLS sans aucune règle bloque donc l'API
publique sans rien changer pour le site.

Exécuté après chaque `migrate` : une table créée plus tard est protégée dès
le démarrage suivant.
"""

import logging

from django.db import connections

logger = logging.getLogger(__name__)

# Rôles de l'API Supabase. Ils n'existent que sur Supabase : ailleurs, on
# n'y touche pas.
ROLES_API_PUBLIQUE = ("anon", "authenticated")


def proteger_tables_publiques(using="default"):
    """Active la RLS sur toutes les tables de `public` qui ne l'ont pas.

    Retourne la liste des tables modifiées. Sans effet hors PostgreSQL.
    """
    connexion = connections[using]
    if connexion.vendor != "postgresql":
        return []

    with connexion.cursor() as curseur:
        curseur.execute(
            """
            SELECT c.relname
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relkind IN ('r', 'p')
              AND NOT c.relrowsecurity
            ORDER BY c.relname
            """
        )
        tables = [ligne[0] for ligne in curseur.fetchall()]
        for table in tables:
            curseur.execute(
                f"ALTER TABLE public.{connexion.ops.quote_name(table)} "
                "ENABLE ROW LEVEL SECURITY"
            )

        # Défense en profondeur : retirer aussi les droits de l'API sur les
        # tables et séquences, quand ces rôles existent (Supabase).
        curseur.execute(
            "SELECT rolname FROM pg_roles WHERE rolname = ANY(%s)",
            [list(ROLES_API_PUBLIQUE)],
        )
        roles = [ligne[0] for ligne in curseur.fetchall()]
        if roles:
            liste = ", ".join(connexion.ops.quote_name(r) for r in roles)
            curseur.execute(f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {liste}")
            curseur.execute(f"REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {liste}")

    if tables:
        logger.info(
            "Row-Level Security activée sur %d table(s) : %s",
            len(tables),
            ", ".join(tables),
        )
    return tables


def apres_migration(sender, using="default", **kwargs):
    """Récepteur de `post_migrate`, branché sur l'application comptes seule.

    Une erreur ici ne doit jamais empêcher le site de démarrer : elle est
    écrite dans les logs, et la protection sera retentée au démarrage suivant.
    """
    try:
        proteger_tables_publiques(using=using)
    except Exception:
        logger.exception("Impossible d'activer la Row-Level Security")
