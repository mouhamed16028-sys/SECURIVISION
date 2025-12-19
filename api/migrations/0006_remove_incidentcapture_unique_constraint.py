# Generated manually to remove unique_together constraint

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0005_camera_is_active_incident_severity_incident_status_and_more'),
    ]

    operations = [
        migrations.AlterUniqueTogether(
            name='incidentcapture',
            unique_together=set(),  # Supprimer la contrainte unique_together
        ),
    ]











