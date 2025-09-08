from django.shortcuts import render
from django.contrib.auth.views import LoginView,LogoutView
from django.contrib.auth import login,logout
from django.views.generic import RedirectView


#logica del login 

class login_view(LoginView):
    template_name = 'login.html'
    
    def get_context_data(self, **kwargs):
       contex = super().get_context_data(**kwargs)
       
       contex['titulo'] = 'Iniciar Sesion'
       return contex
   
class LogoutredirectView(RedirectView):
    pattern_name = 'login/'
    
    def dispatch(self, request, *args, **kwargs):
        logout(request)
        return super().dispatch(request, *args, **kwargs)
