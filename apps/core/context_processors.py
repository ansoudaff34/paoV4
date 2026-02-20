"""
apps/core/context_processors.py
=================================
Contexte global injecté dans tous les templates.
v2 : injection du taux dollar depuis ParametreGlobal (avec cache).
"""
from apps.planification.models import AnneePAO
from apps.core.models import ParametreGlobal


def app_context(request):
    """
    Contexte global injecté dans tous les templates.
    Ne modifie la session que sur les requêtes de navigation (pas AJAX).
    """
    if not request.user.is_authenticated:
        return {}

    annees = AnneePAO.objects.order_by('annee')
    annee_courante = AnneePAO.objects.filter(statut=AnneePAO.STATUT_EN_COURS).first()

    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    annee_id = request.session.get('annee_selectionnee_id')

    annee_get = request.GET.get('annee')
    if annee_get and not is_ajax:
        try:
            annee_id = int(annee_get)
            request.session['annee_selectionnee_id'] = annee_id
        except (ValueError, TypeError):
            pass

    annee_active = None
    if annee_id:
        try:
            annee_active = AnneePAO.objects.get(pk=annee_id)
        except AnneePAO.DoesNotExist:
            annee_id = None

    if not annee_active:
        annee_active = annee_courante or annees.last()

    # Taux dollar (depuis cache — pas de requête DB si déjà en cache)
    taux_dollar = ParametreGlobal.get_taux_dollar()

    return {
        'annees_pao': annees,
        'annee_courante_pao': annee_courante,
        'annee_active_pao': annee_active,
        'taux_dollar_global': taux_dollar,  # Disponible dans tous les templates
    }
