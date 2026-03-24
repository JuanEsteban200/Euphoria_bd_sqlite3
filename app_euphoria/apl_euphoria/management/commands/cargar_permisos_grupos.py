"""
Comando para cargar grupos y permisos desde el archivo grupospermisos.json
Este comando lee el archivo de configuración y crea/actualiza los grupos con sus permisos correspondientes.

Uso:
    python manage.py cargar_permisos_grupos

El archivo debe estar ubicado en: apl_euphoria/fixtures/grupospermisos.json
"""
import json
import os
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import transaction


class Command(BaseCommand):
    help = 'Carga grupos y permisos desde el archivo grupospermisos.json en fixtures'

    def add_arguments(self, parser):
        parser.add_argument(
            '--archivo',
            type=str,
            default='grupospermisos.json',
            help='Nombre del archivo JSON en fixtures (por defecto: grupospermisos.json)'
        )
        parser.add_argument(
            '--strict',
            action='store_true',
            help='Falla el comando si falta algun ContentType o permiso'
        )

    def handle(self, *args, **options):
        strict = options.get('strict', False)

        # Construir la ruta al archivo
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        archivo_path = os.path.join(base_dir, 'fixtures', options['archivo'])

        # Verificar que el archivo existe
        if not os.path.exists(archivo_path):
            raise CommandError(f'El archivo {archivo_path} no existe')

        self.stdout.write(self.style.SUCCESS(f'📂 Leyendo archivo: {archivo_path}'))

        # Leer el archivo JSON
        try:
            with open(archivo_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise CommandError(f'Error al leer el archivo JSON: {e}')

        # Procesar los datos
        grupos_creados = 0
        grupos_actualizados = 0
        permisos_asignados = 0
        advertencias = []

        with transaction.atomic():
            for item in data:
                if item.get('model') == 'auth.group':
                    nombre_grupo = item['fields']['name']
                    permisos_data = item['fields'].get('permissions', [])

                    # Crear o actualizar el grupo
                    grupo, created = Group.objects.get_or_create(name=nombre_grupo)

                    if created:
                        grupos_creados += 1
                        self.stdout.write(self.style.SUCCESS(f'✨ Grupo creado: {nombre_grupo}'))
                    else:
                        grupos_actualizados += 1
                        self.stdout.write(self.style.WARNING(f'🔄 Grupo actualizado: {nombre_grupo}'))

                    # Limpiar permisos existentes del grupo
                    grupo.permissions.clear()

                    # Agregar los permisos especificados
                    for perm_data in permisos_data:
                        codename = perm_data[0]
                        app_label = perm_data[1]
                        model_name = perm_data[2]

                        try:
                            # Buscar el ContentType
                            content_type = ContentType.objects.get(
                                app_label=app_label,
                                model=model_name
                            )

                            # Buscar el permiso
                            permission = Permission.objects.get(
                                codename=codename,
                                content_type=content_type
                            )

                            # Agregar el permiso al grupo
                            grupo.permissions.add(permission)
                            permisos_asignados += 1

                        except ContentType.DoesNotExist:
                            advertencias.append(
                                f'ContentType no encontrado: {app_label}.{model_name}'
                            )
                            self.stdout.write(
                                self.style.WARNING(
                                    f'⚠️  ContentType no encontrado: {app_label}.{model_name}'
                                )
                            )
                        except Permission.DoesNotExist:
                            advertencias.append(
                                f'Permiso no encontrado: {codename} para {app_label}.{model_name}'
                            )
                            self.stdout.write(
                                self.style.WARNING(
                                    f'⚠️  Permiso no encontrado: {codename} para {app_label}.{model_name}'
                                )
                            )

                    self.stdout.write(
                        self.style.SUCCESS(
                            f'   → {grupo.permissions.count()} permisos asignados a {nombre_grupo}'
                        )
                    )

        # Resumen final
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('✅ RESUMEN DE LA OPERACIÓN:'))
        self.stdout.write(self.style.SUCCESS(f'   • Grupos creados: {grupos_creados}'))
        self.stdout.write(self.style.SUCCESS(f'   • Grupos actualizados: {grupos_actualizados}'))
        self.stdout.write(self.style.SUCCESS(f'   • Total de permisos asignados: {permisos_asignados}'))
        self.stdout.write(self.style.SUCCESS(f'   • Advertencias: {len(advertencias)}'))
        self.stdout.write('='*60 + '\n')

        if strict and advertencias:
            raise CommandError(
                f'Se detectaron {len(advertencias)} advertencias en modo estricto. '
                'Revisa content types/permisos y vuelve a ejecutar.'
            )

        self.stdout.write(
            self.style.SUCCESS('🎉 Grupos y permisos cargados exitosamente')
        )
