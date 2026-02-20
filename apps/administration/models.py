"""
apps/administration/models.py
==============================
Modèles d'administration :
  - JournalAudit : trace toutes les actions des utilisateurs
"""

from django.db import models
from django.utils import timezone


class JournalAudit(models.Model):
    """
    Journal d'audit : enregistre toutes les actions significatives.
    Immuable : aucun champ update_at, pas de modification possible.
    """
    horodatage = models.DateTimeField(default=timezone.now, db_index=True)
    utilisateur = models.ForeignKey(
        'core.Utilisateur', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='actions_audit'
    )
    login_utilisateur = models.CharField(max_length=50, blank=True)  # Dénormalisé pour conservation
    action = models.CharField(max_length=50, db_index=True)   # ex: CONNEXION, CRÉATION, MODIFICATION
    entite = models.CharField(max_length=100)                  # ex: "Activité ANSS_01"
    detail = models.TextField(blank=True)
    adresse_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        verbose_name = "Journal d'Audit"
        verbose_name_plural = "Journal d'Audit"
        ordering = ['-horodatage']

    def __str__(self):
        return f"[{self.horodatage:%Y-%m-%d %H:%M}] {self.login_utilisateur} — {self.action} — {self.entite}"

    @classmethod
    def enregistrer(cls, request, action, entite, detail=''):
        """Méthode utilitaire pour créer une entrée d'audit."""
        user = request.user if request.user.is_authenticated else None
        login = user.login if user else 'anonyme'
        ip = cls._get_ip(request)
        cls.objects.create(
            utilisateur=user,
            login_utilisateur=login,
            action=action,
            entite=entite,
            detail=detail,
            adresse_ip=ip,
        )

    @staticmethod
    def _get_ip(request):
        """Extrait l'adresse IP réelle (en tenant compte des proxys)."""
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded:
            return x_forwarded.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')
