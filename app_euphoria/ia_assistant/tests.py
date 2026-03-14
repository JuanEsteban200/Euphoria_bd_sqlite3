from django.contrib.auth.models import User
from django.test import TestCase

from apl_euphoria.models import CategoriaProducto, Cliente, MarcaCosmetico, Producto
from ia_assistant.services.agente_ia import obtener_respuesta_ia


class ChatbotInternoTests(TestCase):
    def test_bloquea_tema_externo_clima(self):
        r = obtener_respuesta_ia("\u00bfC\u00f3mo est\u00e1 el clima de hoy?")
        self.assertIn("Solo puedo ayudarte", r)

    def test_contar_clientes(self):
        # Crear 2 clientes
        u1 = User.objects.create_user(username="u1", password="x")
        u2 = User.objects.create_user(username="u2", password="x")
        Cliente.objects.create(
            user=u1,
            nombre_completo="Cliente 1",
            Tipo_documento="CC",
            numero_documento="111",
            numero_telefono="3000000001",
        )
        Cliente.objects.create(
            user=u2,
            nombre_completo="Cliente 2",
            Tipo_documento="CC",
            numero_documento="222",
            numero_telefono="3000000002",
        )

        r = obtener_respuesta_ia("\u00bfCu\u00e1ntos clientes tengo?")
        self.assertIn("2", r)
        self.assertIn("clientes", r.lower())

    def test_contar_productos_activos(self):
        cat = CategoriaProducto.objects.create(nombre="Cat")
        marca = MarcaCosmetico.objects.create(nombre="Marca")

        Producto.objects.create(
            nombre="Prod A",
            precio="10.00",
            cantidades=5,
            categoria=cat,
            marca=marca,
            estado="A",
        )
        Producto.objects.create(
            nombre="Prod I",
            precio="10.00",
            cantidades=5,
            categoria=cat,
            marca=marca,
            estado="I",
        )

        r = obtener_respuesta_ia("cuantos productos tengo")
        self.assertIn("1", r)  # solo activos por defecto
        self.assertIn("activos", r.lower())

    def test_contar_pagos(self):
        # Crear dependencias mínimas: Cliente + Venta + PagoNuevo
        from decimal import Decimal

        from apl_euphoria.models import PagoNuevo, Venta
        from django.utils import timezone

        u1 = User.objects.create_user(username="u_pagos", password="x")
        c1 = Cliente.objects.create(
            user=u1,
            nombre_completo="Cliente Pagos",
            Tipo_documento="CC",
            numero_documento="333",
            numero_telefono="3000000003",
        )

        venta = Venta.objects.create(
            id_vendedor=None,
            id_cliente=c1,
            metodo_pago="transferencia",
            total=Decimal("100.00"),
            fecha=timezone.now().date(),
        )

        hoy = timezone.now().date()
        PagoNuevo.objects.create(venta=venta, cliente=c1, monto_total=Decimal("50.00"), fecha_pago=hoy)
        PagoNuevo.objects.create(venta=venta, cliente=c1, monto_total=Decimal("50.00"), fecha_pago=hoy)

        r = obtener_respuesta_ia("numero de pagos")
        self.assertIn("2", r)
        self.assertIn("pagos", r.lower())

    def test_contar_pedidos(self):
        from carrito.models import PedidoCarrito

        u1 = User.objects.create_user(username="u_ped", password="x")
        c1 = Cliente.objects.create(
            user=u1,
            nombre_completo="Cliente Pedidos",
            Tipo_documento="CC",
            numero_documento="444",
            numero_telefono="3000000004",
        )

        PedidoCarrito.objects.create(cliente=c1)
        PedidoCarrito.objects.create(cliente=c1)

        r = obtener_respuesta_ia("¿Cuántos pedidos tengo?")
        self.assertIn("2", r)
        self.assertIn("pedid", r.lower())

    def test_inventario_total(self):
        cat = CategoriaProducto.objects.create(nombre="Cat inv")
        marca = MarcaCosmetico.objects.create(nombre="Marca inv")

        Producto.objects.create(
            nombre="Prod 1",
            precio="10.00",
            cantidades=5,
            categoria=cat,
            marca=marca,
            estado="A",
        )
        Producto.objects.create(
            nombre="Prod 2",
            precio="10.00",
            cantidades=7,
            categoria=cat,
            marca=marca,
            estado="A",
        )
        # Inactivo no debe sumar si solo_activos=True
        Producto.objects.create(
            nombre="Prod I",
            precio="10.00",
            cantidades=100,
            categoria=cat,
            marca=marca,
            estado="I",
        )

        r = obtener_respuesta_ia("inventario total de productos")
        self.assertIn("12", r)  # 5 + 7
        self.assertIn("inventario", r.lower())

    def test_stock_sin_palabra_producto(self):
        cat = CategoriaProducto.objects.create(nombre="Cat stock")
        marca = MarcaCosmetico.objects.create(nombre="Marca stock")
        Producto.objects.create(
            nombre="Crema Facial XYZ",
            precio="10.00",
            cantidades=9,
            categoria=cat,
            marca=marca,
            estado="A",
        )

        r = obtener_respuesta_ia("stock de crema facial")
        self.assertIn("9", r)
        self.assertIn("stock", r.lower())

    def test_ventas_desglose_web_vs_presencial(self):
        from decimal import Decimal

        from apl_euphoria.models import Venta
        from carrito.models import PedidoCarrito
        from django.utils import timezone

        u1 = User.objects.create_user(username="u_v", password="x")
        c1 = Cliente.objects.create(
            user=u1,
            nombre_completo="Cliente Ventas",
            Tipo_documento="CC",
            numero_documento="555",
            numero_telefono="3000000005",
        )

        # Venta presencial
        Venta.objects.create(
            id_vendedor=None,
            id_cliente=c1,
            metodo_pago="efectivo",
            total=Decimal("10.00"),
            fecha=timezone.now().date(),
        )

        # Venta por pedido web
        pedido = PedidoCarrito.objects.create(cliente=c1)
        Venta.objects.create(
            id_vendedor=None,
            id_cliente=c1,
            metodo_pago="transferencia",
            total=Decimal("20.00"),
            fecha=timezone.now().date(),
            id_pedido_web=pedido,
        )

        r = obtener_respuesta_ia("ventas presencial vs web")
        self.assertIn("2", r)
        self.assertIn("presencial", r.lower())
        self.assertIn("pedido web", r.lower())

    def test_pedidos_resumen_estados(self):
        from carrito.models import PedidoCarrito

        u1 = User.objects.create_user(username="u_est", password="x")
        c1 = Cliente.objects.create(
            user=u1,
            nombre_completo="Cliente Estados",
            Tipo_documento="CC",
            numero_documento="666",
            numero_telefono="3000000006",
        )

        PedidoCarrito.objects.create(cliente=c1, estado_envio="pendiente", estado_pago="no_pagado")
        PedidoCarrito.objects.create(cliente=c1, estado_envio="en_transito", estado_pago="pagado")
        PedidoCarrito.objects.create(cliente=c1, estado_envio="cancelado", estado_pago="no_pagado")

        r = obtener_respuesta_ia("estados de los pedidos")
        self.assertIn("Pendientes", r)
        self.assertIn("En tránsito", r)
        self.assertIn("Pagados", r)
        self.assertIn("Cancelados", r)
        self.assertIn("3", r)  # total pedidos

    def test_contar_ventas_registradas(self):
        from decimal import Decimal

        from apl_euphoria.models import Venta
        from django.utils import timezone

        u1 = User.objects.create_user(username="u_cv", password="x")
        c1 = Cliente.objects.create(
            user=u1,
            nombre_completo="Cliente CV",
            Tipo_documento="CC",
            numero_documento="777",
            numero_telefono="3000000007",
        )

        Venta.objects.create(
            id_vendedor=None,
            id_cliente=c1,
            metodo_pago="efectivo",
            estado_pago="PA",
            total=Decimal("10.00"),
            fecha=timezone.localdate(),
        )
        Venta.objects.create(
            id_vendedor=None,
            id_cliente=c1,
            metodo_pago="efectivo",
            estado_pago="PE",
            total=Decimal("20.00"),
            fecha=timezone.localdate(),
        )

        r = obtener_respuesta_ia("cuantas ventas hay registradas")
        self.assertIn("2", r)
        self.assertIn("ventas", r.lower())

    def test_ingresos_semana_y_mes(self):
        from datetime import timedelta
        from decimal import Decimal

        from apl_euphoria.models import Venta
        from django.utils import timezone

        u1 = User.objects.create_user(username="u_ing", password="x")
        c1 = Cliente.objects.create(
            user=u1,
            nombre_completo="Cliente ING",
            Tipo_documento="CC",
            numero_documento="888",
            numero_telefono="3000000008",
        )

        hoy = timezone.localdate()
        hace_3 = hoy - timedelta(days=3)

        # Pagada dentro de semana/mes
        Venta.objects.create(
            id_vendedor=None,
            id_cliente=c1,
            metodo_pago="efectivo",
            estado_pago="PA",
            total=Decimal("100.00"),
            fecha=hace_3,
        )
        # No pagada dentro de semana/mes (no debe sumar por defecto)
        Venta.objects.create(
            id_vendedor=None,
            id_cliente=c1,
            metodo_pago="efectivo",
            estado_pago="PE",
            total=Decimal("999.00"),
            fecha=hoy,
        )

        r_sem = obtener_respuesta_ia("ingresos de la semana")
        self.assertIn("100", r_sem)

        r_mes = obtener_respuesta_ia("ingresos del mes")
        self.assertIn("100", r_mes)

    def test_productos_vendidos_semana(self):
        from datetime import timedelta
        from decimal import Decimal

        from apl_euphoria.models import DetalleVenta, Venta
        from django.utils import timezone

        cat = CategoriaProducto.objects.create(nombre="Cat PV")
        marca = MarcaCosmetico.objects.create(nombre="Marca PV")
        p1 = Producto.objects.create(
            nombre="Prod PV 1",
            precio="10.00",
            cantidades=50,
            categoria=cat,
            marca=marca,
            estado="A",
        )
        p2 = Producto.objects.create(
            nombre="Prod PV 2",
            precio="10.00",
            cantidades=50,
            categoria=cat,
            marca=marca,
            estado="A",
        )

        u1 = User.objects.create_user(username="u_pv", password="x")
        c1 = Cliente.objects.create(
            user=u1,
            nombre_completo="Cliente PV",
            Tipo_documento="CC",
            numero_documento="999",
            numero_telefono="3000000009",
        )

        hoy = timezone.localdate()
        fecha = hoy - timedelta(days=1)
        v = Venta.objects.create(
            id_vendedor=None,
            id_cliente=c1,
            metodo_pago="efectivo",
            estado_pago="PA",
            total=Decimal("0.00"),
            fecha=fecha,
        )

        DetalleVenta.objects.create(venta=v, producto=p1, cantidad=3, precio_unitario=Decimal("10.00"))
        DetalleVenta.objects.create(venta=v, producto=p2, cantidad=1, precio_unitario=Decimal("10.00"))

        r = obtener_respuesta_ia("productos vendidos en la semana")
        self.assertIn("Prod PV 1", r)
        self.assertIn("3", r)

    def test_ultimos_usuarios_registrados(self):
        User.objects.create_user(username="u_last_1", password="x")
        User.objects.create_user(username="u_last_2", password="x")

        r = obtener_respuesta_ia("ultimos usuarios registrados")
        self.assertIn("u_last_", r)

    def test_productos_stock_bajo(self):
        cat = CategoriaProducto.objects.create(nombre="Cat SB")
        marca = MarcaCosmetico.objects.create(nombre="Marca SB")
        Producto.objects.create(
            nombre="Prod bajo",
            precio="10.00",
            cantidades=2,
            categoria=cat,
            marca=marca,
            estado="A",
        )

        r = obtener_respuesta_ia("productos con stock bajo")
        self.assertIn("Prod bajo", r)
        self.assertIn("2", r)
