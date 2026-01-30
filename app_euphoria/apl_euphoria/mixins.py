from django.contrib.auth.mixins import PermissionRequiredMixin
from django.shortcuts import redirect


class PermissionRedirectMixin(PermissionRequiredMixin):
    def handle_no_permission(self):
        # Regresa a la página anterior
        return redirect(self.request.META.get('HTTP_REFERER', 'apl_euphoria:dashboard'))
