"""
apps/evaluation/models.py
==========================
Modèles d'évaluation :
  - BilanAnnuel   : synthèse annuelle de réalisation (taux physique, financier)
  - RealActivite  : évaluation de chaque activité (bilan physique + budgétaire)
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.planification.models import AnneePAO, Activite


# ── Bilan Annuel ──────────────────────────────────────────────────────────────
class BilanAnnuel(models.Model):
    """
    Synthèse de réalisation d'un PAO sur une année.
    Calculée automatiquement à partir des RealActivite ou saisie manuellement.
    """
    annee = models.OneToOneField(
        AnneePAO, on_delete=models.CASCADE,
        related_name='bilan_annuel'
    )
    date_cloture = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    # ── Physique ──────────────────────────────────────────────────────────────
    total_planifie = models.PositiveIntegerField(default=0)
    nb_realisees = models.PositiveIntegerField(default=0)
    nb_en_cours = models.PositiveIntegerField(default=0)
    nb_non_realisees = models.PositiveIntegerField(default=0)

    # ── Financier ─────────────────────────────────────────────────────────────
    budget_prevu = models.BigIntegerField(default=0)
    budget_mobilise = models.BigIntegerField(default=0)
    budget_execute = models.BigIntegerField(default=0)

    # ── Taux calculés (stockés pour performance) ──────────────────────────────
    taux_physique = models.DecimalField(max_digits=5, decimal_places=4, default=0)
    taux_mobilisation = models.DecimalField(max_digits=5, decimal_places=4, default=0)
    taux_execution = models.DecimalField(max_digits=5, decimal_places=4, default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Bilan Annuel"
        verbose_name_plural = "Bilans Annuels"
        ordering = ['-annee__annee']

    def __str__(self):
        return f"Bilan {self.annee.annee}"

    def recalculer(self):
        """Recalcule tous les taux à partir des RealActivite."""
        reals = RealActivite.objects.filter(activite__annee=self.annee)
        self.total_planifie = reals.count()
        self.nb_realisees = reals.filter(bilan_physique='Realisee').count()
        self.nb_en_cours = reals.filter(bilan_physique='En cours').count()
        self.nb_non_realisees = reals.filter(bilan_physique='Non-realisee').count()

        from django.db.models import Sum
        agg = reals.aggregate(
            bp=Sum('budget_prevu'),
            bm=Sum('budget_mobilise'),
            be=Sum('budget_execute'),
        )
        self.budget_prevu = agg['bp'] or 0
        self.budget_mobilise = agg['bm'] or 0
        self.budget_execute = agg['be'] or 0

        if self.total_planifie:
            self.taux_physique = round(self.nb_realisees / self.total_planifie, 4)
        if self.budget_prevu:
            self.taux_mobilisation = round(self.budget_mobilise / self.budget_prevu, 4)
            self.taux_execution = round(self.budget_execute / self.budget_prevu, 4)
        self.save()

    # ── Propriétés affichage ──────────────────────────────────────────────────
    @property
    def taux_physique_pct(self):
        return round(float(self.taux_physique) * 100, 1)

    @property
    def taux_mobilisation_pct(self):
        return round(float(self.taux_mobilisation) * 100, 1)

    @property
    def taux_execution_pct(self):
        return round(float(self.taux_execution) * 100, 1)

    def classe_performance(self, taux):
        """Retourne A/B/C/D selon le taux (0–1)."""
        if taux >= 0.95: return 'A'
        if taux >= 0.75: return 'B'
        if taux >= 0.50: return 'C'
        return 'D'


# ── Réalisation d'une activité ────────────────────────────────────────────────
class RealActivite(models.Model):
    """
    Évaluation de la réalisation d'une activité PAO.
    Saisie par le responsable de structure lors des revues trimestrielles.
    """
    BILAN_REALISEE = 'Realisee'
    BILAN_EN_COURS = 'En cours'
    BILAN_NON_REALISEE = 'Non-realisee'

    BILANS = [
        (BILAN_REALISEE, '✅ Réalisée'),
        (BILAN_EN_COURS, '🔄 En cours de réalisation'),
        (BILAN_NON_REALISEE, '❌ Non réalisée'),
    ]

    PERF_A = 'A'
    PERF_B = 'B'
    PERF_C = 'C'
    PERF_D = 'D'

    PERFS = [
        (PERF_A, 'A — Excellente (≥95%)'),
        (PERF_B, 'B — Bonne (75–94%)'),
        (PERF_C, 'C — Moyenne (50–74%)'),
        (PERF_D, 'D — Insuffisante (<50%)'),
    ]

    activite = models.OneToOneField(
        Activite, on_delete=models.CASCADE, related_name='realisation'
    )
    bilan_physique = models.CharField(max_length=20, choices=BILANS, default=BILAN_EN_COURS)

    # ── Budgétaire ────────────────────────────────────────────────────────────
    budget_prevu = models.BigIntegerField(default=0)
    budget_mobilise = models.BigIntegerField(default=0)
    budget_execute = models.BigIntegerField(default=0)

    # ── Taux (calculés automatiquement) ──────────────────────────────────────
    taux_mobilisation = models.DecimalField(max_digits=5, decimal_places=4, default=0)
    taux_execution = models.DecimalField(max_digits=5, decimal_places=4, default=0)

    # ── Performances ─────────────────────────────────────────────────────────
    performance_mobilisation = models.CharField(max_length=1, choices=PERFS, default='D')
    performance_execution = models.CharField(max_length=1, choices=PERFS, default='D')

    source_financement = models.CharField(max_length=200, blank=True)
    observations = models.TextField(blank=True)

    saisi_par = models.ForeignKey(
        'core.Utilisateur', on_delete=models.SET_NULL, null=True, blank=True
    )
    date_saisie = models.DateTimeField(default=timezone.now)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Réalisation Activité"
        verbose_name_plural = "Réalisations Activités"

    def __str__(self):
        return f"Réalisation {self.activite.code}"

    def save(self, *args, **kwargs):
        """Calcule automatiquement les taux avant sauvegarde."""
        if self.budget_prevu:
            self.taux_mobilisation = round(min(self.budget_mobilise / self.budget_prevu, 1), 4)
            self.taux_execution = round(min(self.budget_execute / self.budget_prevu, 1), 4)
        else:
            self.taux_mobilisation = 0
            self.taux_execution = 0
        # Calcul automatique des performances
        self.performance_mobilisation = self._perf(float(self.taux_mobilisation))
        self.performance_execution = self._perf(float(self.taux_execution))
        super().save(*args, **kwargs)

    @staticmethod
    def _perf(taux):
        if taux >= 0.95: return 'A'
        if taux >= 0.75: return 'B'
        if taux >= 0.50: return 'C'
        return 'D'
