from django.apps import AppConfig


class AplEuphoriaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apl_euphoria'

    def ready(self):
        import apl_euphoria.signals  # Asegúrate de importar las señales aquí