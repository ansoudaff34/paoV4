"""apps/planification/admin.py"""
from django.contrib import admin
from apps.planification.models import AnneePAO, Activite


@admin.register(AnneePAO)
class AnneePAOAdmin(admin.ModelAdmin):
    list_display = ['annee', 'statut', 'total_activites', 'budget_total', 'date_creation']
    list_filter = ['statut']
    ordering = ['-annee']


@admin.register(Activite)
class ActiviteAdmin(admin.ModelAdmin):
    list_display = ['code', 'annee', 'orientation', 'structure', 'cout_gnf', 'statut_financement']
    list_filter = ['annee', 'orientation', 'statut_financement', 'niveau_responsabilite']
    search_fields = ['code', 'libelle', 'partenaires']
    ordering = ['annee', 'code']
    autocomplete_fields = ['structure']
