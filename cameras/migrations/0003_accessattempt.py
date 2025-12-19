# Generated manually for AccessAttempt model

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('cameras', '0002_authorizedperson_faceencoding'),
        ('api', '0001_initial'),  # Assurez-vous que cette migration existe
    ]

    operations = [
        migrations.CreateModel(
            name='AccessAttempt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('access_result', models.CharField(choices=[('authorized', 'Autorisé'), ('unauthorized', 'Non autorisé'), ('no_face', 'Aucun visage détecté'), ('error', 'Erreur de reconnaissance')], max_length=20, verbose_name="Résultat de l'accès")),
                ('recognition_score', models.FloatField(blank=True, help_text='Score de similarité (0.0 à 1.0)', null=True, verbose_name='Score de reconnaissance')),
                ('face_detected', models.BooleanField(default=False, verbose_name='Visage détecté')),
                ('incident_type', models.CharField(choices=[('none', 'Aucun'), ('intrusion_zone_privee', 'Intrusion Zone Privée'), ('acces_hors_heures', 'Accès Hors Heures'), ('intrusion_critique', 'Intrusion Critique')], default='none', max_length=50, verbose_name="Type d'incident créé")),
                ('timestamp', models.DateTimeField(auto_now_add=True, verbose_name='Horodatage')),
                ('hour', models.IntegerField(help_text='Heure de la tentative (0-23)', verbose_name='Heure')),
                ('zone_type', models.CharField(help_text='privée, principale, inconnue', max_length=20, verbose_name='Type de zone')),
                ('metadata', models.JSONField(blank=True, default=dict, help_text='Informations supplémentaires (embedding size, etc.)', verbose_name='Métadonnées')),
                ('camera', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='access_attempts', to='cameras.camera', verbose_name='Caméra')),
                ('incident', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='access_attempts', to='api.incident', verbose_name='Incident associé')),
                ('person', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='access_attempts', to='cameras.authorizedperson', verbose_name='Personne reconnue')),
            ],
            options={
                'verbose_name': "Tentative d'Accès",
                'verbose_name_plural': "Tentatives d'Accès",
                'ordering': ['-timestamp'],
            },
        ),
        migrations.AddIndex(
            model_name='accessattempt',
            index=models.Index(fields=['-timestamp', 'camera'], name='cameras_acc_timesta_idx'),
        ),
        migrations.AddIndex(
            model_name='accessattempt',
            index=models.Index(fields=['access_result', 'incident_type'], name='cameras_acc_access__idx'),
        ),
        migrations.AddIndex(
            model_name='accessattempt',
            index=models.Index(fields=['person', 'timestamp'], name='cameras_acc_person__idx'),
        ),
    ]



