from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.generic import ListView
from apl_euphoria.models import Pqr, Cliente, Administrador
from dal import autocomplete
from apl_euphoria.forms import PqrForm
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.contrib import messages
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.views import View
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.views import View
from django.shortcuts import render, redirect
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from apl_euphoria.mixins import PermissionRedirectMixin

class EnviarPqrView(View):

    def post(self, request, *args, **kwargs):
        nombre = request.POST.get("nombre")
        correo_cliente = request.POST.get("correo_cliente")
        calificacion = request.POST.get("calificacion")
        comentario = request.POST.get("comentario")

        # Carga plantilla HTML
        html_content = render_to_string('emails/email_pqr.html', {
            'nombre': nombre,
            'correo_cliente': correo_cliente,
            'calificacion': calificacion,
            'comentario': comentario
        })

        asunto = "Nueva solicitud PQR"
        correo_html = EmailMultiAlternatives(
            asunto,
            '',  # texto plano
            'soporteuphoria@gmail.com',
            ['soporteuphoria@gmail.com'],
        )

        correo_html.attach_alternative(html_content, "text/html")
        correo_html.send()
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


class PqrCreateView(PermissionRedirectMixin, CreateView):
    model = Pqr
    template_name = "Pqr/crear.html"
    form_class = PqrForm
    success_url = reverse_lazy('apl_euphoria:pqr_lista')
    permission_required = 'apl_euphoria.add_pqr'
    raise_exception = True

    def form_valid(self, form):
        # Mensaje de éxito en SweetAlert2
        messages.success(self.request, '¡PQR agregado con éxito!')
        response = super().form_valid(form)

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Crear PQR'
        return context
    # Vista para autocompletar cliente


class ClienteAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Cliente.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


class AdministradorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Administrador.objects.all()
        if self.q:
            qs = qs.filter(nombre__icontains=self.q)
        return qs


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