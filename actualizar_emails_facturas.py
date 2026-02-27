"""
Script para actualizar los emails de las facturas existentes
Este script actualiza las facturas que no tienen email pero pertenecen a pedidos web
"""

import os
import django
import sys

# Configurar Django
sys.path.append(r'C:\Users\Juan Carlos 12082006\Downloads\Euphoria_bd_sqlite3\app_euphoria')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings')
django.setup()

from apl_euphoria.models import Factura

def actualizar_emails_facturas():
    """Actualiza los emails de las facturas desde los pedidos web"""

    print("=" * 80)
    print("ACTUALIZACIÓN DE EMAILS EN FACTURAS")
    print("=" * 80)
    print()

    # Obtener todas las facturas
    facturas = Factura.objects.all()
    total_facturas = facturas.count()

    print(f"📋 Total de facturas encontradas: {total_facturas}")
    print()

    facturas_actualizadas = 0
    facturas_con_email = 0
    facturas_sin_pedido_web = 0
    facturas_sin_email_disponible = 0

    for factura in facturas:
        # Si ya tiene email, contarlo pero no actualizar
        if factura.email:
            facturas_con_email += 1
            continue

        # Si no es pedido web, saltarlo
        if not factura.venta.id_pedido_web:
            facturas_sin_pedido_web += 1
            continue

        # Obtener el email del pedido web
        pedido = factura.venta.id_pedido_web
        email_nuevo = None

        # PRIORIDAD 1: Email del pedido web
        if hasattr(pedido, 'email') and pedido.email:
            email_nuevo = pedido.email
        # PRIORIDAD 2: Email del cliente asociado
        elif hasattr(pedido, 'cliente') and pedido.cliente:
            cliente = pedido.cliente
            # Intentar User.email
            if hasattr(cliente, 'user') and hasattr(cliente.user, 'email') and cliente.user.email:
                email_nuevo = cliente.user.email
            # Intentar cliente.email directo
            elif hasattr(cliente, 'email') and cliente.email:
                email_nuevo = cliente.email

        if email_nuevo:
            factura.email = email_nuevo
            factura.save()
            facturas_actualizadas += 1
            print(f"✅ Factura {factura.numero_factura} actualizada con email: {email_nuevo}")
        else:
            facturas_sin_email_disponible += 1
            print(f"⚠️  Factura {factura.numero_factura} (Pedido Web) sin email disponible")

    print()
    print("=" * 80)
    print("RESUMEN DE ACTUALIZACIÓN")
    print("=" * 80)
    print(f"Total de facturas:                     {total_facturas}")
    print(f"Facturas que ya tenían email:          {facturas_con_email}")
    print(f"Facturas de ventas presenciales:       {facturas_sin_pedido_web}")
    print(f"Facturas actualizadas con email:       {facturas_actualizadas}")
    print(f"Facturas sin email disponible:         {facturas_sin_email_disponible}")
    print()

    if facturas_actualizadas > 0:
        print(f"✅ Se actualizaron {facturas_actualizadas} facturas exitosamente")
    else:
        print("ℹ️  No se encontraron facturas que necesitaran actualización")

    if facturas_sin_email_disponible > 0:
        print(f"\n⚠️  ATENCIÓN: Hay {facturas_sin_email_disponible} facturas de pedidos web sin email")
        print("   Deberías revisar los pedidos web para asegurarte de que tengan email")

if __name__ == "__main__":
    try:
        actualizar_emails_facturas()
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
