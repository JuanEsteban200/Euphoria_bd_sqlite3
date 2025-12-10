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


def superuser_or_admin_required(user):
    """
    Verifica que el usuario sea superusuario o tenga rol de administrador
    """
    if not user.is_authenticated:
        return False

    # Permitir superusuarios
    if user.is_superuser:
        return True

    # Verificar si tiene rol de administrador
    try:
        return hasattr(user, 'role') and user.role.is_admin()
    except Exception:
        return False


def get_profile_type(user):
    """
    Obtiene el tipo de perfil del usuario desde UserRole
    """
    try:
        if hasattr(user, 'role'):
            return user.role.get_role_display()
    except Exception:
        pass
    return 'Sin rol asignado'


@method_decorator([login_required, user_passes_test(superuser_or_admin_required)], name='dispatch')
class UserListView(ListView):
    model = User
    template_name = 'usuarios/user_list.html'
    context_object_name = 'users'
    paginate_by = 50
    ordering = '-date_joined'

    def get_queryset(self):
        queryset = User.objects.select_related('role').all()

        # --- FILTRO DE BÚSQUEDA GENERAL ---
        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(username__icontains=q) |
                Q(first_name__icontains=q) |
                Q(last_name__icontains=q) |
                Q(email__icontains=q)
            )

        # --- FILTRO POR ROL ---
        rol = self.request.GET.get('rol')
        if rol:
            queryset = queryset.filter(role__role=rol)

        # --- FILTRO POR ESTADO ACTIVO ---
        activo = self.request.GET.get('activo')
        if activo in ('0', '1'):
            queryset = queryset.filter(is_active=bool(int(activo)))

        # --- FILTRO POR STAFF ---
        staff = self.request.GET.get('staff')
        if staff in ('0', '1'):
            queryset = queryset.filter(is_staff=bool(int(staff)))

        return queryset.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        rows = []
        for user in context['users']:
            # Obtener rol desde UserRole
            rol_display = 'Sin rol'
            rol_value = None

            try:
                if hasattr(user, 'role'):
                    rol_display = user.role.get_role_display()
                    rol_value = user.role.role
            except Exception:
                pass

            rows.append({
                'user': user,
                'rol_display': rol_display,
                'rol_value': rol_value
            })

        context['rows'] = rows

        # Agregar opciones de roles para los filtros
        from customlogin.models import UserRole  # Ajusta el import
        context['role_choices'] = UserRole.ROLE_CHOICES

        return context


@method_decorator([login_required, user_passes_test(superuser_or_admin_required)], name='dispatch')
class UserUpdateView(FormView):
    template_name = 'usuarios/user_form.html'
    form_class = UserAdminForm

    def dispatch(self, request, *args, **kwargs):
        self.user_obj = get_object_or_404(User, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        return {
            'email': self.user_obj.email,
            'is_active': self.user_obj.is_active
        }

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.update({'user_instance': self.user_obj})
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['user_obj'] = self.user_obj

        # Mostrar contraseña temporal si existe en sesión
        key = f'last_reset_user_{self.user_obj.pk}'
        ctx['last_reset_password'] = self.request.session.pop(key, None)

        # Obtener rol desde UserRole
        ctx['profile'] = get_profile_type(self.user_obj)

        # Información adicional del rol
        try:
            if hasattr(self.user_obj, 'role'):
                ctx['user_role'] = self.user_obj.role
        except Exception:
            ctx['user_role'] = None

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
@user_passes_test(superuser_or_admin_required)
def toggle_user_active(request, pk):
    user = get_object_or_404(User, pk=pk)

    # Prevenir que se desactive a sí mismo
    if user == request.user:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'No puedes desactivar tu propia cuenta.'
            }, status=400)
        messages.error(request, 'No puedes desactivar tu propia cuenta.')
        return redirect('apl_euphoria:usuarios_lista')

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
@user_passes_test(superuser_or_admin_required)
def reset_user_password(request, pk):
    user = get_object_or_404(User, pk=pk)
    new_pwd = User.objects.make_random_password()
    user.set_password(new_pwd)
    user.save()

    # Guardar contraseña temporal en sesión para mostrar al admin una vez
    request.session[f'last_reset_user_{user.pk}'] = new_pwd

    messages.success(
        request,
        'Contraseña restablecida. Se mostrará temporalmente en la edición del usuario.'
    )
    return redirect('apl_euphoria:usuario_editar', pk=pk)


@login_required
@user_passes_test(superuser_or_admin_required)
def user_delete(request, pk):
    user = get_object_or_404(User, pk=pk)

    # Prevenir que se elimine a sí mismo
    if user == request.user:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'No puedes eliminar tu propia cuenta.'
            }, status=400)
        messages.error(request, 'No puedes eliminar tu propia cuenta.')
        return redirect('apl_euphoria:usuarios_lista')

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
@user_passes_test(superuser_or_admin_required)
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
    rol = request.GET.get('rol', '')
    activo = request.GET.get('activo', '')
    staff = request.GET.get('staff', '')

    # Construir queryset base con select_related para optimizar
    queryset = User.objects.select_related('role').all()

    # Aplicar filtros personalizados
    if q:
        queryset = queryset.filter(
            Q(username__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q) |
            Q(email__icontains=q)
        )

    if rol:
        queryset = queryset.filter(role__role=rol)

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
    order_columns = ['id', 'username', 'email', '', '', '']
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
        # Determinar rol desde UserRole
        rol_display = 'Sin rol'
        rol_badge_class = 'bg-secondary'
        rol_icon = 'fa-user-circle'

        try:
            if hasattr(user, 'role') and user.role:
                rol_display = user.role.get_role_display()

                # Asignar colores e iconos según el rol
                if user.role.role == 'ADMIN':
                    rol_badge_class = 'bg-danger'
                    rol_icon = 'fa-user-shield'
                elif user.role.role == 'VENDEDOR':
                    rol_badge_class = 'bg-info'
                    rol_icon = 'fa-user-tie'
                elif user.role.role == 'CLIENTE':
                    rol_badge_class = 'bg-success'
                    rol_icon = 'fa-user'
                elif user.role.role == 'PROVEEDOR':
                    rol_badge_class = 'bg-warning'
                    rol_icon = 'fa-truck'
        except Exception as e:
            logger.warning(f"Error al obtener rol del usuario {user.username}: {e}")

        # Badge de rol
        rol_html = f'''
            <span class="badge {rol_badge_class}">
                <i class="fas {rol_icon} me-1"></i>{rol_display}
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
            rol_html,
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