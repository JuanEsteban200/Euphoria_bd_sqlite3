# Generated manually for Sistema de Backups V3
# Add new fields to Backup and create RestauracionPendiente model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('apl_euphoria', '0004_remove_backup_apl_euphori_fecha_c_9e2617_idx_and_more'),
    ]

    operations = [
        # Agregar nuevos campos al modelo Backup
        migrations.AddField(
            model_name='backup',
            name='checksum_sha256',
            field=models.CharField(blank=True, help_text='SHA256 checksum completo', max_length=64, null=True),
        ),
        migrations.AddField(
            model_name='backup',
            name='descargado_encriptado',
            field=models.BooleanField(default=True, help_text='Si la descarga está encriptada con hash'),
        ),
        migrations.AddField(
            model_name='backup',
            name='hash_descarga',
            field=models.CharField(blank=True, help_text='Hash usado para encriptar descargas', max_length=128, null=True),
        ),
        migrations.AddField(
            model_name='backup',
            name='comprimido',
            field=models.BooleanField(default=False, help_text='Indica si el backup está comprimido'),
        ),
        migrations.AddField(
            model_name='backup',
            name='validado',
            field=models.BooleanField(default=False, help_text='Indica si el backup fue validado'),
        ),
        migrations.AddField(
            model_name='backup',
            name='fecha_validacion',
            field=models.DateTimeField(blank=True, help_text='Fecha de validación', null=True),
        ),

        # Crear modelo RestauracionPendiente
        migrations.CreateModel(
            name='RestauracionPendiente',
            fields=[
                ('id_restauracion', models.AutoField(primary_key=True, serialize=False)),
                ('fecha_solicitud', models.DateTimeField(auto_now_add=True)),
                ('fecha_respuesta', models.DateTimeField(blank=True, null=True)),
                ('estado', models.CharField(choices=[('P', 'Pendiente'), ('A', 'Aceptada'), ('R', 'Rechazada'), ('E', 'Ejecutada'), ('F', 'Fallida')], default='P', max_length=1)),
                ('validacion_integridad', models.BooleanField(default=False)),
                ('validacion_compatibilidad', models.BooleanField(default=False)),
                ('advertencias', models.TextField(blank=True, help_text='JSON con advertencias', null=True)),
                ('archivo_temporal', models.CharField(blank=True, help_text='Ruta del archivo desencriptado temporal', max_length=500, null=True)),
                ('password_usado', models.CharField(blank=True, help_text='Hash del password usado (no el password real)', max_length=255, null=True)),
                ('forzar', models.BooleanField(default=False, help_text='Forzar restauración ignorando advertencias')),
                ('mensaje_resultado', models.TextField(blank=True, null=True)),
                ('fecha_ejecucion', models.DateTimeField(blank=True, null=True)),
                ('backup', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='restauraciones', to='apl_euphoria.backup')),
                ('backup_seguridad', models.ForeignKey(blank=True, help_text='Backup de seguridad creado antes de restaurar', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='restauraciones_seguridad', to='apl_euphoria.backup')),
                ('usuario', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='apl_euphoria.administrador')),
            ],
            options={
                'verbose_name': 'Restauración Pendiente',
                'verbose_name_plural': 'Restauraciones Pendientes',
                'ordering': ['-fecha_solicitud'],
            },
        ),
    ]


