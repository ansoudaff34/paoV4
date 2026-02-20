"""
Commande d'initialisation des données PAO MSHP.
Usage: python manage.py init_data [--reset]
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Initialise les données de démonstration PAO MSHP"

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
            help='Efface les données existantes avant de recharger')

    def handle(self, *args, **options):
        if options['reset']:
            self._reset()
        self.stdout.write("📦 Initialisation des données...")
        self._orientations()
        self._structures()
        self._referentiels_dynamiques()
        self._parametre_taux_dollar()
        self._users()
        self._annees()
        self._activites_2026()
        self._bilan_2025()
        self.stdout.write(self.style.SUCCESS(
            "✅ OK — Connexion : admin/mshp2026 · direction/dir2026 · lecture/readonly"
        ))

    # ── Reset ─────────────────────────────────────────────────────────────────
    def _reset(self):
        from apps.planification.models import Activite, AnneePAO
        from apps.evaluation.models import BilanAnnuel, RealActivite
        from apps.core.models import OrientationStrategique, Structure, Utilisateur

        self.stdout.write("  ⚠  Suppression des données existantes...")
        RealActivite.objects.all().delete()
        BilanAnnuel.objects.all().delete()
        Activite.objects.all().delete()
        AnneePAO.objects.all().delete()
        OrientationStrategique.objects.all().delete()
        # Supprimer uniquement les comptes non-superuser (garder le compte admin Django si existe)
        Utilisateur.objects.filter(is_superuser=False).delete()
        Structure.objects.all().delete()
        self.stdout.write("  ✔ Données supprimées")

    # ── Orientations stratégiques ─────────────────────────────────────────────
    def _orientations(self):
        from apps.core.models import OrientationStrategique
        data = [
            ('O. Strat-1', 'OS-1', 'Réduire la mortalité — Maladies transmissibles & urgences', '#C0392B', 1),
            ('O. Strat-2', 'OS-2', 'Améliorer la santé à toutes les étapes de la vie', '#1A7A4A', 2),
            ('O. Strat-3', 'OS-3', 'Améliorer la fonctionnalité du système national de santé', '#003F87', 3),
            ('O. Strat-4', 'OS-4', 'Renforcer la gouvernance et le financement (CSU)', '#E67E22', 4),
        ]
        for code, court, long_lib, couleur, ordre in data:
            OrientationStrategique.objects.get_or_create(
                code=code,
                defaults={
                    'libelle_court': court,
                    'libelle_long': long_lib,
                    'couleur_hex': couleur,
                    'ordre': ordre,
                }
            )
        self.stdout.write(f"  ✔ Orientations : {OrientationStrategique.objects.count()}")

    # ── Structures ────────────────────────────────────────────────────────────
    def _structures(self):
        from apps.core.models import Structure
        # (nom, sigle, niveau, type_structure)
        # IMPORTANT : type_structure doit correspondre aux clés du modèle
        # 'Direction Nationale' | 'Programme National' | 'Hôpital' | 'Inspection Régionale' | 'Direction Préfectorale' | 'Autre'
        data = [
            # ── Niveau Central ────────────────────────────────────────────────
            ("Agence Nationale de Securite Sanitaire (ANSS)",                   "ANSS",    "Central",       "Direction Nationale"),
            ("Bureau de Stratégie et de Développement",                          "BSD",     "Central",       "Direction Nationale"),
            ("Cellule de Passation des marchés publics",                         "CPMP",    "Central",       "Direction Nationale"),
            ("Centre National de Transfusion Sanguine",                          "CNTS",    "Central",       "Direction Nationale"),
            ("Direction des Ressources Humaines",                                "DRH",     "Central",       "Direction Nationale"),
            ("Direction Nationale de la Pharmacie et du Médicament",             "DNPM",    "Central",       "Direction Nationale"),
            ("Direction Nationale de la Sante Familiale et de la Nutrition",     "DNSFN",   "Central",       "Direction Nationale"),
            ("Direction Nationale de l'Epidemiologie et de la Lutte contre la Maladie", "DNELM", "Central", "Direction Nationale"),
            ("Direction Nationale de l'Hygiène Publique",                        "DNHP",    "Central",       "Direction Nationale"),
            ("Direction Nationale des Laboratoires",                             "DNL",     "Central",       "Direction Nationale"),
            ("Division des Affaires Financières",                                "DAF",     "Central",       "Direction Nationale"),
            ("Institut National de Sante Publique (INSP)",                       "INSP",    "Central",       "Direction Nationale"),
            ("Pharmacie Centrale de Guinee (PCG-SA)",                            "PCG",     "Central",       "Direction Nationale"),
            # Programmes nationaux
            ("Programme Elargi de Vaccination  (PEV)",                           "PEV",     "Central",       "Programme National"),
            ("Programme National de Lutte contre le Paludisme (PNLP)",           "PNLP",    "Central",       "Programme National"),
            ("Programme National de Lutte contre le VIH/Sida et les Hepatites (PNLSH)", "PNLSH", "Central", "Programme National"),
            ("Programme National de Lutte contre la Tuberculeuse (PNLT)",        "PNLT",    "Central",       "Programme National"),
            # Hôpitaux nationaux
            ("Centre National d'Hemodialyse",                                    "CNH",     "Central",       "Hôpital"),
            ("HN Ignace Deen",                                                   "HN-ID",   "Central",       "Hôpital"),
            ("HN Donka",                                                         "HN-DK",   "Central",       "Hôpital"),
            ("HN Sino-Guinéen",                                                  "HN-SG",   "Central",       "Hôpital"),
            # ── Niveau Régional ───────────────────────────────────────────────
            ("IRS Boké",                                                         "IRS-BK",  "Regional",      "Inspection Régionale"),
            ("IRS Kindia",                                                        "IRS-KD",  "Regional",      "Inspection Régionale"),
            ("IRS Mamou",                                                         "IRS-MM",  "Regional",      "Inspection Régionale"),
            ("IRS Labé",                                                          "IRS-LB",  "Regional",      "Inspection Régionale"),
            ("IRS Faranah",                                                       "IRS-FR",  "Regional",      "Inspection Régionale"),
            ("IRS Kankan",                                                        "IRS-KK",  "Regional",      "Inspection Régionale"),
            ("IRS N'zérékoré",                                                   "IRS-NZ",  "Regional",      "Inspection Régionale"),
            ("HR Boké",                                                           "HR-BK",   "Regional",      "Hôpital"),
            ("HR Kindia",                                                         "HR-KD",   "Regional",      "Hôpital"),
            ("HR Mamou",                                                          "HR-MM",   "Regional",      "Hôpital"),
            ("HR Labé",                                                           "HR-LB",   "Regional",      "Hôpital"),
            ("HR Faranah",                                                        "HR-FR",   "Regional",      "Hôpital"),
            ("HR Kankan",                                                         "HR-KN",   "Regional",      "Hôpital"),
            ("HR N'zérékoré",                                                    "HR-NZ",   "Regional",      "Hôpital"),
            # ── Niveau Préfectoral ────────────────────────────────────────────
            ("DPS Coyah",                                                         "DPS-CN",  "Prefectoral",   "Direction Préfectorale"),
            ("DPS Dubreka",                                                       "DPS-DB",  "Prefectoral",   "Direction Préfectorale"),
            ("DPS Kindia",                                                        "DPS-KD",  "Prefectoral",   "Direction Préfectorale"),
            ("DPS Mamou",                                                         "DPS-MM",  "Prefectoral",   "Direction Préfectorale"),
            ("DPS Faranah",                                                       "DPS-FR",  "Prefectoral",   "Direction Préfectorale"),
            ("DPS Kankan",                                                        "DPS-KK",  "Prefectoral",   "Direction Préfectorale"),
            ("DPS Labé",                                                          "DPS-LB",  "Prefectoral",   "Direction Préfectorale"),
            ("DCS Kaloum",                                                        "DCS-KL",  "Prefectoral",   "Direction Préfectorale"),
            ("DCS Matam",                                                         "DCS-MT",  "Prefectoral",   "Direction Préfectorale"),
            ("DCS Ratoma",                                                        "DCS-RT",  "Prefectoral",   "Direction Préfectorale"),
            ("DCS Matoto",                                                        "DCS-MO",  "Prefectoral",   "Direction Préfectorale"),
            ("DCS Dixinn",                                                        "DCS-DX",  "Prefectoral",   "Direction Préfectorale"),
            # ── Niveau Communautaire ──────────────────────────────────────────
            ("CSA Mankountan",                                                    "CSA-MK",  "Communautaire", "Autre"),
            ("CSA Sangaredi",                                                     "CSA-SG",  "Communautaire", "Autre"),
            ("Cs. Sante Coyah",                                                   "CS-CN",   "Communautaire", "Autre"),
            ("Cs. Sante Kindia",                                                  "CS-KD",   "Communautaire", "Autre"),
        ]
        created = 0
        for nom, sigle, niveau, type_s in data:
            _, c = Structure.objects.get_or_create(
                nom=nom,
                defaults={'sigle': sigle, 'niveau': niveau, 'type_structure': type_s}
            )
            if c:
                created += 1
        self.stdout.write(f"  ✔ Structures : {Structure.objects.count()} ({created} nouvelles)")

    # ── Utilisateurs ──────────────────────────────────────────────────────────
    def _users(self):
        from apps.core.models import Utilisateur, Structure
        bsd = Structure.objects.filter(sigle='BSD').first()
        users = [
            ('admin',     'Administrateur Système', 'ADMIN',     'mshp2026', bsd,  True,  True),
            ('direction', 'Direction MSHP',         'DIRECTION', 'dir2026',  bsd,  False, False),
            ('lecture',   'Lecteur PAO',             'LECTURE',   'readonly', None, False, False),
        ]
        for login, nom, role, pwd, struct, is_staff, is_su in users:
            if not Utilisateur.objects.filter(login=login).exists():
                Utilisateur.objects.create_user(
                    login=login, password=pwd,
                    nom_complet=nom, role=role, structure=struct,
                    is_staff=is_staff, is_superuser=is_su,
                )
        self.stdout.write(f"  ✔ Utilisateurs : {Utilisateur.objects.count()}")

    # ── Années PAO ────────────────────────────────────────────────────────────
    def _annees(self):
        from apps.planification.models import AnneePAO
        for annee, statut in [
            (2023, 'completed'),
            (2024, 'completed'),
            (2025, 'completed'),
            (2026, 'in-progress'),
        ]:
            AnneePAO.objects.get_or_create(annee=annee, defaults={'statut': statut})
        self.stdout.write(f"  ✔ Années PAO : {AnneePAO.objects.count()}")

    # ── Activités PAO 2026 ────────────────────────────────────────────────────
    def _activites_2026(self):
        from apps.planification.models import AnneePAO, Activite
        from apps.core.models import Structure, OrientationStrategique

        annee = AnneePAO.objects.get(annee=2026)
        if Activite.objects.filter(annee=annee).exists():
            self.stdout.write("  ℹ  Activités 2026 déjà présentes (pas de recréation)")
            return

        os_map = {os.code: os for os in OrientationStrategique.objects.all()}
        struct_map = {s.nom: s for s in Structure.objects.all()}

        # (code, os_code, libelle, cout_gnf, categorie, mois, niv_resp, niv_exec, struct_nom, sf, type_src, partenaires, cible)
        rows = [
            ('ANSS_01', 'O. Strat-4',
             "Organiser 40 réunions hebdomadaires d'harmonisation données surveillance épi.",
             144000000, 'C8', '111111111111', 'Central', 'Central',
             'Agence Nationale de Securite Sanitaire (ANSS)',
             'Acquis', 'Etat', 'BND', 'Gestionnaires'),
            ('ANSS_02', 'O. Strat-4',
             "Organiser une revue annuelle données surveillance épi. (54 agents DHIS2)",
             435655840, 'C9', '000000000010', 'Central', 'Central',
             'Agence Nationale de Securite Sanitaire (ANSS)',
             'Acquis', 'PTF', 'Banque Mondiale', 'Gestionnaires'),
            ('ANSS_03', 'O. Strat-1',
             "Organiser 4 ateliers renforcement capacités méthodes surveillance épi.",
             431298600, 'C3', '100100100100', 'Central', 'Central',
             'Agence Nationale de Securite Sanitaire (ANSS)',
             'Acquis', 'PTF', 'OMS', 'Gestionnaires'),
            ('ANSS_04', 'O. Strat-3',
             "Coordination technique ANSS — 4 sessions de revue trimestrielle",
             144601000, 'C8', '010101010101', 'Central', 'Central',
             'Agence Nationale de Securite Sanitaire (ANSS)',
             'Acquis', 'Etat', 'BND', 'Gestionnaires'),
            ('ANSS_05', 'O. Strat-1',
             "Organiser 4 missions supervision intégrée surveillance épi. dans 8 régions",
             1368000000, 'C5', '011001100110', 'Central', 'Regional',
             'Agence Nationale de Securite Sanitaire (ANSS)',
             'Acquis', 'PTF', 'USAID-CDC', 'Prestataires'),
            ('BSD_01', 'O. Strat-4',
             "Elaborer PAO 2027 MSHP — 8 ateliers régionaux de consolidation",
             1898637966, 'C18', '100000000010', 'Central', 'Regional',
             'Bureau de Stratégie et de Développement',
             'Acquis', 'PTF', 'ENABEL', 'Gestionnaires'),
            ('BSD_02', 'O. Strat-4',
             "Suivi-évaluation trimestriel PAO 2026 — 4 missions monitorage",
             876543000, 'C5', '000100010001', 'Central', 'Central',
             'Bureau de Stratégie et de Développement',
             'Acquis', 'Etat', 'BND', 'Gestionnaires'),
            ('DNPM_01', 'O. Strat-3',
             "Contrôle qualité médicaments essentiels dans 33 structures de santé",
             2500000000, 'C7', '110011001100', 'Central', 'Prefectoral',
             'Direction Nationale de la Pharmacie et du Médicament',
             'A Confirmer', 'CoFin', 'OMS / USAID', 'PopGen'),
            ('PEV_01', 'O. Strat-1',
             "Campagne nationale vaccination rougeole, rubéole, polio dans 33 DPS",
             8750000000, 'C15', '010000000000', 'Central', 'Communautaire',
             'Programme Elargi de Vaccination  (PEV)',
             'Acquis', 'PTF', 'GAVI-UNICEF', 'PopGen'),
            ('PEV_02', 'O. Strat-1',
             "Renforcer chaîne de froid dans 120 CS et 33 DPS",
             3200000000, 'C24', '011000000110', 'Central', 'Prefectoral',
             'Programme Elargi de Vaccination  (PEV)',
             'Acquis', 'PTF', 'GAVI', 'Prestataires'),
            ('PNLP_01', 'O. Strat-1',
             "Distribuer 2 500 000 MILDA dans 5 régions prioritaires",
             12500000000, 'C15', '100000000000', 'Central', 'Communautaire',
             'Programme National de Lutte contre le Paludisme (PNLP)',
             'Acquis', 'PTF', 'Fonds Mondial', 'PopGen'),
            ('PNLSH_01', 'O. Strat-1',
             "PEC des PVVIH sous traitement ARV dans 50 sites",
             6800000000, 'C7', '111111111111', 'Central', 'Prefectoral',
             'Programme National de Lutte contre le VIH/Sida et les Hepatites (PNLSH)',
             'Acquis', 'PTF', 'Fonds Mondial', 'PopVul'),
            ('PNLT_01', 'O. Strat-1',
             "Dépister et traiter 5 000 cas TB dans 33 DPS et 8 hôpitaux régionaux",
             4200000000, 'C7', '111111111111', 'Central', 'Prefectoral',
             'Programme National de Lutte contre la Tuberculeuse (PNLT)',
             'Acquis', 'PTF', 'Fonds Mondial', 'PopVul'),
            ('CNTS_01', 'O. Strat-3',
             "Collecte et distribution 12 000 poches sang sécurisées",
             3600000000, 'C7', '111111111111', 'Central', 'Regional',
             'Centre National de Transfusion Sanguine',
             'Acquis', 'CoFin', 'OMS / Croix-Rouge', 'PopGen'),
            ('DNHP_01', 'O. Strat-3',
             "Surveillance qualité eau dans 5 communes de Conakry",
             980000000, 'C11', '100100100100', 'Central', 'Prefectoral',
             "Direction Nationale de l'Hygiène Publique",
             'A Confirmer', 'Etat', 'BND', 'PopGen'),
            ('HR-KN_01', 'O. Strat-3',
             "Réhabiliter et équiper le bloc opératoire HR Kankan",
             4800000000, 'C23', '110000000011', 'Regional', 'Regional',
             'HR Kankan',
             'A Rechercher', 'PTF', 'BAD / KFW', 'PopGen'),
            ('IRS-BK_01', 'O. Strat-2',
             "Organiser 4 missions supervision intégrée dans les DPS et CS de Boké",
             350000000, 'C5', '010001000100', 'Regional', 'Prefectoral',
             'IRS Boké',
             'Acquis', 'Etat', 'BND', 'Prestataires'),
            ('DPS-CN_01', 'O. Strat-2',
             "PEC des accouchements assistés dans 5 CS de Coyah",
             245000000, 'C20', '111111111111', 'Prefectoral', 'Communautaire',
             'DPS Coyah',
             'Acquis', 'Etat', 'BND', 'PopVul'),
            ('INSP_01', 'O. Strat-4',
             "Collecte et diffusion données santé via DHIS2 — formation 120 agents",
             520000000, 'C17', '010100010100', 'Central', 'Prefectoral',
             'Institut National de Sante Publique (INSP)',
             'Acquis', 'PTF', 'OMS/ENABEL', 'Gestionnaires'),
            ('PCG_01', 'O. Strat-3',
             "Renforcer gestion et distribution médicaments essentiels PCG vers 200 CS",
             1650000000, 'C7', '111111111111', 'Central', 'Prefectoral',
             'Pharmacie Centrale de Guinee (PCG-SA)',
             'A Confirmer', 'CoFin', 'IDA / BND', 'PopGen'),
        ]

        created = 0
        skipped = 0
        for code, os_code, libelle, cout, cat, mois, nr, ne, struct_nom, sf, ts, part, cib in rows:
            os_obj = os_map.get(os_code)
            struct_obj = struct_map.get(struct_nom)
            if not os_obj:
                self.stdout.write(self.style.WARNING(f"    ⚠ Orientation introuvable : {os_code}"))
                skipped += 1
                continue
            if not struct_obj:
                self.stdout.write(self.style.WARNING(f"    ⚠ Structure introuvable : '{struct_nom}'"))
                skipped += 1
                continue
            Activite.objects.create(
                annee=annee, code=code, libelle=libelle,
                orientation=os_obj, categorie_cout=cat, mois_execution=mois,
                niveau_responsabilite=nr, niveau_execution=ne, structure=struct_obj,
                cout_gnf=cout, statut_financement=sf,
                type_source=ts, partenaires=part, cible=cib,
            )
            created += 1

        self.stdout.write(f"  ✔ Activités PAO 2026 : {created} créées, {skipped} ignorées")

    # ── Référentiels dynamiques ───────────────────────────────────────────────
    def _referentiels_dynamiques(self):
        from apps.core.models import Cible, NiveauExecutable, TypeSource

        cibles = [
            ('Gestionnaires', 'Gestionnaires', 1),
            ('PopGen', 'Population générale', 2),
            ('PopVul', 'Population vulnérable', 3),
            ('Prestataires', 'Prestataires', 4),
        ]
        for code, libelle, ordre in cibles:
            Cible.objects.get_or_create(
                code=code, defaults={'libelle': libelle, 'ordre': ordre, 'active': True}
            )

        niveaux = [
            ('Central', 'Central', 1),
            ('Regional', 'Régional', 2),
            ('Prefectoral', 'Préfectoral', 3),
            ('Communautaire', 'Communautaire', 4),
        ]
        for code, libelle, ordre in niveaux:
            NiveauExecutable.objects.get_or_create(
                code=code, defaults={'libelle': libelle, 'ordre': ordre, 'active': True}
            )

        types_source = [
            ('Etat', 'État', 1),
            ('PTF', 'Partenaires Techniques et Financiers', 2),
            ('CoFin', 'Co-financement', 3),
            ('CollLoc', 'Collectivités locales', 4),
            ('Recouvrement', 'Recouvrement des coûts', 5),
            ('Prive', 'Entreprises privées', 6),
        ]
        for code, libelle, ordre in types_source:
            TypeSource.objects.get_or_create(
                code=code, defaults={'libelle': libelle, 'ordre': ordre, 'active': True}
            )
        self.stdout.write("  ✔ Référentiels dynamiques OK")

    # ── Paramètre taux dollar ──────────────────────────────────────────────────
    def _parametre_taux_dollar(self):
        from apps.core.models import ParametreGlobal
        ParametreGlobal.objects.get_or_create(
            cle=ParametreGlobal.CLE_TAUX_DOLLAR,
            defaults={
                'valeur': '8756.0',
                'description': 'Taux de change GNF/USD — modifiable par un administrateur',
            }
        )
        self.stdout.write("  ✔ Paramètre taux dollar OK")

    # ── Bilan 2025 (données de démonstration) ─────────────────────────────────
    def _bilan_2025(self):
        from apps.planification.models import AnneePAO
        from apps.evaluation.models import BilanAnnuel

        annee = AnneePAO.objects.get(annee=2025)
        BilanAnnuel.objects.get_or_create(
            annee=annee,
            defaults={
                'total_planifie':    3681,
                'nb_realisees':      2636,
                'nb_en_cours':        219,
                'nb_non_realisees':   790,
                'budget_prevu':  1724630495888,
                'budget_mobilise': 564262181113,
                'budget_execute':  516660043124,
                'taux_physique':      0.7161,
                'taux_mobilisation':  0.3272,
                'taux_execution':     0.2997,
            }
        )
        self.stdout.write("  ✔ Bilan 2025 chargé (données de démonstration)")
