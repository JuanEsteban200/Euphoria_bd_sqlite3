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

# Create your tests here.
