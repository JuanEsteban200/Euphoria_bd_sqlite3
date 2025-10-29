# Script para Actualizar Roles de Superusuarios Existentes

## Ejecutar en Django Shell

```bash
python manage.py shell
```

Luego ejecutar:

```python
from django.contrib.auth.models import User
from customlogin.models import UserRole

# Actualizar superusuarios y staff a ADMIN
superusers = User.objects.filter(is_superuser=True) | User.objects.filter(is_staff=True)

for user in superusers:
    role, created = UserRole.objects.get_or_create(user=user)
    if role.role != 'ADMIN':
        role.role = 'ADMIN'
        role.save()
        print(f"✅ Usuario {user.username} actualizado a ADMIN")
    else:
        print(f"ℹ️ Usuario {user.username} ya es ADMIN")

print("\n🎉 ¡Actualización completada!")
```

## O ejecutar directamente:

```bash
python manage.py shell -c "
from django.contrib.auth.models import User
from customlogin.models import UserRole

superusers = User.objects.filter(is_superuser=True) | User.objects.filter(is_staff=True)
for user in superusers:
    role, created = UserRole.objects.get_or_create(user=user)
    if role.role != 'ADMIN':
        role.role = 'ADMIN'
        role.save()
        print(f'✅ {user.username} → ADMIN')
print('🎉 ¡Listo!')
"
```

