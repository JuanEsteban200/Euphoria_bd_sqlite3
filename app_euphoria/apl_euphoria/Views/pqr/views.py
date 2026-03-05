import logging
import threading
from django.shortcuts import redirect
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from apl_euphoria.models import Pqr
from .forms import PqrForm
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views import View
from django.core.mail import EmailMultiAlternatives, send_mail
from django.template.loader import render_to_string
from apl_euphoria.mixins import PermissionRedirectMixin
from django.db import transaction

logger = logging.getLogger(__name__)


class EnviarPqrView(View):
    """Vista pública para enviar PQR desde comentarios.html"""

    def post(self, request, *args, **kwargs):
        nombre = request.POST.get("nombre")
        correo_cliente = request.POST.get("correo_cliente")
        tipo_solicitud = request.POST.get("tipo_solicitud", "").upper()
        comentario = request.POST.get("comentario")

        if not all([nombre, correo_cliente, tipo_solicitud, comentario]):
            messages.error(request, '❌ Por favor completa todos los campos')
            return redirect('apl_euphoria:pagina_ventas')

        try:
            with transaction.atomic():
                pqr = Pqr.objects.create(
                    nombre=nombre,
                    correo_cliente=correo_cliente,
                    tipo_solicitud=tipo_solicitud,
                    comentario=comentario,
                    estado='PENDIENTE'
                )

            def enviar_email_background():
                try:
                    html_content = render_to_string('emails/email_pqr.html', {
                        'nombre': nombre,
                        'correo_cliente': correo_cliente,
                        'tipo_solicitud': pqr.get_tipo_solicitud_display(),
                        'comentario': comentario
                    })
                    asunto = f"Nueva solicitud PQR - {pqr.get_tipo_solicitud_display()}"
                    correo_html = EmailMultiAlternatives(
                        asunto, '', 'soporteuphoria@gmail.com', ['soporteuphoria@gmail.com'],
                    )
                    correo_html.attach_alternative(html_content, "text/html")
                    correo_html.send(fail_silently=True)
                except Exception as e:
                    logger.warning("Error al enviar email PQR (no crítico): %s", e)

            threading.Thread(target=enviar_email_background, daemon=True).start()
            messages.success(request, '¡Gracias! Tu mensaje ha sido enviado correctamente. Te responderemos pronto.')
            return redirect('pagina_ventas')

        except Exception as e:
            logger.exception("Error crítico en EnviarPqrView: %s", e)
            messages.error(request, '❌ Ocurrió un error al procesar tu mensaje. Por favor intenta nuevamente.')
            return redirect('apl_euphoria:pagina_ventas')


class PqrListView(LoginRequiredMixin, ListView):
    model = Pqr
    template_name = "Pqr/listar_pqr.html"
    context_object_name = 'pqr_list'

    def get_queryset(self):
        return self.model.objects.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'PQRS'
        return context


class PqrCreateView(LoginRequiredMixin, CreateView):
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

            def enviar_email():
                try:
                    send_mail(
                        subject=f'Nueva PQR: {pqr.get_tipo_solicitud_display()}',
                        message=f'PQR de {pqr.nombre} ({pqr.correo_cliente})\n\n{pqr.comentario}',
                        from_email='soporteuphoria@gmail.com',
                        recipient_list=['soporteuphoria@gmail.com'],
                        fail_silently=True
                    )
                except Exception as e:
                    logger.warning("Error enviando email PQR: %s", e)

            threading.Thread(target=enviar_email, daemon=True).start()
            messages.success(self.request, '¡PQR creado correctamente!')
            return super().form_valid(form)
        except Exception as e:
            logger.exception("Error guardando PQR: %s", e)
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


    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar PQR'
        return context