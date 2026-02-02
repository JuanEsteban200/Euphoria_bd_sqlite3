from django.apps import AppConfig


class AplEuphoriaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apl_euphoria'
    verbose_name = 'Apl Euphoria'

    def ready(self):
        # Importar signals para registrar handlers (evitar import circulares)
        try:
            from . import signals  # noqa: F401
        except Exception:
            # No fallar en startup si hay error en signals; se mostrará en logs
            pass
