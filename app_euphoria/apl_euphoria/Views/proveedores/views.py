# Importación de módulos necesarios de Django
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect
from apl_euphoria.models import Proveedor
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.forms import ModelForm



# Vista basada en clase para listar Pagos
class ProveedorListView(ListView):
    model = Proveedor
    template_name = 'Proveedores/listar_proveedor.html'
    context_object_name = 'object_list'
    # paginate_by = 10  # Número de clientes por página

# Método para agregar contexto adicional al template
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Lista de Proveedores'
        context['Proveedor'] =  'Proveedor'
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
            self.object_list = Proveedor.objects.filter(nombre__icontains=search)
        else:
            self.object_list = Proveedor.objects.all()
        context = self.get_context_data(object_list=self.object_list)
        return self.render_to_response(context)
    

    #def get_queryset(self):
        #query = self.request.GET.get('q')  # recibe lo que se escribe en el buscador
       # if query:
         #   return Cliente.objects.filter(nombre__icontains=query)
        #return Cliente.objects.all()
        
    
# Vista para crear nuevos pagos  
class ProveedorCreateView(CreateView):
    model = Proveedor
    template_name = 'Proveedores/crear.html'
    fields = ['nombre', 'direccion', 'telefono', 'correo']
    success_url =  reverse_lazy('apl_euphoria:proveedor_lista')  # Redirige a la lista al guardar
    
    # Mensaje de éxito que se mostrará con SweetAlert2
    def form_valid(self, form):
        messages.success(self.request, '¡Proveedor creado con éxito!')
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
        context["titulo"] = 'Crear nuevo proveedor'
        context["mensaje"] = 'Ingrese los datos del proveedor'
        return context
    


# Vista para editar pagos existentes
class ProveedorUpdateView(UpdateView):
    model = Proveedor
    template_name = 'Proveedores/editar.html'
    fields = ['nombre', 'direccion', 'telefono', 'correo']
    success_url = reverse_lazy('apl_euphoria:proveedor_lista')  # Redirige a la lista al guardar
    
    # Mensaje de éxito que se mostrará con SweetAlert2
    def form_valid(self, form):
        messages.success(self.request, '¡Proveedor editado exitosamente!')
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
        context['titulo'] = 'Editar Proveedor'
        context['mensaje'] = 'Actualiza la información del Proveedor'
        return context
    
# Vista para eliminar pagos 
class ProveedorDeleteView(DeleteView):
    model = Proveedor
    template_name = 'Proveedores/eliminar.html'
    success_url = reverse_lazy('apl_euphoria:proveedor_lista')  # Redirige a la lista de proveedores
    
    # Mensaje de éxito que se mostrará con SweetAlert2
    def form_valid(self, form):
        messages.success(self.request, '¡Proveedor eliminado exitosamente!')
        return super().form_valid(form)
  
    # Método decorado para interceptar peticiones
    def dispatch(self, request, *args, **kwargs):
        print("Interceptando en dispatch")
        
        return super().dispatch(request, *args, **kwargs)
    
    # Agrega contexto adicional al template  
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = 'Eliminar Proveedor'
        return context