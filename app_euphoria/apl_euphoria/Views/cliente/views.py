from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.db.models import Q
from django.utils.dateparse import parse_date
from apl_euphoria.forms import ClienteForm
from apl_euphoria.models import Cliente
from apl_euphoria.mixins import PermissionRedirectMixin


class ClienteListView(ListView):
    model = Cliente
    template_name = "Clientes/lista_cliente.html"
    context_object_name = 'clientes'

    def get_queryset(self):
        qs = self.model.objects.select_related('user').all()
        req = self.request.GET

        tipo     = (req.get('tipo_documento') or '').strip()
        q_text   = (req.get('q')              or '').strip()
        telefono = (req.get('telefono')        or '').strip()
        desde    = (req.get('desde')           or '').strip()
        hasta    = (req.get('hasta')           or '').strip()

        if tipo:
            qs = qs.filter(Tipo_documento=tipo)

        if q_text:
            qs = qs.filter(
                Q(nombre_completo__icontains=q_text) |
                Q(user__username__icontains=q_text)  |
                Q(user__email__icontains=q_text)     |
                Q(numero_documento__icontains=q_text)|
                Q(numero_telefono__icontains=q_text)
            )

        if telefono:
            qs = qs.filter(numero_telefono__icontains=telefono)

        fecha_desde = parse_date(desde)
        fecha_hasta = parse_date(hasta)
        if fecha_desde:
            qs = qs.filter(fecha_registro__gte=fecha_desde)
        if fecha_hasta:
            qs = qs.filter(fecha_registro__lte=fecha_hasta)

        return qs.order_by('-fecha_registro')


class ClienteCreateView(CreateView):
    model = Cliente
    template_name = "Clientes/crear.html"
    form_class = ClienteForm
    success_url = reverse_lazy('apl_euphoria:cliente_lista')

    def form_valid(self, form):
        messages.success(self.request, "Cliente agregado exitosamente.")
        return super().form_valid(form)


class ClienteUpdateView(UpdateView):
    model = Cliente
    template_name = "Clientes/editar.html"
    form_class = ClienteForm
    success_url = reverse_lazy('apl_euphoria:cliente_lista')

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Cliente editado exitosamente.")
        return super().form_valid(form)


class ClienteDeleteView(PermissionRedirectMixin, DeleteView):
    model = Cliente
    template_name = "Clientes/eliminar.html"
    permission_required = 'apl_euphoria.delete_cliente'
    raise_exception = True
    success_url = reverse_lazy('apl_euphoria:cliente_lista')

    def form_valid(self, form):
        messages.success(self.request, "Cliente eliminado exitosamente.")
        return super().form_valid(form)