"""
Migration initiale — apps/core
Crée les tables pour les nouveaux modèles :
  - Cible, NiveauExecutable, TypeSource, ParametreGlobal
Et les tables existantes : Utilisateur, Structure, OrientationStrategique
"""
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='Structure',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nom', models.CharField(max_length=200, unique=True, verbose_name='Nom de la structure')),
                ('sigle', models.CharField(blank=True, max_length=30, verbose_name='Sigle / Acronyme')),
                ('niveau', models.CharField(choices=[('Central', 'Central'), ('Regional', 'Régional'), ('Prefectoral', 'Préfectoral'), ('Communautaire', 'Communautaire')], default='Central', max_length=20)),
                ('type_structure', models.CharField(choices=[('Direction Nationale', 'Direction Nationale'), ('Programme National', 'Programme National'), ('Hôpital', 'Hôpital / Centre'), ('Inspection Régionale', 'Inspection Régionale de Santé'), ('Direction Préfectorale', 'Direction Préfectorale de Santé'), ('Autre', 'Autre')], default='Autre', max_length=50)),
                ('region', models.CharField(blank=True, max_length=50, verbose_name='Région (si applicable)')),
                ('active', models.BooleanField(default=True)),
            ],
            options={'verbose_name': 'Structure', 'verbose_name_plural': 'Structures', 'ordering': ['niveau', 'nom']},
        ),
        migrations.CreateModel(
            name='Utilisateur',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False, verbose_name='superuser status')),
                ('login', models.CharField(max_length=50, unique=True, verbose_name='Identifiant')),
                ('nom_complet', models.CharField(max_length=150, verbose_name='Nom complet')),
                ('role', models.CharField(choices=[('ADMIN', 'Administrateur'), ('DIRECTION', 'Direction'), ('SERVICE', 'Chef de Service'), ('LECTURE', 'Lecture seule')], default='LECTURE', max_length=20)),
                ('is_active', models.BooleanField(default=True)),
                ('is_staff', models.BooleanField(default=False)),
                ('date_creation', models.DateTimeField(default=django.utils.timezone.now)),
                ('derniere_connexion_pao', models.DateTimeField(blank=True, null=True)),
                ('structure', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='core.structure', verbose_name="Structure d'appartenance")),
                ('groups', models.ManyToManyField(blank=True, related_name='utilisateur_set', related_query_name='utilisateur', to='auth.group', verbose_name='groups')),
                ('user_permissions', models.ManyToManyField(blank=True, related_name='utilisateur_set', related_query_name='utilisateur', to='auth.permission', verbose_name='user permissions')),
            ],
            options={'verbose_name': 'Utilisateur', 'verbose_name_plural': 'Utilisateurs', 'ordering': ['nom_complet']},
        ),
        migrations.CreateModel(
            name='OrientationStrategique',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=10, unique=True)),
                ('libelle_court', models.CharField(max_length=50)),
                ('libelle_long', models.TextField()),
                ('couleur_hex', models.CharField(default='#003F87', max_length=7)),
                ('ordre', models.PositiveSmallIntegerField(default=0)),
            ],
            options={'verbose_name': 'Orientation Stratégique', 'verbose_name_plural': 'Orientations Stratégiques', 'ordering': ['ordre']},
        ),
        # ── Nouveaux modèles référentiels dynamiques ──────────────────────────
        migrations.CreateModel(
            name='Cible',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=30, unique=True, verbose_name='Code interne')),
                ('libelle', models.CharField(max_length=100, verbose_name='Libellé affiché')),
                ('ordre', models.PositiveSmallIntegerField(default=0)),
                ('active', models.BooleanField(default=True)),
            ],
            options={'verbose_name': 'Cible', 'verbose_name_plural': 'Cibles', 'ordering': ['ordre', 'libelle']},
        ),
        migrations.CreateModel(
            name='NiveauExecutable',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=30, unique=True, verbose_name='Code interne')),
                ('libelle', models.CharField(max_length=100, verbose_name='Libellé affiché')),
                ('ordre', models.PositiveSmallIntegerField(default=0)),
                ('active', models.BooleanField(default=True)),
            ],
            options={'verbose_name': 'Niveau', 'verbose_name_plural': 'Niveaux', 'ordering': ['ordre', 'libelle']},
        ),
        migrations.CreateModel(
            name='TypeSource',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=30, unique=True, verbose_name='Code interne')),
                ('libelle', models.CharField(max_length=100, verbose_name='Libellé affiché')),
                ('ordre', models.PositiveSmallIntegerField(default=0)),
                ('active', models.BooleanField(default=True)),
            ],
            options={'verbose_name': 'Type de Source', 'verbose_name_plural': 'Types de Sources', 'ordering': ['ordre', 'libelle']},
        ),
        # ── ParametreGlobal ───────────────────────────────────────────────────
        migrations.CreateModel(
            name='ParametreGlobal',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cle', models.CharField(max_length=50, unique=True, verbose_name='Clé')),
                ('valeur', models.CharField(max_length=500, verbose_name='Valeur')),
                ('description', models.CharField(blank=True, max_length=200, verbose_name='Description')),
                ('modifie_le', models.DateTimeField(auto_now=True)),
                ('modifie_par', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL, verbose_name='Modifié par')),
            ],
            options={'verbose_name': 'Paramètre Global', 'verbose_name_plural': 'Paramètres Globaux', 'ordering': ['cle']},
        ),
    ]
