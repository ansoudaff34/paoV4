"""
Migration initiale — apps/evaluation
Crée les tables BilanAnnuel et RealActivite.
"""
import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('planification', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='BilanAnnuel',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name='ID')),
                ('date_cloture', models.DateField(blank=True, null=True)),
                ('notes', models.TextField(blank=True)),
                ('total_planifie', models.PositiveIntegerField(default=0)),
                ('nb_realisees', models.PositiveIntegerField(default=0)),
                ('nb_en_cours', models.PositiveIntegerField(default=0)),
                ('nb_non_realisees', models.PositiveIntegerField(default=0)),
                ('budget_prevu', models.BigIntegerField(default=0)),
                ('budget_mobilise', models.BigIntegerField(default=0)),
                ('budget_execute', models.BigIntegerField(default=0)),
                ('taux_physique', models.DecimalField(decimal_places=4, default=0, max_digits=5)),
                ('taux_mobilisation', models.DecimalField(decimal_places=4, default=0, max_digits=5)),
                ('taux_execution', models.DecimalField(decimal_places=4, default=0, max_digits=5)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('annee', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='bilan_annuel',
                    to='planification.anneepao',
                )),
            ],
            options={
                'verbose_name': 'Bilan Annuel',
                'verbose_name_plural': 'Bilans Annuels',
                'ordering': ['-annee__annee'],
            },
        ),
        migrations.CreateModel(
            name='RealActivite',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name='ID')),
                ('bilan_physique', models.CharField(
                    choices=[
                        ('Realisee', '✅ Réalisée'),
                        ('En cours', '🔄 En cours de réalisation'),
                        ('Non-realisee', '❌ Non réalisée'),
                    ],
                    default='En cours',
                    max_length=20,
                )),
                ('budget_prevu', models.BigIntegerField(default=0)),
                ('budget_mobilise', models.BigIntegerField(default=0)),
                ('budget_execute', models.BigIntegerField(default=0)),
                ('taux_mobilisation', models.DecimalField(decimal_places=4, default=0, max_digits=5)),
                ('taux_execution', models.DecimalField(decimal_places=4, default=0, max_digits=5)),
                ('performance_mobilisation', models.CharField(
                    choices=[
                        ('A', 'A — Excellente (≥95%)'),
                        ('B', 'B — Bonne (75–94%)'),
                        ('C', 'C — Moyenne (50–74%)'),
                        ('D', 'D — Insuffisante (<50%)'),
                    ],
                    default='D',
                    max_length=1,
                )),
                ('performance_execution', models.CharField(
                    choices=[
                        ('A', 'A — Excellente (≥95%)'),
                        ('B', 'B — Bonne (75–94%)'),
                        ('C', 'C — Moyenne (50–74%)'),
                        ('D', 'D — Insuffisante (<50%)'),
                    ],
                    default='D',
                    max_length=1,
                )),
                ('source_financement', models.CharField(blank=True, max_length=200)),
                ('observations', models.TextField(blank=True)),
                ('date_saisie', models.DateTimeField(default=django.utils.timezone.now)),
                ('date_modification', models.DateTimeField(auto_now=True)),
                ('activite', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='realisation',
                    to='planification.activite',
                )),
                ('saisi_par', models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'verbose_name': 'Réalisation Activité',
                'verbose_name_plural': 'Réalisations Activités',
            },
        ),
    ]
