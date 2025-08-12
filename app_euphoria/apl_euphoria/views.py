from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect,render
from apl_euphoria.models import Pedido
from django.http import JsonResponse
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from apl_euphoria.forms import PedidoForm 
from django.contrib import messages
from dal import autocomplete

# Create your views here.
# productos
# def Productos(request):
#     return render(request, 'productos.html')

# # administrador
# def Administrador(request):
#     return render(request, 'administrador.html')
# #compras
# def Compras(request):
#     return render(request, 'compras.html')
# # ventas
# def Ventas(request):
#     return render(request, 'ventas.html')
# #vendedor
# def Vendedor(request):
#     return render(request, 'vendedor.html')

# # clientes
# def Clientes(request):
#     clientes =  {
#         'client': Cliente.objects.all()
#         } 
#     return render(request,'clientes.html', {'cliente': clientes})

# #proveedor
# def Proveedor(request):
#     return render(request,'proveedores.html')

# #pedido
# def Pedido(request):
#     return render(request,'pedidos.html')

# #pago
# def Pago(request):
#     return render(request,'pagos.html')

# #factura
# def Factura(request):
#     return render(request,'factura.html')

# #detallepedido
# def DetallePedido(request):
#     return render(request,'detallepedido.html')
# #pqr
# def Pqr(request):
#     return render(request,'pqr.html')
# def vista1(request):
#     return HttpResponse("esta es mi primera vista")
# #marca cosmeticos
# def Marcacosmeticos(request):
#     return render(request,'marcacosmeticos.html')

# def vista2(request):
#     persona = {
#         'nombre': 'Edward',
#         'edad': 30,
#         'correo': 'edward@example.com'
#     }
#     return HttpResponse(persona)

# def vista3(request):
#     return render(request, 'index.html')
# #Categoria
# def Categoria(request):
#     return render(request,'Categoria.html')

def index(request):
    return render(request, 'index.html')

def gestion(request):
    return render(request, 'home.html')