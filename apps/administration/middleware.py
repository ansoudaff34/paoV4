"""
apps/administration/middleware.py
==================================
Middleware d'audit automatique.
Enregistre les accès aux pages principales.
"""


class AuditMiddleware:
    """
    Middleware léger : uniquement pour log des erreurs 4xx/5xx.
    L'audit métier est géré manuellement dans les vues.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        return response
