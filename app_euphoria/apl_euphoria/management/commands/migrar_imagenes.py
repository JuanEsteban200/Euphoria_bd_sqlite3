"""
Comando de management para migrar imágenes existentes al formato seguro
"""
from django.core.management.base import BaseCommand
from apl_euphoria.models import Producto
from apl_euphoria.image_utils import generate_secure_filename
import os
import shutil
from django.core.files import File
from django.conf import settings


class Command(BaseCommand):
    help = 'Migra las imágenes de productos existentes al formato de nombres seguros'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simula la migración sin hacer cambios',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Fuerza la migración incluso de imágenes que ya tienen formato IMG_',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        force = options['force']

        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('MIGRACIÓN DE IMÁGENES AL FORMATO SEGURO'))
        self.stdout.write(self.style.SUCCESS('=' * 70))

        if dry_run:
            self.stdout.write(self.style.WARNING('MODO DRY-RUN: No se harán cambios reales\n'))

        # Obtener todos los productos con imágenes
        productos = Producto.objects.all()

        total_productos = productos.count()
        productos_con_imagen = 0
        productos_migrados = 0
        productos_saltados = 0
        errores = 0

        self.stdout.write(f'Analizando {total_productos} productos...\n')

        for producto in productos:
            # Procesar imagen principal
            if producto.imagen:
                productos_con_imagen += 1
                resultado = self._migrar_imagen(producto, 'imagen', dry_run, force)
                if resultado == 'migrado':
                    productos_migrados += 1
                elif resultado == 'saltado':
                    productos_saltados += 1
                elif resultado == 'error':
                    errores += 1

            # Procesar imagen_2
            if producto.imagen_2:
                resultado = self._migrar_imagen(producto, 'imagen_2', dry_run, force)
                if resultado == 'migrado':
                    productos_migrados += 1
                elif resultado == 'saltado':
                    productos_saltados += 1
                elif resultado == 'error':
                    errores += 1

            # Procesar imagen_3
            if producto.imagen_3:
                resultado = self._migrar_imagen(producto, 'imagen_3', dry_run, force)
                if resultado == 'migrado':
                    productos_migrados += 1
                elif resultado == 'saltado':
                    productos_saltados += 1
                elif resultado == 'error':
                    errores += 1

        # Resumen
        self.stdout.write('\n' + '=' * 70)
        self.stdout.write(self.style.SUCCESS('RESUMEN DE MIGRACIÓN'))
        self.stdout.write('=' * 70)
        self.stdout.write(f'Total de productos: {total_productos}')
        self.stdout.write(f'Productos con imágenes: {productos_con_imagen}')
        self.stdout.write(self.style.SUCCESS(f'Imágenes migradas: {productos_migrados}'))
        self.stdout.write(self.style.WARNING(f'Imágenes saltadas: {productos_saltados}'))
        if errores > 0:
            self.stdout.write(self.style.ERROR(f'Errores: {errores}'))

        if dry_run:
            self.stdout.write('\n' + self.style.WARNING('RECORDATORIO: Esto fue un dry-run. No se hicieron cambios.'))
            self.stdout.write(self.style.WARNING('Ejecuta sin --dry-run para aplicar los cambios.'))

        self.stdout.write('=' * 70 + '\n')

    def _migrar_imagen(self, producto, campo_nombre, dry_run=False, force=False):
        """
        Migra una imagen individual al formato seguro

        Returns:
            'migrado': La imagen fue migrada exitosamente
            'saltado': La imagen ya tiene formato seguro o no existe el archivo
            'error': Ocurrió un error durante la migración
        """
        imagen_field = getattr(producto, campo_nombre)

        if not imagen_field:
            return 'saltado'

        # Verificar si ya tiene formato seguro (empieza con IMG_)
        nombre_actual = os.path.basename(imagen_field.name)
        if nombre_actual.startswith('IMG_') and not force:
            self.stdout.write(
                f'  ⏭️  {producto.nombre} ({campo_nombre}): Ya tiene formato seguro'
            )
            return 'saltado'

        try:
            # Verificar que el archivo existe
            ruta_completa = imagen_field.path
            if not os.path.exists(ruta_completa):
                self.stdout.write(
                    self.style.WARNING(
                        f'  ⚠️  {producto.nombre} ({campo_nombre}): Archivo no existe en {ruta_completa}'
                    )
                )
                return 'saltado'

            if dry_run:
                # Simular el nuevo nombre
                nombre_nuevo = generate_secure_filename(producto, nombre_actual)
                self.stdout.write(
                    f'  🔄 {producto.nombre} ({campo_nombre}): {nombre_actual} → {os.path.basename(nombre_nuevo)}'
                )
                return 'migrado'
            else:
                # Migrar realmente
                with open(ruta_completa, 'rb') as f:
                    # Django automáticamente usará generate_secure_filename
                    imagen_field.save(
                        nombre_actual,
                        File(f),
                        save=True
                    )

                nuevo_nombre = os.path.basename(imagen_field.name)
                self.stdout.write(
                    self.style.SUCCESS(
                        f'  ✅ {producto.nombre} ({campo_nombre}): {nombre_actual} → {nuevo_nombre}'
                    )
                )

                # Eliminar el archivo antiguo si es diferente
                if os.path.exists(ruta_completa) and ruta_completa != imagen_field.path:
                    try:
                        os.remove(ruta_completa)
                        self.stdout.write(
                            f'     🗑️  Archivo antiguo eliminado: {nombre_actual}'
                        )
                    except Exception as e:
                        self.stdout.write(
                            self.style.WARNING(
                                f'     ⚠️  No se pudo eliminar archivo antiguo: {e}'
                            )
                        )

                return 'migrado'

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(
                    f'  ❌ {producto.nombre} ({campo_nombre}): Error - {str(e)}'
                )
            )
            return 'error'
