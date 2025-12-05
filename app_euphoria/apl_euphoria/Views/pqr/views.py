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

class EnviarPqrView(View):

    def post(self, request, *args, **kwargs):

        nombre = request.POST.get("nombre")
        correo_cliente = request.POST.get("correo_cliente")
        calificacion = request.POST.get("calificacion")
        comentario = request.POST.get("comentario")

        # GUARDAR EN BD 👇
        from apl_euphoria.models import Pqr
        Pqr.objects.create(
            nombre=nombre,
            correo_cliente=correo_cliente,
            calificacion=calificacion,
            comentario=comentario
        )
        

        # Enviar correo
        html_content = render_to_string('emails/email_pqr.html', {
            'nombre': nombre,
            'correo_cliente': correo_cliente,
            'calificacion': calificacion,
            'comentario': comentario
        })

        correo_html = EmailMultiAlternatives(
            "Nueva solicitud PQR",
            '',
            'soporteuphoria@gmail.com',
            ['soporteuphoria@gmail.com'],
        )
        correo_html.attach_alternative(html_content, "text/html")
        correo_html.send()

        # Mensaje de éxito
        messages.success(request, "¡Tu PQR fue enviado con éxito!")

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


class PqrCreateView(CreateView):
    model = Pqr
    template_name = "Pqr/crear.html"
    form_class = PqrForm
    success_url = reverse_lazy('apl_euphoria:pqr_lista')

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


class PqrUpdateView(UpdateView):
    model = Pqr
    template_name = "Pqr/editar.html"
    form_class = PqrForm
    success_url = reverse_lazy('apl_euphoria:pqr_lista')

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


class PqrDeleteView(DeleteView):
    model = Pqr
    template_name = "Pqr/eliminar.html"
    success_url = reverse_lazy('apl_euphoria:pqr_lista')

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
