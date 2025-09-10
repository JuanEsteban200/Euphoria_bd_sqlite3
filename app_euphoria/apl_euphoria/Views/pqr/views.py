from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect,render
from django.views.generic import ListView
from apl_euphoria.models import Pqr,Cliente,Administrador
from dal import autocomplete
from apl_euphoria.forms import PqrForm
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.contrib import messages
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.views import View
from django.core.mail import send_mail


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
    
    #formato del mensaje de swetalert2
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
    
    #formato del mensaje de swetalert2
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

class EnviarPqrView(View):
    form_class = PqrForm
    template_name = "Pagina_Ventas/Pagina-Ventas.html"

    def get(self, request, *args, **kwargs):
        # Renderizar el formulario vacío
        form = self.form_class()
        return render(request, self.template_name, {"form": form})

    def post(self, request, *args, **kwargs):
        form = self.form_class(request.POST)
        if form.is_valid():
            pqr = form.save()

       
            try:
                send_mail(
                   
                    "jhonmor777@gmail.com",   # remitente
                    ["soporteuphoria@gmail.com"], # destinatario
                    fail_silently=False,
                )
                messages.success(request, "¡Tu PQRS fue enviado con éxito!")
            except Exception as e:
                messages.error(request, f"Error al enviar el correo: {e}")

            # Recargar la misma página con el form vacío y mensaje
            return render(request, self.template_name, {"form": self.form_class()})

        # Si el formulario es inválido
        messages.error(request, "Hubo un error al enviar tu PQRS. Verifica los campos.")
        return render(request, self.template_name, {"form": form})

    