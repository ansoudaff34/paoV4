"""apps/evaluation/urls.py"""
from django.urls import path
from apps.evaluation import views

urlpatterns = [
    path('', views.liste_evaluation, name='liste_evaluation'),
    path('activite/<int:activite_pk>/saisir/', views.saisir_realisation, name='saisir_realisation'),
    path('activite/<int:activite_pk>/api/', views.api_realisation, name='api_realisation'),
    path('bilan/', views.bilan_annuel, name='bilan_annuel'),
]
