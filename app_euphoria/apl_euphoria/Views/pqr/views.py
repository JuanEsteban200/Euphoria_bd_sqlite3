from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import redirect
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from apl_euphoria.models import Pqr, Administrador
from dal import autocomplete
from apl_euphoria.forms import PqrForm
from django.contrib import messages
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.views import View
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from apl_euphoria.mixins import PermissionRedirectMixin

class EnviarPqrView(View):
    """
    Vista para enviar PQR desde el formulario público (comentarios.html)
    Guarda en BD y envía email
    """

    def post(self, request, *args, **kwargs):
        from django.db import transaction
        import threading

        print("\n" + "="*70)
        print("🔍 DEBUG EnviarPqrView - Formulario público de comentarios")
        print("="*70)

        try:
            # PASO 1: Obtener datos del formulario
            print("📝 [PASO 1] Obteniendo datos del formulario...")
            nombre = request.POST.get("nombre")
            correo_cliente = request.POST.get("correo_cliente")
            tipo_solicitud = request.POST.get("tipo_solicitud", "").upper()  # Convertir a mayúsculas
            comentario = request.POST.get("comentario")

            print(f"   - Nombre: {nombre}")
            print(f"   - Email: {correo_cliente}")
            print(f"   - Tipo: {tipo_solicitud}")
            print(f"   - Comentario: {comentario[:50]}..." if comentario and len(comentario) > 50 else f"   - Comentario: {comentario}")

            # Validar datos requeridos
            if not all([nombre, correo_cliente, tipo_solicitud, comentario]):
                print("❌ Error: Faltan datos requeridos")
                messages.error(request, '❌ Por favor completa todos los campos')
                return redirect('apl_euphoria:pagina_ventas')

            # PASO 2: Guardar PQR en la base de datos
            print("\n📝 [PASO 2] Guardando PQR en la base de datos...")

            with transaction.atomic():
                pqr = Pqr.objects.create(
                    nombre=nombre,
                    correo_cliente=correo_cliente,
                    tipo_solicitud=tipo_solicitud,
                    comentario=comentario,
                    estado='PENDIENTE'
                )
                print(f"✅ [PASO 2] PQR guardado con ID: {pqr.id_pqr}")

            # Verificar que se guardó
            existe = Pqr.objects.filter(id_pqr=pqr.id_pqr).exists()
            print(f"🔍 Verificación: ¿Existe en BD? {existe}")

            if not existe:
                print("❌ ERROR: PQR NO se guardó en BD")
                messages.error(request, '❌ Error al guardar tu mensaje. Intenta nuevamente.')
                return redirect('apl_euphoria:pagina_ventas')

            # PASO 3: Enviar email en segundo plano (no bloqueante)
            print("\n📧 [PASO 3] Programando envío de email...")

            def enviar_email_background():
                try:
                    print("   📮 Enviando email...")

                    # Renderizar template HTML
                    html_content = render_to_string('emails/email_pqr.html', {
                        'nombre': nombre,
                        'correo_cliente': correo_cliente,
                        'tipo_solicitud': pqr.get_tipo_solicitud_display(),
                        'comentario': comentario
                    })

                    asunto = f"Nueva solicitud PQR - {pqr.get_tipo_solicitud_display()}"
                    correo_html = EmailMultiAlternatives(
                        asunto,
                        '',  # texto plano
                        'soporteuphoria@gmail.com',
                        ['soporteuphoria@gmail.com'],
                    )

                    correo_html.attach_alternative(html_content, "text/html")
                    correo_html.send(fail_silently=True)

                    print("   ✅ Email enviado exitosamente")
                except Exception as e:
                    print(f"   ⚠️ Error al enviar email (no crítico): {e}")

            # Ejecutar envío de email en thread separado
            email_thread = threading.Thread(target=enviar_email_background, daemon=True)
            email_thread.start()
            print("✅ [PASO 3] Email programado en thread separado")

            # PASO 4: Mensaje de éxito
            print("\n✅ [PASO 4] Mensaje de éxito")
            messages.success(request, '¡Gracias! Tu mensaje ha sido enviado correctamente. Te responderemos pronto.')

            print("="*70)
            print("🎉 PQR GUARDADO Y EMAIL ENVIADO EXITOSAMENTE")
            print("="*70 + "\n")

            return redirect('apl_euphoria:pagina_ventas')

        except Exception as e:
            print(f"\n❌ ERROR CRÍTICO en EnviarPqrView: {e}")
            import traceback
            print(traceback.format_exc())
            print("="*70 + "\n")

            messages.error(request, '❌ Ocurrió un error al procesar tu mensaje. Por favor intenta nuevamente.')
            return redirect('apl_euphoria:pagina_ventas')


class PqrListView(ListView):
    model = Pqr
    template_name = "Pqr/listar_pqr.html"
    context_object_name = 'pqr_list'

    def get_queryset(self):
        return self.model.objects.all()

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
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
    template_name = 'Pqr/crear.html'  # ✅ Correcto con P mayúscula
    success_url = reverse_lazy('apl_euphoria:pqr_lista')

    def form_valid(self, form):
        """
        Guardar PQR con transacción atómica y verificación
        """
        print("\n" + "="*70)
        print("🔍 DEBUG PQR - INICIO form_valid()")
        print("="*70)

        try:
            # PASO 1: Guardar con transacción atómica
            print("📝 [PASO 1] Guardando PQR en BD...")

            with transaction.atomic():
                # Guardar el formulario
                pqr = form.save(commit=False)

                # Asegurar valores por defecto
                if not pqr.estado:
                    pqr.estado = 'PENDIENTE'

                print(f"   - Nombre: {pqr.nombre}")
                print(f"   - Email: {pqr.correo_cliente}")
                print(f"   - Tipo: {pqr.tipo_solicitud}")
                print(f"   - Estado: {pqr.estado}")

                # Guardar en BD
                pqr.save()

                print(f"✅ [PASO 1] PQR guardado con ID: {pqr.id_pqr}")

            # PASO 2: Verificar que realmente se guardó
            print("🔍 [PASO 2] Verificando guardado en BD...")
            existe = Pqr.objects.filter(id_pqr=pqr.id_pqr).exists()
            print(f"   ¿Existe en BD? {existe}")

            if not existe:
                print("❌ ERROR: PQR NO se guardó en BD")
                messages.error(self.request, '❌ Error: No se pudo guardar el PQR en la base de datos')
                return self.form_invalid(form)

            # PASO 3: Contar total de PQRs
            total = Pqr.objects.count()
            print(f"📊 [PASO 3] Total de PQRs en BD: {total}")

            # PASO 4: Mensaje de éxito
            print("✅ [PASO 4] Agregando mensaje de éxito...")
            messages.success(self.request, '¡PQR creado correctamente!')

            # PASO 5: Intentar enviar email (no bloqueante)
            print("📧 [PASO 5] Programando envío de email...")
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
                        print("✅ Email enviado exitosamente")
                    except Exception as e:
                        print(f"⚠️ Error enviando email (no crítico): {e}")

                email_thread = threading.Thread(target=enviar_email, daemon=True)
                email_thread.start()
                print("✅ Email programado en thread separado")
            except Exception as e:
                print(f"⚠️ Error programando email: {e}")

            print("="*70)
            print("🎉 PQR GUARDADO EXITOSAMENTE")
            print("="*70 + "\n")

            # Llamar al método padre para redirigir
            return super().form_valid(form)

        except Exception as e:
            print(f"\n❌ ERROR CRÍTICO en form_valid: {e}")
            import traceback
            print(traceback.format_exc())
            print("="*70 + "\n")

            messages.error(self.request, f'❌ Error al guardar PQR: {str(e)}')
            return self.form_invalid(form)

    def form_invalid(self, form):
        """
        Manejar formulario inválido
        """
        print("\n❌ FORMULARIO INVÁLIDO")
        print(f"Errores: {form.errors}")
        print("="*70 + "\n")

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

    # formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡PQR editado con éxito!')
        return super().form_valid(form)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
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

    # formato del mensaje de swetalert2
    def form_valid(self, form):
        messages.success(self.request, '¡PQR eliminado con éxito!')
        return super().form_valid(form)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar PQR'
        return context