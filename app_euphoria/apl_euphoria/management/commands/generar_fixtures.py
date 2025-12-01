from django.core.management.base import BaseCommand
from faker import Faker
from django.contrib.auth.models import User
from apl_euphoria.models import (
    Cliente, Producto, CategoriaProducto, MarcaCosmetico,
    Promocion, Compra, Proveedor, Administrador, Vendedor
)
from django.utils import timezone
from decimal import Decimal
import random
from django.db import transaction, IntegrityError


class Command(BaseCommand):
    help = "Generar datos ficticios para la aplicación (clientes, admins, vendedores, productos, etc.)"

    def add_arguments(self, parser):
        parser.add_argument('--clientes', type=int, default=20, help='Número de clientes a crear')
        parser.add_argument('--admins', type=int, default=2, help='Número de administradores a crear')
        parser.add_argument('--vendedores', type=int, default=3, help='Número de vendedores a crear')
        parser.add_argument('--categorias', type=int, default=5, help='Número de categorías a crear')
        parser.add_argument('--marcas', type=int, default=5, help='Número de marcas a crear')
        parser.add_argument('--productos', type=int, default=30, help='Número de productos a crear')
        parser.add_argument('--proveedores', type=int, default=5, help='Número de proveedores a crear')
        parser.add_argument('--compras', type=int, default=20, help='Número de compras a crear')
        parser.add_argument('--promociones', type=int, default=10, help='Número de promociones a crear')

    def handle(self, *args, **options):
        fake = Faker('es_ES')
        Faker.seed(0)
        random.seed(0)

        clientes_n = options['clientes']
        admins_n = options['admins']
        vendedores_n = options['vendedores']
        categorias_n = options['categorias']
        marcas_n = options['marcas']
        productos_n = options['productos']
        proveedores_n = options['proveedores']
        compras_n = options['compras']
        promociones_n = options['promociones']

        created = {
            'clientes': 0,
            'admins': 0,
            'vendedores': 0,
            'categorias': 0,
            'marcas': 0,
            'productos': 0,
            'proveedores': 0,
            'compras': 0,
            'promociones': 0,
        }

        with transaction.atomic():
            # Categorías
            categorias = []
            for i in range(categorias_n):
                nombre = fake.word().capitalize() + f" Cat{i}"
                cat, created_flag = CategoriaProducto.objects.get_or_create(
                    nombre=nombre,
                    defaults={'descripcion': fake.sentence(nb_words=6)}
                )
                categorias.append(cat)
                if created_flag:
                    created['categorias'] += 1

            # Marcas
            marcas = []
            for i in range(marcas_n):
                nombre = fake.company()
                marca, created_flag = MarcaCosmetico.objects.get_or_create(
                    nombre=nombre,
                    defaults={'detalles': fake.text(max_nb_chars=100)}
                )
                marcas.append(marca)
                if created_flag:
                    created['marcas'] += 1

            # Productos
            productos = []
            for i in range(productos_n):
                nombre = fake.word().capitalize() + f" Prod{i}"
                precio = Decimal(str(round(random.uniform(5.0, 200.0), 2)))
                cantidades = random.randint(0, 200)
                categoria = random.choice(categorias)
                marca = random.choice(marcas)
                prod, created_flag = Producto.objects.get_or_create(
                    nombre=nombre,
                    defaults={
                        'precio': precio,
                        'cantidades': cantidades,
                        'categoria': categoria,
                        'marca': marca
                    }
                )
                productos.append(prod)
                if created_flag:
                    created['productos'] += 1

            # Proveedores
            proveedores = []
            for i in range(proveedores_n):
                nit = str(fake.unique.random_number(digits=8))
                nombre_empresa = fake.company() + f" {i}"
                prov, created_flag = Proveedor.objects.get_or_create(
                    Nit=nit,
                    defaults={
                        'nombre_Empresa': nombre_empresa,
                        'representante': fake.name(),
                        'direccion': fake.address(),
                        'telefono': fake.msisdn(),
                        'correo': fake.company_email(),
                        'ciudad': fake.city(),
                        'productos_servicios': random.choice(categorias)
                    }
                )
                proveedores.append(prov)
                if created_flag:
                    created['proveedores'] += 1

            # Administradores
            admins = []
            for i in range(admins_n):
                username = fake.unique.user_name() + f"_admin{i}"
                email = fake.unique.email()
                password = 'admin12345'
                user, user_created = User.objects.get_or_create(
                    username=username,
                    defaults={'email': email}
                )
                if user_created:
                    user.set_password(password)
                    user.save()
                # Crear perfil Administrador si no existe
                try:
                    admin, created_flag = Administrador.objects.get_or_create(
                        user=user,
                        defaults={
                            'nombre': fake.name(),
                            'tipo_documento': random.choice(['CC', 'CE', 'NIT', 'PA']),
                            'numero_documento': str(fake.unique.random_number(digits=8)),
                            'direccion': fake.address(),
                            'telefono': fake.msisdn()
                        }
                    )
                    admins.append(admin)
                    if created_flag:
                        created['admins'] += 1
                except IntegrityError:
                    # Omitir si ya existe número de documento duplicado
                    continue

            # Vendedores
            vendedores = []
            for i in range(vendedores_n):
                username = fake.unique.user_name() + f"_vend{i}"
                email = fake.unique.email()
                password = 'vend12345'
                user, user_created = User.objects.get_or_create(
                    username=username,
                    defaults={'email': email}
                )
                if user_created:
                    user.set_password(password)
                    user.save()
                try:
                    vend, created_flag = Vendedor.objects.get_or_create(
                        user=user,
                        defaults={
                            'nombre_completo': fake.name(),
                            'tipo_documento': random.choice(['CC', 'CE', 'NIT', 'PA']),
                            'numero_documento': str(fake.unique.random_number(digits=8)),
                            'telefono': fake.msisdn(),
                            'direccion': fake.address(),
                            'estado': random.choice(['A', 'I'])
                        }
                    )
                    vendedores.append(vend)
                    if created_flag:
                        created['vendedores'] += 1
                except IntegrityError:
                    continue

            # Clientes
            for i in range(clientes_n):
                username = fake.unique.user_name() + f"_cli{i}"
                email = fake.unique.email()
                password = 'cli12345'
                user, user_created = User.objects.get_or_create(
                    username=username,
                    defaults={'email': email}
                )
                if user_created:
                    user.set_password(password)
                    user.save()
                try:
                    cliente, created_flag = Cliente.objects.get_or_create(
                        user=user,
                        defaults={
                            'nombre_completo': fake.name(),
                            'Tipo_documento': random.choice(['CC', 'CE', 'NIT', 'PA']),
                            'numero_documento': str(fake.unique.random_number(digits=8)),
                            'numero_telefono': fake.msisdn(),
                        }
                    )
                    if created_flag:
                        created['clientes'] += 1
                except IntegrityError:
                    continue

            # Compras (relacionadas con proveedores, admins y productos)
            for i in range(compras_n):
                proveedor = random.choice(proveedores)
                producto = random.choice(productos)
                administrador = random.choice(admins) if admins else None
                cantidad = random.randint(1, 50)
                precio_unitario = Decimal(str(round(random.uniform(1.0, float(producto.precio or 10.0)), 2)))
                fecha_compra = fake.date_between(start_date='-1y', end_date='today')
                try:
                    compra = Compra.objects.create(
                        proveedor=proveedor,
                        producto=producto,
                        cantidad=cantidad,
                        precio_unitario=precio_unitario,
                        fecha_compra=fecha_compra,
                        administrador=administrador
                    )
                    created['compras'] += 1
                except Exception:
                    continue

            # Promociones
            for i in range(promociones_n):
                producto = random.choice(productos)
                inicio = timezone.now() - timezone.timedelta(days=random.randint(0, 30))
                fin = inicio + timezone.timedelta(days=random.randint(1, 60))
                descuento = Decimal(str(round(random.uniform(1.0, 50.0), 2)))
                try:
                    promo = Promocion.objects.create(
                        descripcion=fake.sentence(nb_words=8),
                        fecha_inicio=inicio,
                        fecha_fin=fin,
                        descuento=descuento,
                        producto=producto,
                        requisitos=fake.sentence(nb_words=4)
                    )
                    created['promociones'] += 1
                except Exception:
                    continue

        # Resumen
        for k, v in created.items():
            self.stdout.write(self.style.SUCCESS(f"{k}: {v}"))

        self.stdout.write(self.style.SUCCESS("✔ Fixtures generados correctamente"))
