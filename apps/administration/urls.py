"""apps/administration/urls.py"""
from django.urls import path
from apps.administration import views

urlpatterns = [
    # ── Utilisateurs ─────────────────────────────────────────────────────────
    path('utilisateurs/', views.liste_utilisateurs, name='liste_utilisateurs'),
    path('utilisateurs/nouveau/', views.creer_utilisateur, name='creer_utilisateur'),
    path('utilisateurs/<int:pk>/modifier/', views.modifier_utilisateur, name='modifier_utilisateur'),

    # ── Journal d'audit ───────────────────────────────────────────────────────
    path('audit/', views.journal_audit, name='journal_audit'),

    # ── Paramètres système (taux dollar) ──────────────────────────────────────
    path('parametres/', views.gestion_parametres, name='gestion_parametres'),

    # ── Référentiel : Orientations ────────────────────────────────────────────
    path('referentiels/orientations/', views.liste_orientations, name='liste_orientations'),
    path('referentiels/orientations/nouveau/', views.creer_orientation, name='creer_orientation'),
    path('referentiels/orientations/<int:pk>/modifier/', views.modifier_orientation, name='modifier_orientation'),
    path('referentiels/orientations/<int:pk>/supprimer/', views.supprimer_orientation, name='supprimer_orientation'),

    # ── Référentiel : Structures ──────────────────────────────────────────────
    path('referentiels/structures/', views.liste_structures_admin, name='liste_structures_admin'),
    path('referentiels/structures/nouvelle/', views.creer_structure, name='creer_structure'),
    path('referentiels/structures/<int:pk>/modifier/', views.modifier_structure, name='modifier_structure'),
    path('referentiels/structures/<int:pk>/supprimer/', views.supprimer_structure, name='supprimer_structure'),

    # ── Référentiel : Cibles ──────────────────────────────────────────────────
    path('referentiels/cibles/', views.liste_cibles, name='liste_cibles'),
    path('referentiels/cibles/nouvelle/', views.creer_cible, name='creer_cible'),
    path('referentiels/cibles/<int:pk>/modifier/', views.modifier_cible, name='modifier_cible'),
    path('referentiels/cibles/<int:pk>/supprimer/', views.supprimer_cible, name='supprimer_cible'),

    # ── Référentiel : Niveaux ─────────────────────────────────────────────────
    path('referentiels/niveaux/', views.liste_niveaux, name='liste_niveaux'),
    path('referentiels/niveaux/nouveau/', views.creer_niveau, name='creer_niveau'),
    path('referentiels/niveaux/<int:pk>/modifier/', views.modifier_niveau, name='modifier_niveau'),
    path('referentiels/niveaux/<int:pk>/supprimer/', views.supprimer_niveau, name='supprimer_niveau'),

    # ── Référentiel : Types de source ─────────────────────────────────────────
    path('referentiels/types-source/', views.liste_types_source, name='liste_types_source'),
    path('referentiels/types-source/nouveau/', views.creer_type_source, name='creer_type_source'),
    path('referentiels/types-source/<int:pk>/modifier/', views.modifier_type_source, name='modifier_type_source'),
    path('referentiels/types-source/<int:pk>/supprimer/', views.supprimer_type_source, name='supprimer_type_source'),
]
