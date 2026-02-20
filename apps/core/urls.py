"""apps/core/urls.py"""
from django.urls import path
from apps.core import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('connexion/', views.vue_connexion, name='connexion'),
    path('deconnexion/', views.vue_deconnexion, name='deconnexion'),
    path('overview/', views.vue_overview, name='overview'),
    path('structures/', views.vue_structures, name='structures'),
    path('api/dashboard/<int:annee_id>/', views.api_dashboard_data, name='api_dashboard'),
]
