# Importación de módulos necesarios de Django
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect
from apl_euphoria.models import Vendedor
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.forms import ModelForm
from apl_euphoria.forms import VendedorForm



# Vista basada en clase para listar Pagos
class VendedorListView(ListView):
    model = Vendedor
    template_name = 'Vendedor/listar.html'
    context_object_name = 'vendedores'
    # paginate_by = 10  # Número de clientes por página

# Método para agregar contexto adicional al template
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de vendedores'
        context['Vendedor'] = 'Vendedor'
        return context

    # dispatch método para interceptar las peticiones
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
       print("Interceptando en dispatch")
       
       return super().dispatch(request, *args, **kwargs)
    
     # Maneja las peticiones GET con posibilidad de búsqueda
    def get(self, request, *args, **kwargs):
        search = request.GET.get('b', '')
        if search:
            self.object_list = Vendedor.objects.filter(nombre__icontains=search)
        else:
            self.object_list = Vendedor.objects.all()
        context = self.get_context_data(object_list=self.object_list)
        return self.render_to_response(context)
    

    #def get_queryset(self):
        #query = self.request.GET.get('q')  # recibe lo que se escribe en el buscador
       # if query:
         #   return Cliente.objects.filter(nombre__icontains=query)
        #return Cliente.objects.all()
        
    
# Vista para crear nuevos pagos  
class VendedorCreateView(CreateView):
    model = Vendedor
    template_name = 'Vendedor/agregar.html'
    form_class = VendedorForm
    success_url =  reverse_lazy('apl_euphoria:vendedor_lista')  # Redirige a la lista al guardar
    
    # Mensaje de éxito que se mostrará con SweetAlert2
    def form_valid(self, form):
        messages.success(self.request, '¡Vendedor creado con éxito!')
        return super().form_valid(form)
    

    # Método decorado para interceptar peticiones
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        return super().dispatch(request, *args, **kwargs)

     # Maneja peticiones GET (mostrar formulario vacío)
    def get(self, request, *args, **kwargs):
        print("Entrando al GET")
        return super().get(request, *args, **kwargs)
    
    # Maneja peticiones POST (procesar formulario)
    def post(self, request, *args, **kwargs):
        print("Entrando al POST")
        return super().post(request, *args, **kwargs)
    
     # Agrega contexto adicional al template
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["titulo"] = 'Crear nuevo vendedor'
        context["mensaje"] = 'Ingrese los datos del formulario'
        return context
    


# Vista para editar pagos existentes
class VendedorUpdateView(UpdateView):
    model = Vendedor
    template_name = 'Vendedor/editar.html'
    form_class = VendedorForm
    success_url = reverse_lazy('apl_euphoria:vendedor_lista')  # Redirige a la lista al guardar
    
    # Mensaje de éxito que se mostrará con SweetAlert2
    def form_valid(self, form):
        messages.success(self.request, '¡Vendedor editado exitosamente!')
        return super().form_valid(form)
    
    # Método decorado para interceptar peticiones
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        print("Entrando al método dispatch")
        return super().dispatch(request, *args, **kwargs)
    
     # Maneja peticiones GET (mostrar formulario vacío)
    def get(self, request, *args, **kwargs):
        print("Método GET ejecutado - mostrar formulario con datos")
        return super().get(request, *args, **kwargs)
    
        # Maneja peticiones POST (procesar formulario)
    def post(self, request, *args, **kwargs):
        print("Método POST ejecutado - procesar formulario")
        return super().post(request, *args, **kwargs)
 
    # Agrega contexto adicional al template
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Editar Vendedor'
        context['mensaje'] = 'Actualiza la información del Vendedor'
        return context
    
# Vista para eliminar pagos 
class VendedorDeleteView(DeleteView):
    model = Vendedor
    template_name = 'Vendedor/eliminar.html'
    form_class = VendedorForm
    success_url = reverse_lazy('apl_euphoria:vendedor_lista')  # Redirige a la lista de vendedores
    
    # Mensaje de éxito que se mostrará con SweetAlert2
    def form_valid(self, form):
        messages.success(self.request, '¡Vendedor eliminado exitosamente!')
        return super().form_valid(form)
  
    # Método decorado para interceptar peticiones
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        
        return super().dispatch(request, *args, **kwargs)
    
    # Agrega contexto adicional al template  
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Vendedor'
        return context