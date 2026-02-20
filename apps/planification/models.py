"""
apps/planification/models.py
=============================
Modèles de planification :
  - AnneePAO   : un plan opérationnel annuel (2023, 2024, 2025, 2026…)
  - Activite   : une activité planifiée dans un PAO

Compatibilité v2 :
  - Les champs cible, niveau_responsabilite, niveau_execution, type_source
    restent des CharField pour ne pas casser les données existantes.
  - Les choices statiques sont conservées comme fallback.
  - get_cible_display(), get_type_source_display() utilisent les référentiels
    dynamiques (Cible, TypeSource) en priorité, avec fallback sur les choices.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.core.models import Structure, OrientationStrategique


# ── Année PAO ────────────────────────────────────────────────────────────────
class AnneePAO(models.Model):
    """Représente un Plan Opérationnel Annuel complet."""

    STATUT_CLOTURE = 'completed'
    STATUT_EN_COURS = 'in-progress'
    STATUT_FUTUR = 'future'

    STATUTS = [
        (STATUT_CLOTURE, 'Clôturé'),
        (STATUT_EN_COURS, 'En cours'),
        (STATUT_FUTUR, 'À venir'),
    ]

    annee = models.PositiveSmallIntegerField(
        unique=True,
        validators=[MinValueValidator(2000), MaxValueValidator(2100)],
        verbose_name="Année"
    )
    statut = models.CharField(max_length=20, choices=STATUTS, default=STATUT_FUTUR)
    date_creation = models.DateTimeField(default=timezone.now)
    cree_par = models.ForeignKey(
        'core.Utilisateur', on_delete=models.SET_NULL, null=True,
        related_name='annees_creees'
    )
    notes = models.TextField(blank=True, verbose_name="Notes générales")

    class Meta:
        verbose_name = "Année PAO"
        verbose_name_plural = "Années PAO"
        ordering = ['-annee']

    def __str__(self):
        return f"PAO {self.annee} ({self.get_statut_display()})"

    # ── Propriétés calculées ──────────────────────────────────────────────────
    @property
    def total_activites(self):
        return self.activites.count()

    @property
    def budget_total(self):
        from django.db.models import Sum
        return self.activites.aggregate(s=Sum('cout_gnf'))['s'] or 0

    @property
    def budget_acquis(self):
        from django.db.models import Sum
        return self.activites.filter(statut_financement='Acquis').aggregate(s=Sum('cout_gnf'))['s'] or 0

    @property
    def gap_financement(self):
        return self.budget_total - self.budget_acquis

    @property
    def taux_financement_pct(self):
        if self.budget_total:
            return round(self.budget_acquis / self.budget_total * 100, 1)
        return 0

    @property
    def bilan_safe(self):
        """Retourne le bilan annuel ou None sans lever RelatedObjectDoesNotExist."""
        try:
            return self.bilan_annuel
        except Exception:
            return None


# ── Activité PAO ──────────────────────────────────────────────────────────────
class Activite(models.Model):
    """
    Une activité planifiée dans le cadre d'un PAO.
    Correspond à une ligne du fichier Excel MSHP.
    """

    # -- Statuts de financement ------------------------------------------------
    SF_ACQUIS = 'Acquis'
    SF_CONFIRMER = 'A Confirmer'
    SF_RECHERCHER = 'A Rechercher'
    STATUTS_FINANCEMENT = [
        (SF_ACQUIS, 'Acquis'),
        (SF_CONFIRMER, 'À Confirmer'),
        (SF_RECHERCHER, 'À Rechercher'),
    ]

    # -- Niveaux ---------------------------------------------------------------
    NIVEAUX = [
        ('Central', 'Central'),
        ('Regional', 'Régional'),
        ('Prefectoral', 'Préfectoral'),
        ('Communautaire', 'Communautaire'),
    ]

    # -- Catégories de coût (28 catégories MSHP) -------------------------------
    CATEGORIES_COUT = [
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
    ]

    # -- Sources de financement -----------------------------------------------
    # Valeurs de référence (utilisées aussi comme fallback si TypeSource non trouvé)
    TYPES_SOURCE = [
        ('Etat', 'État'),
        ('PTF', 'Partenaires Techniques et Financiers'),
        ('CoFin', 'Co-financement'),
        ('CollLoc', 'Collectivités locales'),
        ('Recouvrement', 'Recouvrement des coûts'),
        ('Prive', 'Entreprises privées'),
    ]

    # -- Cibles ---------------------------------------------------------------
    # Valeurs de référence (fallback si Cible non trouvé en base)
    CIBLES = [
        ('Gestionnaires', 'Gestionnaires'),
        ('PopGen', 'Population générale'),
        ('PopVul', 'Population vulnérable'),
        ('Prestataires', 'Prestataires'),
    ]

    # ── Identifiants ────────────────────────────────────────────────────────
    annee = models.ForeignKey(AnneePAO, on_delete=models.CASCADE, related_name='activites')
    code = models.CharField(max_length=30, verbose_name="Code activité")
    libelle = models.TextField(verbose_name="Libellé de l'activité")

    # ── Classement stratégique ───────────────────────────────────────────────
    orientation = models.ForeignKey(
        OrientationStrategique, on_delete=models.PROTECT,
        verbose_name="Orientation stratégique"
    )
    categorie_cout = models.CharField(max_length=5, choices=CATEGORIES_COUT, default='C8')

    # Cible : CharField pour compatibilité données existantes.
    # Les choices statiques restent comme fallback ; le formulaire utilise le référentiel Cible.
    cible = models.CharField(max_length=30, default='Gestionnaires',
                             verbose_name="Cible")

    # ── Niveaux ──────────────────────────────────────────────────────────────
    # CharField pour compatibilité. Choix dynamiques via NiveauExecutable.
    niveau_responsabilite = models.CharField(max_length=30, default='Central',
                                             verbose_name="Niveau responsabilité")
    niveau_execution = models.CharField(max_length=30, default='Central',
                                        verbose_name="Niveau d'exécution")

    # ── Structure d'exécution ────────────────────────────────────────────────
    structure = models.ForeignKey(
        Structure, on_delete=models.PROTECT, related_name='activites'
    )

    # ── Budget ───────────────────────────────────────────────────────────────
    cout_gnf = models.BigIntegerField(
        validators=[MinValueValidator(0)],
        verbose_name="Coût estimé (GNF)"
    )
    cout_usd = models.DecimalField(
        max_digits=15, decimal_places=2, default=0,
        verbose_name="Coût estimé (USD)"
    )

    # ── Financement ──────────────────────────────────────────────────────────
    statut_financement = models.CharField(
        max_length=20, choices=STATUTS_FINANCEMENT, default=SF_ACQUIS
    )
    # type_source : CharField pour compatibilité. Choix dynamiques via TypeSource.
    type_source = models.CharField(max_length=30, default='Etat',
                                   verbose_name="Type de source")
    partenaires = models.CharField(max_length=200, blank=True)

    # ── Calendrier (12 mois, un booléen par mois) ────────────────────────────
    # Stocké sous forme de chaîne binaire "010101010101" (Jan→Déc)
    mois_execution = models.CharField(
        max_length=12, default='000000000000',
        help_text="12 caractères binaires : 1=mois actif, ex: '110000000011'"
    )

    # ── Métadonnées ──────────────────────────────────────────────────────────
    commentaires = models.TextField(blank=True)
    cree_par = models.ForeignKey(
        'core.Utilisateur', on_delete=models.SET_NULL, null=True,
        related_name='activites_creees'
    )
    date_creation = models.DateTimeField(default=timezone.now)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Activité PAO"
        verbose_name_plural = "Activités PAO"
        ordering = ['code']
        unique_together = [('annee', 'code')]

    def __str__(self):
        return f"[{self.annee.annee}] {self.code} — {self.libelle[:60]}"

    # ── Propriétés utilitaires ────────────────────────────────────────────────
    @property
    def mois_liste(self):
        """Retourne la liste des noms de mois actifs."""
        MOIS = ['Jan','Fév','Mar','Avr','Mai','Jun','Jul','Aoû','Sep','Oct','Nov','Déc']
        return [MOIS[i] for i, c in enumerate(self.mois_execution.ljust(12,'0')) if c == '1']

    @property
    def nb_mois(self):
        return self.mois_execution.count('1')

    def get_categorie_cout_display_full(self):
        return dict(self.CATEGORIES_COUT).get(self.categorie_cout, self.categorie_cout)

    def get_cible_display(self):
        """Libellé de la cible — depuis le référentiel dynamique, avec fallback statique."""
        from apps.core.models import Cible
        try:
            obj = Cible.objects.get(code=self.cible)
            return obj.libelle
        except Cible.DoesNotExist:
            return dict(self.CIBLES).get(self.cible, self.cible)

    def get_niveau_responsabilite_display(self):
        """Libellé du niveau de responsabilité — depuis le référentiel dynamique."""
        from apps.core.models import NiveauExecutable
        try:
            obj = NiveauExecutable.objects.get(code=self.niveau_responsabilite)
            return obj.libelle
        except NiveauExecutable.DoesNotExist:
            return dict(self.NIVEAUX).get(self.niveau_responsabilite, self.niveau_responsabilite)

    def get_niveau_execution_display(self):
        """Libellé du niveau d'exécution — depuis le référentiel dynamique."""
        from apps.core.models import NiveauExecutable
        try:
            obj = NiveauExecutable.objects.get(code=self.niveau_execution)
            return obj.libelle
        except NiveauExecutable.DoesNotExist:
            return dict(self.NIVEAUX).get(self.niveau_execution, self.niveau_execution)

    def get_type_source_display(self):
        """Libellé du type de source — depuis le référentiel dynamique, avec fallback."""
        from apps.core.models import TypeSource
        try:
            obj = TypeSource.objects.get(code=self.type_source)
            return obj.libelle
        except TypeSource.DoesNotExist:
            return dict(self.TYPES_SOURCE).get(self.type_source, self.type_source)

    @property
    def realisation_safe(self):
        """Retourne la réalisation ou None — sans lever RelatedObjectDoesNotExist."""
        try:
            return self.realisation
        except Exception:
            return None
