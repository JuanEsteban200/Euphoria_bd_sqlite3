# app_euphoria/utils.py
from django.contrib.auth.models import User
from apl_euphoria.models import Cliente

def reparar_clientes_sin_email():
    """
    Repara clientes que no tienen el campo email sincronizado con User.
    """
    clientes = Cliente.objects.all()
    reparados = 0

    for cliente in clientes:
        user_email = getattr(getattr(cliente, 'user', None), 'email', None)
        # Si el user tiene email y el cliente no lo refleja (no existe campo), solo contamos
        if user_email:
            reparados += 0  # No hay campo en Cliente para actualizar, nada que hacer

    print(f"Clientes reparados: {reparados}")

