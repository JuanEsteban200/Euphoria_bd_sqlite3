from django.views.generic import ListView, FormView
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils.decorators import method_decorator
from apl_euphoria.forms import UserAdminForm
from django.db.models import Q
from django.http import JsonResponse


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
    ordering = '-date_joined'

    def get_queryset(self):
        queryset = User.objects.select_related(
            'administrador', 'vendedor', 'cliente'
        ).all()

        # --- FILTRO DE BÚSQUEDA GENERAL ---
        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(username__icontains=q) |
                Q(first_name__icontains=q) |
                Q(last_name__icontains=q) |
                Q(email__icontains=q)
            )

        # --- FILTRO POR PERFIL ---
        perfil = self.request.GET.get('perfil')
        if perfil:
            if perfil == 'Administrador':
                queryset = queryset.filter(administrador__isnull=False)
            elif perfil == 'Vendedor':
                queryset = queryset.filter(vendedor__isnull=False)
            elif perfil == 'Cliente':
                queryset = queryset.filter(cliente__isnull=False)

        # --- FILTRO POR ESTADO ACTIVO ---
        activo = self.request.GET.get('activo')
        if activo in ('0', '1'):
            queryset = queryset.filter(is_active=bool(int(activo)))

        # --- FILTRO POR STAFF ---
        staff = self.request.GET.get('staff')
        if staff in ('0', '1'):
            queryset = queryset.filter(is_staff=bool(int(staff)))

        return queryset.distinct()  # Importante si usas select_related con relaciones múltiples

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        rows = []
        for user in context['users']:
            profile = 'Cliente'  # Valor por defecto
            if hasattr(user, 'administrador') and user.administrador:
                profile = 'Administrador'
            elif hasattr(user, 'vendedor') and user.vendedor:
                profile = 'Vendedor'
            elif hasattr(user, 'cliente') and user.cliente:
                profile = 'Cliente'

            rows.append({
                'user': user,
                'profile': profile
            })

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

    # Si es una petición AJAX, devolver JSON
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'is_active': user.is_active,
            'message': f'Usuario {"activado" if user.is_active else "desactivado"} correctamente.'
        })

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
        username = user.username
        user.delete()

        # Si es una petición AJAX, devolver JSON
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Usuario {username} eliminado correctamente.'
            })

        messages.success(request, 'Usuario eliminado correctamente.')
        return redirect('apl_euphoria:usuarios_lista')
    return render(request, 'usuarios/user_confirm_delete.html', {'user_obj': user})


@login_required
@user_passes_test(staff_required)
def usuarios_datatable_json(request):
    """
    Vista que devuelve datos JSON para DataTables con server-side processing
    """
    import logging
    logger = logging.getLogger(__name__)
    logger.info("=== Iniciando usuarios_datatable_json ===")
    
    # Parámetros de DataTables
    draw = int(request.GET.get('draw', 1))
    start = int(request.GET.get('start', 0))
    length = int(request.GET.get('length', 10))
    
    logger.info(f"Parámetros: draw={draw}, start={start}, length={length}")
    search_value = request.GET.get('search[value]', '').strip()
    order_column_index = int(request.GET.get('order[0][column]', 0))
    order_direction = request.GET.get('order[0][dir]', 'desc')

    # Filtros personalizados
    q = request.GET.get('q', '').strip()
    perfil = request.GET.get('perfil', '')
    activo = request.GET.get('activo', '')
    staff = request.GET.get('staff', '')

    # Construir queryset base
    queryset = User.objects.all()

    # Aplicar filtros personalizados
    if q:
        queryset = queryset.filter(
            Q(username__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q) |
            Q(email__icontains=q)
        )

    if perfil:
        if perfil == 'Administrador':
            queryset = queryset.filter(administrador__isnull=False)
        elif perfil == 'Vendedor':
            queryset = queryset.filter(vendedor__isnull=False)
        elif perfil == 'Cliente':
            queryset = queryset.filter(cliente__isnull=False)

    if activo in ('0', '1'):
        queryset = queryset.filter(is_active=bool(int(activo)))

    if staff in ('0', '1'):
        queryset = queryset.filter(is_staff=bool(int(staff)))

    # Aplicar búsqueda de DataTables (si existe)
    if search_value:
        queryset = queryset.filter(
            Q(username__icontains=search_value) |
            Q(email__icontains=search_value) |
            Q(first_name__icontains=search_value) |
            Q(last_name__icontains=search_value)
        )

    # Total de registros
    records_total = User.objects.count()
    records_filtered = queryset.count()

    # Ordenamiento
    order_columns = ['id', 'username', 'email', '', '', '']  # Columnas ordenables
    order_column = order_columns[order_column_index] if order_column_index < len(order_columns) else 'id'

    if order_column:
        if order_direction == 'desc':
            order_column = f'-{order_column}'
        queryset = queryset.order_by(order_column)

    # Paginación
    users = queryset[start:start + length]

    # Construir datos para DataTables
    data = []
    for user in users:
        # Determinar perfil
        profile = 'Ninguno'
        profile_badge_class = 'bg-secondary'
        profile_icon = 'fa-user-circle'

        try:
            if hasattr(user, 'administrador') and user.administrador:
                profile = 'Administrador'
                profile_badge_class = 'bg-danger'
                profile_icon = 'fa-user-shield'
            elif hasattr(user, 'vendedor') and user.vendedor:
                profile = 'Vendedor'
                profile_badge_class = 'bg-info'
                profile_icon = 'fa-user-tie'
            elif hasattr(user, 'cliente') and user.cliente:
                profile = 'Cliente'
                profile_badge_class = 'bg-success'
                profile_icon = 'fa-user'
        except Exception:
            pass  # Mantener perfil como 'Ninguno'

        # Badge de perfil
        profile_html = f'''
            <span class="badge {profile_badge_class}">
                <i class="fas {profile_icon} me-1"></i>{profile}
            </span>
        '''

        # Badge de estado
        if user.is_active:
            estado_html = '<span class="badge bg-success"><i class="fas fa-check-circle me-1"></i>Activo</span>'
        else:
            estado_html = '<span class="badge bg-danger"><i class="fas fa-times-circle me-1"></i>Inactivo</span>'

        # Botones de acción
        acciones_html = f'''
            <div class="btn-group" role="group">
                <a class="btn btn-sm btn-primary"
                   href="/usuarios/{user.pk}/editar/"
                   title="Editar usuario">
                    <i class="fas fa-edit"></i>
                </a>
                <a class="btn btn-sm {'btn-warning' if user.is_active else 'btn-success'}"
                   href="/usuarios/{user.pk}/toggle-active/"
                   title="{'Desactivar' if user.is_active else 'Activar'} usuario">
                    <i class="fas {'fa-user-slash' if user.is_active else 'fa-user-check'}"></i>
                </a>
                <a class="btn btn-sm btn-info"
                   href="/usuarios/{user.pk}/reset-password/"
                   title="Restablecer contraseña">
                    <i class="fas fa-key"></i>
                </a>
                <button class="btn btn-sm btn-danger btn-eliminar"
                        data-url="/usuarios/{user.pk}/eliminar/"
                        data-username="{user.username}"
                        title="Eliminar usuario">
                    <i class="fas fa-trash-alt"></i>
                </button>
            </div>
        '''

        data.append([
            user.id,
            user.username,
            user.email,
            profile_html,
            estado_html,
            acciones_html
        ])

    # Respuesta JSON para DataTables
    logger.info(f"Devolviendo {len(data)} usuarios. Total: {records_total}, Filtrados: {records_filtered}")
    
    response_data = {
        'draw': draw,
        'recordsTotal': records_total,
        'recordsFiltered': records_filtered,
        'data': data
    }
    
    logger.info("=== Fin usuarios_datatable_json ===")
    return JsonResponse(response_data)


