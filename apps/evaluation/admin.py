"""apps/evaluation/admin.py"""
from django.contrib import admin
from apps.evaluation.models import BilanAnnuel, RealActivite


@admin.register(BilanAnnuel)
class BilanAnnuelAdmin(admin.ModelAdmin):
    list_display = ['annee', 'total_planifie', 'nb_realisees', 'taux_physique_pct', 'taux_execution_pct']
    readonly_fields = ['taux_physique', 'taux_mobilisation', 'taux_execution']

    def taux_physique_pct(self, obj):
        return f"{obj.taux_physique_pct}%"
    def taux_execution_pct(self, obj):
        return f"{obj.taux_execution_pct}%"


@admin.register(RealActivite)
class RealActiviteAdmin(admin.ModelAdmin):
    list_display = ['activite', 'bilan_physique', 'budget_prevu', 'taux_mobilisation', 'taux_execution', 'date_saisie']
    list_filter = ['bilan_physique', 'performance_execution', 'activite__annee']
    search_fields = ['activite__code', 'activite__libelle']
    readonly_fields = ['taux_mobilisation', 'taux_execution', 'performance_mobilisation', 'performance_execution']
