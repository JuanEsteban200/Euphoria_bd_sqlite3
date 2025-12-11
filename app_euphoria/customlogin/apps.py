from django.apps import AppConfig


class CustomloginConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'customlogin'
    verbose_name = 'Sistema de Autenticación'

    def ready(self):
        """Importar signals cuando la aplicación esté lista"""
        import customlogin.signals  # noqa: F401
