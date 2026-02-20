"""apps/core/admin.py"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from apps.core.models import (
    Utilisateur, Structure, OrientationStrategique,
    Cible, NiveauExecutable, TypeSource, ParametreGlobal
)


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    list_display = ['login', 'nom_complet', 'role', 'structure', 'is_active', 'derniere_connexion_pao']
    list_filter = ['role', 'is_active', 'structure']
    search_fields = ['login', 'nom_complet']
    ordering = ['nom_complet']

    fieldsets = (
        (None, {'fields': ('login', 'password')}),
        ('Informations', {'fields': ('nom_complet', 'role', 'structure')}),
        ('Accès', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Historique', {'fields': ('date_creation', 'derniere_connexion_pao', 'last_login')}),
    )
    add_fieldsets = (
        (None, {'classes': ('wide',), 'fields': ('login', 'nom_complet', 'password1', 'password2', 'role', 'structure')}),
    )

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Mode modification : protéger les champs de date
            return ['date_creation', 'derniere_connexion_pao', 'last_login']
        return []


@admin.register(Structure)
class StructureAdmin(admin.ModelAdmin):
    list_display = ['nom', 'sigle', 'niveau', 'type_structure', 'region', 'active']
    list_filter = ['niveau', 'type_structure', 'active']
    search_fields = ['nom', 'sigle']
    ordering = ['niveau', 'nom']


@admin.register(OrientationStrategique)
class OrientationAdmin(admin.ModelAdmin):
    list_display = ['code', 'libelle_court', 'libelle_long', 'ordre']
    ordering = ['ordre']


@admin.register(Cible)
class CibleAdmin(admin.ModelAdmin):
    list_display = ['code', 'libelle', 'ordre', 'active']
    list_filter = ['active']
    ordering = ['ordre']


@admin.register(NiveauExecutable)
class NiveauExecutableAdmin(admin.ModelAdmin):
    list_display = ['code', 'libelle', 'ordre', 'active']
    list_filter = ['active']
    ordering = ['ordre']


@admin.register(TypeSource)
class TypeSourceAdmin(admin.ModelAdmin):
    list_display = ['code', 'libelle', 'ordre', 'active']
    list_filter = ['active']
    ordering = ['ordre']


@admin.register(ParametreGlobal)
class ParametreGlobalAdmin(admin.ModelAdmin):
    list_display = ['cle', 'valeur', 'description', 'modifie_le', 'modifie_par']
    readonly_fields = ['modifie_le']
    search_fields = ['cle']

    def save_model(self, request, obj, form, change):
        obj.modifie_par = request.user
        super().save_model(request, obj, form, change)
