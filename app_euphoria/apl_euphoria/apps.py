from django.apps import AppConfig

class AplEuphoriaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apl_euphoria'
    verbose_name = 'Apl Euphoria'

    def ready(self):
        try:
            from . import signals  # noqa: F401
        except Exception:
            pass
