from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import UserRole


class UserRoleInline(admin.StackedInline):
    model = UserRole
    can_delete = False
    verbose_name_plural = 'Rol'
    fields = ['role', 'is_active']


class UserAdmin(BaseUserAdmin):
    inlines = (UserRoleInline,)
    list_display = ['username', 'email', 'first_name', 'last_name', 'get_role', 'is_staff']
    list_filter = ['is_staff', 'is_superuser', 'is_active', 'role__role']

    def get_role(self, obj):
        try:
            return obj.role.get_role_display()
        except UserRole.DoesNotExist:
            return 'Sin rol'
    get_role.short_description = 'Rol'


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'is_active', 'created_at', 'updated_at']
    list_filter = ['role', 'is_active', 'created_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Información del Usuario', {
            'fields': ('user',)
        }),
        ('Rol y Estado', {
            'fields': ('role', 'is_active')
        }),
        ('Fechas', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

