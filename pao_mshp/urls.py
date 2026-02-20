"""
URLs principales — PAO Multi-Annuel MSHP
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Interface d'administration Django (accès superuser uniquement)
    path('django-admin/', admin.site.urls),

    # Authentification (connexion/déconnexion)
    path('', include('apps.core.urls')),

    # Module Planification (activités PAO)
    path('planification/', include('apps.planification.urls')),

    # Module Évaluation (bilans, réalisations)
    path('evaluation/', include('apps.evaluation.urls')),

    # Module Administration (utilisateurs, audit)
    path('administration/', include('apps.administration.urls')),
]

# En développement : servir les fichiers media
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Personnalisation de l'admin Django
admin.site.site_header = "MSHP — Administration PAO"
admin.site.site_title = "PAO Multi-Annuel"
admin.site.index_title = "Tableau de bord administrateur"
