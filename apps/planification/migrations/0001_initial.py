"""
Migration initiale — apps/planification
Crée les tables AnneePAO et Activite.

Champs modifiés par rapport à l'original pour la v2 :
  - cible          : max_length 30 (était 20), sans choices hardcodées
  - niveau_*       : max_length 30 (était 20), sans choices hardcodées
  - type_source    : max_length 30 (était 20), sans choices hardcodées
Les choices sont maintenant gérés dynamiquement via les référentiels en base.
"""
import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('core', '0002_seed_referentiels'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AnneePAO',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name='ID')),
                ('annee', models.PositiveSmallIntegerField(
                    unique=True,
                    validators=[
                        django.core.validators.MinValueValidator(2000),
                        django.core.validators.MaxValueValidator(2100),
                    ],
                    verbose_name='Année',
                )),
                ('statut', models.CharField(
                    choices=[
                        ('completed', 'Clôturé'),
                        ('in-progress', 'En cours'),
                        ('future', 'À venir'),
                    ],
                    default='future',
                    max_length=20,
                )),
                ('date_creation', models.DateTimeField(default=django.utils.timezone.now)),
                ('notes', models.TextField(blank=True, verbose_name='Notes générales')),
                ('cree_par', models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='annees_creees',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'verbose_name': 'Année PAO',
                'verbose_name_plural': 'Années PAO',
                'ordering': ['-annee'],
            },
        ),
        migrations.CreateModel(
            name='Activite',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=30, verbose_name='Code activité')),
                ('libelle', models.TextField(verbose_name="Libellé de l'activité")),
                ('categorie_cout', models.CharField(
                    choices=[
                        ('C1', 'C1. Salaires des Agents Contractuels'),
                        ('C2', 'C2. Primes du Personnel'),
                        ('C3', 'C3. Formation Continue'),
                        ('C4', 'C4. Formation diplômante'),
                        ('C5', 'C5. Supervision'),
                        ('C6', 'C6. Inspection & Contrôle'),
                        ('C7', 'C7. Médicaments et autres produits de santé'),
                        ('C8', 'C8. Coordination'),
                        ('C9', 'C9. Revue'),
                        ('C10', 'C10. Etude & Recherche'),
                        ('C11', 'C11. Evaluation & Enquête'),
                        ('C12', 'C12. Journées Mondiales/Nationales'),
                        ('C13', 'C13. Communication & Engagement Communautaire'),
                        ('C14', 'C14. IEC'),
                        ('C15', 'C15. Campagne'),
                        ('C16', 'C16. Audit'),
                        ('C17', 'C17. Information Sanitaire'),
                        ('C18', 'C18. Atelier hors formation'),
                        ('C19', 'C19. Electricité & Eau'),
                        ('C20', 'C20. Prestations de Services'),
                        ('C21', 'C21. Autres fonctionnements'),
                        ('C22', 'C22. Remboursement prestations'),
                        ('C23', 'C23. Infrastructures'),
                        ('C24', 'C24. Equipements médicaux'),
                        ('C25', 'C25. Equipements laboratoire'),
                        ('C26', 'C26. Equipements non médicaux'),
                        ('C27', 'C27. Logistique roulante'),
                        ('C28', 'C28. Autres investissements'),
                    ],
                    default='C8',
                    max_length=5,
                )),
                # cible : CharField sans choices (référentiel dynamique)
                ('cible', models.CharField(
                    default='Gestionnaires',
                    max_length=30,
                    verbose_name='Cible',
                )),
                # niveaux : CharField sans choices (référentiel dynamique)
                ('niveau_responsabilite', models.CharField(
                    default='Central',
                    max_length=30,
                    verbose_name='Niveau responsabilité',
                )),
                ('niveau_execution', models.CharField(
                    default='Central',
                    max_length=30,
                    verbose_name="Niveau d'exécution",
                )),
                ('cout_gnf', models.BigIntegerField(
                    validators=[django.core.validators.MinValueValidator(0)],
                    verbose_name='Coût estimé (GNF)',
                )),
                ('cout_usd', models.DecimalField(
                    decimal_places=2,
                    default=0,
                    max_digits=15,
                    verbose_name='Coût estimé (USD)',
                )),
                ('statut_financement', models.CharField(
                    choices=[
                        ('Acquis', 'Acquis'),
                        ('A Confirmer', 'À Confirmer'),
                        ('A Rechercher', 'À Rechercher'),
                    ],
                    default='Acquis',
                    max_length=20,
                )),
                # type_source : CharField sans choices (référentiel dynamique)
                ('type_source', models.CharField(
                    default='Etat',
                    max_length=30,
                    verbose_name='Type de source',
                )),
                ('partenaires', models.CharField(blank=True, max_length=200)),
                ('mois_execution', models.CharField(
                    default='000000000000',
                    help_text="12 caractères binaires : 1=mois actif, ex: '110000000011'",
                    max_length=12,
                )),
                ('commentaires', models.TextField(blank=True)),
                ('date_creation', models.DateTimeField(default=django.utils.timezone.now)),
                ('date_modification', models.DateTimeField(auto_now=True)),
                ('annee', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='activites',
                    to='planification.anneepao',
                )),
                ('orientation', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    to='core.orientationstrategique',
                    verbose_name='Orientation stratégique',
                )),
                ('structure', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='activites',
                    to='core.structure',
                )),
                ('cree_par', models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='activites_creees',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'verbose_name': 'Activité PAO',
                'verbose_name_plural': 'Activités PAO',
                'ordering': ['code'],
            },
        ),
        migrations.AddConstraint(
            model_name='activite',
            constraint=models.UniqueConstraint(
                fields=['annee', 'code'],
                name='planification_activite_annee_code_uniq',
            ),
        ),
    ]
