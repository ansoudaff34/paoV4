"""
apps/core/models.py
===================
Modèles fondamentaux :
  - Utilisateur            : authentification personnalisée
  - Structure              : référentiel des structures (CRUD admin)
  - OrientationStrategique : 4 orientations PNDS (CRUD admin)
  - Cible                  : référentiel cibles (dynamique) [NOUVEAU]
  - NiveauExecutable       : référentiel niveaux (dynamique) [NOUVEAU]
  - TypeSource             : référentiel types sources (dynamique) [NOUVEAU]
  - ParametreGlobal        : paramètres système - taux dollar (NOUVEAU)

Modifications v2 :
  - Ajout peut_voir_activite, peut_modifier_activite, filtrer_activites sur Utilisateur
  - Nouveaux référentiels dynamiques Cible, NiveauExecutable, TypeSource
  - ParametreGlobal avec cache optimisé pour taux dollar
"""

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.core.cache import cache
from django.db import models
from django.utils import timezone


# ── Gestionnaire d'utilisateurs ───────────────────────────────────────────────
class UtilisateurManager(BaseUserManager):
    def create_user(self, login, password=None, **extra_fields):
        if not login:
            raise ValueError("Le login est obligatoire.")
        extra_fields.setdefault('is_active', True)
        user = self.model(login=login, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, login, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', Utilisateur.ROLE_ADMIN)
        return self.create_user(login, password, **extra_fields)


# ── Modèle Utilisateur ────────────────────────────────────────────────────────
class Utilisateur(AbstractBaseUser, PermissionsMixin):
    """
    Utilisateur personnalisé du système PAO.

    Contrôle d'accès par structure (v2) :
      - ADMIN     : accès complet, toutes structures
      - DIRECTION : lecture + évaluation, toutes structures
      - SERVICE   : modification uniquement de SA structure
      - LECTURE   : lecture seule, toutes structures
    """
    ROLE_ADMIN = 'ADMIN'
    ROLE_DIRECTION = 'DIRECTION'
    ROLE_SERVICE = 'SERVICE'
    ROLE_LECTURE = 'LECTURE'

    ROLES = [
        (ROLE_ADMIN, 'Administrateur'),
        (ROLE_DIRECTION, 'Direction'),
        (ROLE_SERVICE, 'Chef de Service'),
        (ROLE_LECTURE, 'Lecture seule'),
    ]

    login = models.CharField(max_length=50, unique=True, verbose_name="Identifiant")
    nom_complet = models.CharField(max_length=150, verbose_name="Nom complet")
    role = models.CharField(max_length=20, choices=ROLES, default=ROLE_LECTURE)
    structure = models.ForeignKey(
        'Structure', on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="Structure d'appartenance"
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_creation = models.DateTimeField(default=timezone.now)
    derniere_connexion_pao = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = 'login'
    REQUIRED_FIELDS = ['nom_complet']

    objects = UtilisateurManager()

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ['nom_complet']

    def __str__(self):
        return f"{self.nom_complet} ({self.login})"

    # ── Permissions globales (inchangées) ─────────────────────────────────────

    @property
    def peut_modifier(self):
        """Peut créer/modifier des activités (vérification globale)."""
        return self.role in (self.ROLE_ADMIN, self.ROLE_SERVICE)

    @property
    def peut_evaluer(self):
        """Peut saisir des bilans d'évaluation."""
        return self.role in (self.ROLE_ADMIN, self.ROLE_DIRECTION, self.ROLE_SERVICE)

    @property
    def est_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def est_direction(self):
        return self.role == self.ROLE_DIRECTION

    @property
    def acces_global(self):
        """True si l'utilisateur voit toutes les structures sans restriction."""
        return self.role in (self.ROLE_ADMIN, self.ROLE_DIRECTION, self.ROLE_LECTURE)

    # ── Permissions par objet (NOUVEAU v2) ────────────────────────────────────

    def peut_voir_activite(self, activite):
        """
        Vérifie si l'utilisateur peut consulter une activité spécifique.
        - ADMIN / DIRECTION / LECTURE : accès global
        - SERVICE : uniquement les activités de sa structure
        """
        if self.acces_global:
            return True
        return (
            self.structure_id is not None
            and activite.structure_id == self.structure_id
        )

    def peut_modifier_activite(self, activite):
        """
        Vérifie si l'utilisateur peut modifier ou évaluer une activité spécifique.
        - ADMIN : tous droits
        - SERVICE : uniquement les activités de SA structure
        - DIRECTION / LECTURE : interdit
        """
        if self.role == self.ROLE_ADMIN:
            return True
        if self.role == self.ROLE_SERVICE:
            return (
                self.structure_id is not None
                and activite.structure_id == self.structure_id
            )
        return False

    def filtrer_activites(self, queryset):
        """
        Applique le filtre de visibilité structure sur un queryset d'Activite.
        Usage : qs = request.user.filtrer_activites(Activite.objects.filter(annee=annee))
        """
        if self.acces_global:
            return queryset
        if self.structure_id:
            return queryset.filter(structure_id=self.structure_id)
        return queryset.none()


# ── Modèle Structure ──────────────────────────────────────────────────────────
class Structure(models.Model):
    """
    Référentiel des structures sanitaires et administratives du MSHP.
    Gérable via l'interface d'administration (CRUD complet).
    """
    NIVEAU_CENTRAL = 'Central'
    NIVEAU_REGIONAL = 'Regional'
    NIVEAU_PREFECTORAL = 'Prefectoral'
    NIVEAU_COMMUNAUTAIRE = 'Communautaire'

    NIVEAUX = [
        (NIVEAU_CENTRAL, 'Central'),
        (NIVEAU_REGIONAL, 'Régional'),
        (NIVEAU_PREFECTORAL, 'Préfectoral'),
        (NIVEAU_COMMUNAUTAIRE, 'Communautaire'),
    ]

    TYPE_DIRECTION = 'Direction Nationale'
    TYPE_PROGRAMME = 'Programme National'
    TYPE_HOPITAL = 'Hôpital'
    TYPE_IRS = 'Inspection Régionale'
    TYPE_DPS = 'Direction Préfectorale'
    TYPE_AUTRE = 'Autre'

    TYPES = [
        (TYPE_DIRECTION, 'Direction Nationale'),
        (TYPE_PROGRAMME, 'Programme National'),
        (TYPE_HOPITAL, 'Hôpital / Centre'),
        (TYPE_IRS, 'Inspection Régionale de Santé'),
        (TYPE_DPS, 'Direction Préfectorale de Santé'),
        (TYPE_AUTRE, 'Autre'),
    ]

    nom = models.CharField(max_length=200, unique=True, verbose_name="Nom de la structure")
    sigle = models.CharField(max_length=30, blank=True, verbose_name="Sigle / Acronyme")
    niveau = models.CharField(max_length=20, choices=NIVEAUX, default=NIVEAU_CENTRAL)
    type_structure = models.CharField(max_length=50, choices=TYPES, default=TYPE_AUTRE)
    region = models.CharField(max_length=50, blank=True, verbose_name="Région (si applicable)")
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Structure"
        verbose_name_plural = "Structures"
        ordering = ['niveau', 'nom']

    def __str__(self):
        return self.sigle if self.sigle else self.nom

    @property
    def peut_etre_supprimee(self):
        """True si aucune activité ni aucun utilisateur n'est rattaché."""
        return (
            not self.activites.exists()
            and not self.utilisateur_set.exists()
        )


# ── Orientation Stratégique ───────────────────────────────────────────────────
class OrientationStrategique(models.Model):
    """
    Orientations stratégiques du PNDS.
    Gérable via l'interface d'administration (CRUD complet).
    """
    code = models.CharField(max_length=10, unique=True)
    libelle_court = models.CharField(max_length=50)
    libelle_long = models.TextField()
    couleur_hex = models.CharField(max_length=7, default='#003F87')
    ordre = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "Orientation Stratégique"
        verbose_name_plural = "Orientations Stratégiques"
        ordering = ['ordre']

    def __str__(self):
        return f"{self.libelle_court} — {self.libelle_long[:60]}"

    @property
    def nb_activites(self):
        """Nombre d'activités rattachées à cette orientation."""
        return self.activite_set.count()

    @property
    def peut_etre_supprimee(self):
        return not self.activite_set.exists()


# ── Cible (référentiel dynamique) ─────────────────────────────────────────────
class Cible(models.Model):
    """
    Référentiel dynamique des cibles d'activité.
    Remplace les choices hardcodées dans Activite.cible.
    Les codes existants (Gestionnaires, PopGen, etc.) sont compatibles.
    """
    code = models.CharField(max_length=30, unique=True, verbose_name="Code interne")
    libelle = models.CharField(max_length=100, verbose_name="Libellé affiché")
    ordre = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Cible"
        verbose_name_plural = "Cibles"
        ordering = ['ordre', 'libelle']

    def __str__(self):
        return self.libelle

    @property
    def peut_etre_supprimee(self):
        from apps.planification.models import Activite
        return not Activite.objects.filter(cible=self.code).exists()


# ── Niveau d'exécution / responsabilité (référentiel dynamique) ───────────────
class NiveauExecutable(models.Model):
    """
    Référentiel dynamique des niveaux d'exécution et de responsabilité.
    Remplace les choices hardcodées dans Activite.niveau_responsabilite / niveau_execution.
    """
    code = models.CharField(max_length=30, unique=True, verbose_name="Code interne")
    libelle = models.CharField(max_length=100, verbose_name="Libellé affiché")
    ordre = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Niveau"
        verbose_name_plural = "Niveaux"
        ordering = ['ordre', 'libelle']

    def __str__(self):
        return self.libelle

    @property
    def peut_etre_supprime(self):
        from apps.planification.models import Activite
        return (
            not Activite.objects.filter(niveau_responsabilite=self.code).exists()
            and not Activite.objects.filter(niveau_execution=self.code).exists()
        )


# ── Type de source de financement (référentiel dynamique) ─────────────────────
class TypeSource(models.Model):
    """
    Référentiel dynamique des types de sources de financement.
    Remplace les choices hardcodées dans Activite.type_source.
    """
    code = models.CharField(max_length=30, unique=True, verbose_name="Code interne")
    libelle = models.CharField(max_length=100, verbose_name="Libellé affiché")
    ordre = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Type de Source"
        verbose_name_plural = "Types de Sources"
        ordering = ['ordre', 'libelle']

    def __str__(self):
        return self.libelle

    @property
    def peut_etre_supprime(self):
        from apps.planification.models import Activite
        return not Activite.objects.filter(type_source=self.code).exists()


# ── Paramètre Global ──────────────────────────────────────────────────────────
class ParametreGlobal(models.Model):
    """
    Paramètres système modifiables par un administrateur.

    Pattern : clé/valeur avec cache automatique.
    Le taux dollar est la clé principale utilisée pour les conversions GNF <-> USD.

    Comportement du cache :
      - Durée : 5 minutes (suffisant pour éviter les requêtes répétées)
      - Invalidation : immédiate à chaque modification (via save())
      - Thread-safe : utilise le cache Django standard
    """
    CACHE_PREFIX = 'parametre_global_'
    CACHE_TTL = 300  # 5 minutes

    CLE_TAUX_DOLLAR = 'taux_dollar'

    # Valeurs par défaut (utilisées si la clé n'existe pas encore en DB)
    DEFAULTS = {
        CLE_TAUX_DOLLAR: '8756.0',
    }

    cle = models.CharField(max_length=50, unique=True, verbose_name="Clé")
    valeur = models.CharField(max_length=500, verbose_name="Valeur")
    description = models.CharField(max_length=200, blank=True, verbose_name="Description")
    modifie_le = models.DateTimeField(auto_now=True)
    modifie_par = models.ForeignKey(
        'Utilisateur', on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="Modifié par"
    )

    class Meta:
        verbose_name = "Paramètre Global"
        verbose_name_plural = "Paramètres Globaux"
        ordering = ['cle']

    def __str__(self):
        return f"{self.cle} = {self.valeur}"

    def save(self, *args, **kwargs):
        """Invalide le cache immédiatement à chaque modification."""
        super().save(*args, **kwargs)
        cache.delete(self.CACHE_PREFIX + self.cle)

    # ── API de lecture ────────────────────────────────────────────────────────

    @classmethod
    def get(cls, cle: str, default=None):
        """Lit un paramètre avec cache. Retourne la valeur str ou default."""
        cache_key = cls.CACHE_PREFIX + cle
        valeur = cache.get(cache_key)
        if valeur is None:
            try:
                obj = cls.objects.get(cle=cle)
                valeur = obj.valeur
            except cls.DoesNotExist:
                valeur = cls.DEFAULTS.get(cle, default)
            if valeur is not None:
                cache.set(cache_key, valeur, cls.CACHE_TTL)
        return valeur

    @classmethod
    def get_float(cls, cle: str, default: float = 0.0) -> float:
        """Lit un paramètre numérique en float."""
        try:
            return float(cls.get(cle) or default)
        except (ValueError, TypeError):
            return default

    @classmethod
    def set(cls, cle: str, valeur, description: str = '', user=None):
        """Met à jour ou crée un paramètre et invalide le cache."""
        obj, _ = cls.objects.update_or_create(
            cle=cle,
            defaults={
                'valeur': str(valeur),
                'description': description,
                'modifie_par': user,
            }
        )
        cache.delete(cls.CACHE_PREFIX + cle)
        return obj

    # ── Raccourcis métier ─────────────────────────────────────────────────────

    @classmethod
    def get_taux_dollar(cls) -> float:
        """Retourne le taux GNF/USD courant (depuis cache ou DB)."""
        return cls.get_float(cls.CLE_TAUX_DOLLAR, default=8756.0)

    @classmethod
    def convertir_gnf_en_usd(cls, montant_gnf: int) -> float:
        """Convertit GNF → USD avec le taux courant."""
        taux = cls.get_taux_dollar()
        return round(montant_gnf / taux, 2) if taux > 0 else 0.0

    @classmethod
    def convertir_usd_en_gnf(cls, montant_usd: float) -> int:
        """Convertit USD → GNF avec le taux courant."""
        return round(montant_usd * cls.get_taux_dollar())
