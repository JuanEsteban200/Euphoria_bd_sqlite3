from django.views.generic import ListView, FormView
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils.decorators import method_decorator
from apl_euphoria.forms import UserAdminForm


def staff_required(user):
    return user.is_active and user.is_staff


def get_profile_type(user):
    try:
        if hasattr(user, 'administrador') and user.administrador:
            return 'Administrador'
    except Exception:
        pass
    try:
        if hasattr(user, 'vendedor') and user.vendedor:
            return 'Vendedor'
    except Exception:
        pass
    try:
        if hasattr(user, 'cliente') and user.cliente:
            return 'Cliente'
    except Exception:
        pass
    return 'Ninguno'


@method_decorator([login_required, user_passes_test(staff_required)], name='dispatch')
class UserListView(ListView):
    model = User
    template_name = 'usuarios/user_list.html'
    context_object_name = 'users'
    paginate_by = 50

    def get_queryset(self):
        return User.objects.all().order_by('-date_joined')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        rows = []
        for u in context.get('users'):
            rows.append({'user': u, 'profile': get_profile_type(u)})
        context['rows'] = rows
        return context


@method_decorator([login_required, user_passes_test(staff_required)], name='dispatch')
class UserUpdateView(FormView):
    template_name = 'usuarios/user_form.html'
    form_class = UserAdminForm

    def dispatch(self, request, *args, **kwargs):
        self.user_obj = get_object_or_404(User, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        return {'email': self.user_obj.email, 'is_active': self.user_obj.is_active}

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        # pasar la instancia para validaciones de unicidad
        kwargs.update({'user_instance': self.user_obj})
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['user_obj'] = self.user_obj
        # mostrar contraseña temporal si existe en sesión
        key = f'last_reset_user_{self.user_obj.pk}'
        ctx['last_reset_password'] = self.request.session.pop(key, None)
        ctx['profile'] = get_profile_type(self.user_obj)
        return ctx

    def form_valid(self, form):
        self.user_obj.email = form.cleaned_data['email']
        self.user_obj.is_active = form.cleaned_data['is_active']
        password = form.cleaned_data.get('password')
        if password:
            self.user_obj.set_password(password)
        self.user_obj.save()
        messages.success(self.request, 'Usuario actualizado correctamente.')
        return redirect(reverse_lazy('apl_euphoria:usuarios_lista'))


@login_required
@user_passes_test(staff_required)
def toggle_user_active(request, pk):
    user = get_object_or_404(User, pk=pk)
    user.is_active = not user.is_active
    user.save()
    messages.success(request, f'Usuario {"activado" if user.is_active else "desactivado"}.')
    return redirect('apl_euphoria:usuarios_lista')


@login_required
@user_passes_test(staff_required)
def reset_user_password(request, pk):
    user = get_object_or_404(User, pk=pk)
    new_pwd = User.objects.make_random_password()
    user.set_password(new_pwd)
    user.save()
    # Guardar contraseña temporal en sesión para mostrar al admin una vez
    request.session[f'last_reset_user_{user.pk}'] = new_pwd
    messages.success(request, 'Contraseña restablecida. Se mostrará temporalmente en la edición del usuario.')
    return redirect('apl_euphoria:usuario_editar', pk=pk)


@login_required
@user_passes_test(staff_required)
def user_delete(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        user.delete()
        messages.success(request, 'Usuario eliminado correctamente.')
        return redirect('apl_euphoria:usuarios_lista')
    return render(request, 'usuarios/user_confirm_delete.html', {'user_obj': user})
