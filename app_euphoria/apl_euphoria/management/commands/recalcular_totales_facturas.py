from django.core.management.base import BaseCommand
from django.db import transaction
from decimal import Decimal
from apl_euphoria.models import Factura, Venta

class Command(BaseCommand):
    help = 'Recalcula subtotales, impuestos y totales de facturas basándose en la venta o en los detalles asociados y actualiza ventas si procede.'

    def handle(self, *args, **options):
        corregidas = 0
        revisadas = 0

        facturas = Factura.objects.select_related('venta').prefetch_related('venta__detalles', 'venta__id_pedido_web__detalles')
        total_facturas = facturas.count()
        self.stdout.write(f"Iniciando recalculo de totales para {total_facturas} facturas...")

        for f in facturas:
            revisadas += 1
            venta = getattr(f, 'venta', None)
            try:
                # Intentar obtener total desde la venta
                total_venta = None
                if venta:
                    # Preferir el campo venta.total si es > 0
                    try:
                        total_venta = Decimal(venta.total) if venta.total is not None else None
                    except Exception:
                        total_venta = None

                    # Si venta.total es 0 o None, recalcular desde detalles
                    if not total_venta or total_venta == Decimal('0.00'):
                        detalles = list(venta.detalles.all())
                        suma = sum((d.subtotal or (d.cantidad * d.precio_unitario)) for d in detalles)
                        total_venta = Decimal(suma) if suma else Decimal('0.00')
                        # Actualizar la venta con el total recalculado si era 0
                        if total_venta and (venta.total is None or Decimal(venta.total) != total_venta):
                            Venta.objects.filter(pk=venta.pk).update(total=total_venta)
                            self.stdout.write(f"  - Venta #{venta.id_venta} actualizada total={total_venta}")

                # Si no hay venta o no se pudo calcular, intentar usar el campo factura.total tal cual
                total_final = None
                try:
                    total_final = Decimal(f.total) if f.total is not None else None
                except Exception:
                    total_final = None

                # Preferir el total de la venta si está disponible y >0
                if total_venta and total_venta > Decimal('0.00'):
                    total_final = total_venta

                if not total_final or total_final == Decimal('0.00'):
                    # Como último recurso, si factura tiene venta con pedido web, intentar sumar dets del pedido
                    if venta and getattr(venta, 'id_pedido_web', None):
                        try:
                            pedido = venta.id_pedido_web
                            suma_pedido = sum((d.subtotal or (d.cantidad * d.precio_unitario)) for d in pedido.detalles.all())
                            total_final = Decimal(suma_pedido) if suma_pedido else Decimal('0.00')
                        except Exception:
                            total_final = Decimal('0.00')

                # Calcular subtotal e impuesto con tasa 19% (1.19)
                if total_final is None:
                    total_final = Decimal('0.00')
                try:
                    subtotal = (total_final / Decimal('1.19')) if total_final else Decimal('0.00')
                except Exception:
                    subtotal = Decimal('0.00')
                impuesto = (total_final - subtotal) if total_final else Decimal('0.00')

                # Si los valores difieren, actualizar factura
                necesita_save = False
                cambios = []
                if (f.total is None) or (Decimal(f.total) != total_final):
                    f.total = total_final
                    cambios.append(f"total={total_final}")
                    necesita_save = True
                if (f.subtotal is None) or (Decimal(f.subtotal) != subtotal):
                    f.subtotal = subtotal
                    cambios.append(f"subtotal={subtotal}")
                    necesita_save = True
                if (f.impuesto is None) or (Decimal(f.impuesto) != impuesto):
                    f.impuesto = impuesto
                    cambios.append(f"impuesto={impuesto}")
                    necesita_save = True

                if necesita_save:
                    with transaction.atomic():
                        f.save()
                    corregidas += 1
                    self.stdout.write(f"Factura {f.numero_factura} corregida: {', '.join(cambios)}")

            except Exception as ex:
                self.stderr.write(f"Error procesando factura {getattr(f, 'numero_factura', f.id)}: {ex}")
                continue

        self.stdout.write(f"Revisión completada. Facturas revisadas: {revisadas}. Facturas corregidas: {corregidas}.")

