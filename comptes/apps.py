from django.apps import AppConfig
from django.db.models.signals import post_migrate


class ComptesConfig(AppConfig):
    name = 'comptes'

    def ready(self):
        from .securite_base import apres_migration

        # Une seule exécution par `migrate`, après toutes les applications
        # (comptes n'est pas la dernière, mais post_migrate est envoyé une
        # fois toutes les migrations appliquées).
        post_migrate.connect(
            apres_migration, sender=self, dispatch_uid="comptes_proteger_tables"
        )
