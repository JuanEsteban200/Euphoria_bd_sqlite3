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
        if not cliente.email:
            # Si cliente no tiene email, usamos el del user asociado
            cliente.email = cliente.user.email
            cliente.save()
            reparados += 1
        elif cliente.user.email != cliente.email:
            # Si están diferentes, sincronizamos con el User
            cliente.user.email = cliente.email
            cliente.user.save()
            reparados += 1

    print(f"Clientes reparados: {reparados}")
