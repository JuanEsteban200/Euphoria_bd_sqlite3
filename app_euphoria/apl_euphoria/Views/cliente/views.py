from django.shortcuts import render
from django.http import HttpResponse
from apl_euphoria.models import Cliente
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from apl_euphoria.forms import ClienteForm

# Create your views here.

class ClienteListView(ListView):
    model = Cliente
    template_name = "Clientes/lista_cliente.html"
    context_object_name = 'clientes'

    def get_queryset(self):
        return self.model.objects.all()

class ClienteCreateView(CreateView):
    model = Cliente
    template_name = "Clientes/crear.html"
    form_class = ClienteForm

    def get_success_url(self):
        messages.success(self.request, "Cliente agregado exitosamente.")
        return reverse_lazy('apl_euphoria:cliente_lista')

class ClienteUpdateView(UpdateView):
    model = Cliente
    template_name = "Clientes/editar.html"
    form_class = ClienteForm

    def get_success_url(self):
        messages.success(self.request, "Cliente editado exitosamente.")
        return reverse_lazy('apl_euphoria:cliente_lista')

    def get_form_kwargs(self):
        """
        Pasamos la instancia del cliente al formulario, para que éste
        pueda cargar los datos del usuario asociado (username, email, etc.)
        """
        kwargs = super().get_form_kwargs()
        kwargs['instance'] = self.get_object()
        return kwargs

    def form_valid(self, form):
        """
        Guarda tanto los datos del cliente como del usuario.
        """
        form.save()
        return super().form_valid(form)

class ClienteDeleteView(DeleteView):
    model = Cliente
    template_name = "Clientes/eliminar.html"

    def get_success_url(self):
        messages.success(self.request, "Cliente eliminado exitosamente.")
        return reverse_lazy('apl_euphoria:cliente_lista')