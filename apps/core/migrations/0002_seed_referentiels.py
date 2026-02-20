"""
Migration 0002 — Chargement initial des référentiels dynamiques.
Pré-charge les valeurs des choices hardcodées existantes dans :
  - Cible (Gestionnaires, PopGen, PopVul, Prestataires)
  - NiveauExecutable (Central, Regional, Prefectoral, Communautaire)
  - TypeSource (Etat, PTF, CoFin, CollLoc, Recouvrement, Prive)
  - ParametreGlobal (taux_dollar = 8756.0)
"""
from django.db import migrations


CIBLES = [
    ('Gestionnaires', 'Gestionnaires', 1),
    ('PopGen', 'Population générale', 2),
    ('PopVul', 'Population vulnérable', 3),
    ('Prestataires', 'Prestataires', 4),
]

NIVEAUX = [
    ('Central', 'Central', 1),
    ('Regional', 'Régional', 2),
    ('Prefectoral', 'Préfectoral', 3),
    ('Communautaire', 'Communautaire', 4),
]

TYPES_SOURCE = [
    ('Etat', 'État', 1),
    ('PTF', 'Partenaires Techniques et Financiers', 2),
    ('CoFin', 'Co-financement', 3),
    ('CollLoc', 'Collectivités locales', 4),
    ('Recouvrement', 'Recouvrement des coûts', 5),
    ('Prive', 'Entreprises privées', 6),
]


def seed_referentiels(apps, schema_editor):
    Cible = apps.get_model('core', 'Cible')
    NiveauExecutable = apps.get_model('core', 'NiveauExecutable')
    TypeSource = apps.get_model('core', 'TypeSource')
    ParametreGlobal = apps.get_model('core', 'ParametreGlobal')

    for code, libelle, ordre in CIBLES:
        Cible.objects.get_or_create(
            code=code,
            defaults={'libelle': libelle, 'ordre': ordre, 'active': True}
        )

    for code, libelle, ordre in NIVEAUX:
        NiveauExecutable.objects.get_or_create(
            code=code,
            defaults={'libelle': libelle, 'ordre': ordre, 'active': True}
        )

    for code, libelle, ordre in TYPES_SOURCE:
        TypeSource.objects.get_or_create(
            code=code,
            defaults={'libelle': libelle, 'ordre': ordre, 'active': True}
        )

    # Paramètre taux dollar par défaut
    ParametreGlobal.objects.get_or_create(
        cle='taux_dollar',
        defaults={
            'valeur': '8756.0',
            'description': 'Taux de change GNF/USD — modifiable par un administrateur',
        }
    )


def unseed_referentiels(apps, schema_editor):
    """Rollback : ne supprime pas si des données applicatives en dépendent."""
    pass  # Rollback intentionnellement vide — les données peuvent être liées à des activités


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_referentiels, unseed_referentiels),
    ]
