"""
Migration initiale — apps/administration
Crée la table JournalAudit.
"""
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('core', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='JournalAudit',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name='ID')),
                ('horodatage', models.DateTimeField(db_index=True,
                                                    default=django.utils.timezone.now)),
                ('utilisateur', models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='actions_audit',
                    to=settings.AUTH_USER_MODEL,
                )),
                ('login_utilisateur', models.CharField(blank=True, max_length=50)),
                ('action', models.CharField(db_index=True, max_length=50)),
                ('entite', models.CharField(max_length=100)),
                ('detail', models.TextField(blank=True)),
                ('adresse_ip', models.GenericIPAddressField(blank=True, null=True)),
            ],
            options={
                'verbose_name': "Journal d'Audit",
                'verbose_name_plural': "Journal d'Audit",
                'ordering': ['-horodatage'],
            },
        ),
    ]
