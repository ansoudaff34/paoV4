"""apps/planification/urls.py"""
from django.urls import path
from apps.planification import views

urlpatterns = [
    path('', views.liste_activites, name='liste_activites'),
    path('nouvelle/', views.creer_activite, name='creer_activite'),
    path('<int:pk>/modifier/', views.modifier_activite, name='modifier_activite'),
    path('<int:pk>/supprimer/', views.supprimer_activite, name='supprimer_activite'),
    path('<int:pk>/detail/', views.detail_activite_json, name='detail_activite_json'),
    path('sous-reserve/', views.vue_sous_reserve, name='sous_reserve'),
    path('export-csv/', views.export_csv, name='export_csv'),
    path('nouvelle-annee/', views.creer_annee_pao, name='creer_annee_pao'),
]
