"""
Script para verificar por qué los detalles del pedido no aparecen en el PDF al reenviar
"""
import os
import sys
import django

# Añadir el directorio del proyecto al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app_euphoria.settings.dev')
django.setup()

from apl_euphoria.models import Factura, Venta
from carrito.models import PedidoCarrito, DetallePedidoCarrito

def verificar_detalles_facturas():
    """Verifica los detalles de todas las facturas de pedidos web"""

    print("\n" + "="*80)
    print("VERIFICACIÓN DE DETALLES EN FACTURAS DE PEDIDOS WEB")
    print("="*80 + "\n")

    # Obtener facturas de pedidos web
    try:
        facturas = Factura.objects.filter(
            venta__id_pedido_web__isnull=False
        ).select_related('venta', 'venta__id_pedido_web')[:5]  # Solo las primeras 5

        total_facturas = facturas.count()
        print(f"Total de facturas de pedidos web (primeras 5): {total_facturas}\n")

        if total_facturas == 0:
            print("⚠️ No hay facturas de pedidos web en la base de datos")

            # Verificar si hay pedidos web
            total_pedidos = PedidoCarrito.objects.all().count()
            print(f"Total de pedidos web: {total_pedidos}")

            if total_pedidos > 0:
                print("\n📋 Mostrando algunos pedidos web:")
                for pedido in PedidoCarrito.objects.all()[:3]:
                    print(f"   - {pedido.numero_pedido}: {pedido.cliente.nombre_completo}")
                    detalles = pedido.detalles.all().count()
                    print(f"     Detalles: {detalles}")
            return

        for factura in facturas:
            print(f"\n{'─'*80}")
            print(f"📄 FACTURA: {factura.numero_factura}")
            print(f"   Cliente: {factura.nombre_cliente}")
            print(f"   Email: {factura.email}")
            print(f"   Estado: {factura.estado}")
            print(f"   Total: ${factura.total:,.2f}")

            venta = factura.venta
            print(f"\n💰 VENTA ID: {venta.id_venta}")
            print(f"   Total: ${venta.total:,.2f}")
            print(f"   Fecha: {venta.fecha}")

            pedido_web = venta.id_pedido_web
            if pedido_web:
                print(f"\n🛒 PEDIDO WEB: {pedido_web.numero_pedido}")
                print(f"   ID: {pedido_web.id}")
                print(f"   Cliente: {pedido_web.cliente.nombre_completo}")
                print(f"   Email: {pedido_web.email}")
                print(f"   Total: ${pedido_web.total:,.2f}")

                # ✅ CRÍTICO: Verificar detalles CON RELACIÓN
                detalles = pedido_web.detalles.all()
                print(f"\n📦 DETALLES CON RELACIÓN: {detalles.count()}")

                # ✅ CRÍTICO: Verificar detalles CON CONSULTA DIRECTA
                detalles_directos = DetallePedidoCarrito.objects.filter(pedido_id=pedido_web.id)
                print(f"📦 DETALLES CON CONSULTA DIRECTA: {detalles_directos.count()}")

                if detalles.exists():
                    for detalle in detalles:
                        print(f"   ✅ {detalle.producto.nombre}")
                        print(f"      Cantidad: {detalle.cantidad}")
                        print(f"      Precio unitario: ${detalle.precio_unitario:,.2f}")
                        print(f"      Subtotal: ${detalle.subtotal:,.2f}")
                else:
                    print("   ⚠️ NO HAY DETALLES ASOCIADOS CON RELACIÓN")

                    if detalles_directos.exists():
                        print("   ❌ ERROR: Los detalles existen pero no se cargan con la relación")
                        print("   Detalles encontrados con consulta directa:")
                        for d in detalles_directos:
                            print(f"      - ID: {d.id}, {d.producto.nombre} (Cant: {d.cantidad})")
            else:
                print("\n❌ NO HAY PEDIDO WEB ASOCIADO")

        print("\n" + "="*80)
        print("FIN DE LA VERIFICACIÓN")
        print("="*80 + "\n")

    except Exception as e:
        print(f"\n❌ ERROR durante la verificación: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    verificar_detalles_facturas()



