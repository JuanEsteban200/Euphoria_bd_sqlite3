from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import redirect
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from apl_euphoria.models import Pqr, Administrador
from dal import autocomplete
from apl_euphoria.forms import PqrForm
from django.contrib import messages
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy, reverse
from django.views import View
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from apl_euphoria.mixins import PermissionRedirectMixin

class EnviarPqrView(View):
    """
    Vista para enviar PQR desde el formulario público (comentarios.html)
    Guarda en BD y envía email
    """

    # URL de fallback — redirige a la raíz de la tienda pública
    # Cambia '/' por la ruta correcta si es diferente, ej: '/tienda/' o '/ventas/'
    URL_VENTAS = 'comentarios'

    def _redirect_ventas(self):
        """Intenta resolver la URL de ventas de forma segura."""
        # Prueba los nombres más comunes hasta encontrar uno válido
        for nombre in [
            'apl_euphoria:comentarios',
            'comentarios',
            'apl_euphoria:productos-pagina',
            'productos-pagina',
        ]:
            try:
                return redirect(nombre)
            except Exception:
                continue
        # Último recurso: redirect a ruta fija
        return redirect(self.URL_VENTAS)

    def post(self, request, *args, **kwargs):
        from django.db import transaction
        import threading

        try:
            nombre         = request.POST.get("nombre")
            correo_cliente = request.POST.get("correo_cliente")
            tipo_solicitud = request.POST.get("tipo_solicitud", "").upper()
            comentario     = request.POST.get("comentario")

            if not all([nombre, correo_cliente, tipo_solicitud, comentario]):
                messages.error(request, '❌ Por favor completa todos los campos')
                return self._redirect_ventas()

            with transaction.atomic():
                pqr = Pqr.objects.create(
                    nombre=nombre,
                    correo_cliente=correo_cliente,
                    tipo_solicitud=tipo_solicitud,
                    comentario=comentario,
                    estado='PENDIENTE'
                )

            existe = Pqr.objects.filter(id_pqr=pqr.id_pqr).exists()
            if not existe:
                messages.error(request, '❌ Error al guardar tu mensaje. Intenta nuevamente.')
                return self._redirect_ventas()

            def enviar_email_background():
                try:
                    html_content = render_to_string('emails/email_pqr.html', {
                        'nombre':         nombre,
                        'correo_cliente': correo_cliente,
                        'tipo_solicitud': pqr.get_tipo_solicitud_display(),
                        'comentario':     comentario
                    })
                    asunto = f"Nueva solicitud PQR - {pqr.get_tipo_solicitud_display()}"
                    correo_html = EmailMultiAlternatives(
                        asunto, '',
                        'soporteuphoria@gmail.com',
                        ['soporteuphoria@gmail.com'],
                    )
                    correo_html.attach_alternative(html_content, "text/html")
                    correo_html.send(fail_silently=True)
                except Exception as e:
                    print(f"⚠️ Error al enviar email (no crítico): {e}")

            threading.Thread(target=enviar_email_background, daemon=True).start()

            messages.success(request, '¡Gracias! Tu mensaje ha sido enviado correctamente. Te responderemos pronto.')
            return self._redirect_ventas()

        except Exception as e:
            import traceback
            print(traceback.format_exc())
            messages.error(request, '❌ Ocurrió un error al procesar tu mensaje. Por favor intenta nuevamente.')
            return self._redirect_ventas()


class PqrListView(ListView):
    model = Pqr
    template_name = "Pqr/listar_pqr.html"
    context_object_name = 'pqr_list'

    def get_queryset(self):
        return self.model.objects.all()

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = ' PQRS'
        return context

import logging
from django.db import transaction, connection

logger = logging.getLogger(__name__)


class PqrCreateView(CreateView):
    model = Pqr
    form_class = PqrForm
    template_name = 'Pqr/crear.html'
    success_url = reverse_lazy('apl_euphoria:pqr_lista')

    def form_valid(self, form):
        try:
            with transaction.atomic():
                pqr = form.save(commit=False)
                if not pqr.estado:
                    pqr.estado = 'PENDIENTE'
                pqr.save()

            existe = Pqr.objects.filter(id_pqr=pqr.id_pqr).exists()
            if not existe:
                messages.error(self.request, '❌ Error: No se pudo guardar el PQR en la base de datos')
                return self.form_invalid(form)

            messages.success(self.request, '¡PQR creado correctamente!')

            try:
                import threading
                def enviar_email():
                    try:
                        from django.core.mail import send_mail
                        send_mail(
                            subject=f'Nueva PQR: {pqr.get_tipo_solicitud_display()}',
                            message=f'PQR de {pqr.nombre} ({pqr.correo_cliente})\n\n{pqr.comentario}',
                            from_email='soporteuphoria@gmail.com',
                            recipient_list=['soporteuphoria@gmail.com'],
                            fail_silently=True
                        )
                    except Exception as e:
                        print(f"⚠️ Error enviando email (no crítico): {e}")
                threading.Thread(target=enviar_email, daemon=True).start()
            except Exception as e:
                print(f"⚠️ Error programando email: {e}")

            return super().form_valid(form)

        except Exception as e:
            import traceback
            print(traceback.format_exc())
            messages.error(self.request, f'❌ Error al guardar PQR: {str(e)}')
            return self.form_invalid(form)

    def form_invalid(self, form):
        messages.error(self.request, '❌ Por favor corrige los errores del formulario')
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear PQR'
        return context


class PqrUpdateView(PermissionRedirectMixin, UpdateView):
    model = Pqr
    template_name = "Pqr/editar.html"
    form_class = PqrForm
    success_url = reverse_lazy('apl_euphoria:pqr_lista')
    permission_required = 'apl_euphoria.change_pqr'
    raise_exception = True

    def form_valid(self, form):
        messages.success(self.request, '¡PQR editado con éxito!')
        return super().form_valid(form)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar PQR'
        return context


class PqrDeleteView(PermissionRedirectMixin, DeleteView):
    model = Pqr
    template_name = "Pqr/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:pqr_lista')
    permission_required = 'apl_euphoria.delete_pqr'
    raise_exception = True

    def form_valid(self, form):
        messages.success(self.request, '¡PQR eliminado con éxito!')
        return super().form_valid(form)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar PQR'
        return context