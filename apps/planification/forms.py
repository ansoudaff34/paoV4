"""
apps/planification/forms.py
============================
Formulaires Django pour la planification.

v2 :
  - ActiviteForm accepte un paramètre 'user' pour adapter les choix
    disponibles selon le rôle (SERVICE voit uniquement sa structure)
  - Les choices cible / niveau / type_source sont chargés depuis les
    référentiels dynamiques (Cible, NiveauExecutable, TypeSource).
  - Fallback sur les choices statiques si la table est vide.
"""
from django import forms
from apps.planification.models import Activite, AnneePAO
from apps.core.models import Structure, ParametreGlobal


def _get_cible_choices():
    """Choix dynamiques des cibles depuis le référentiel."""
    from apps.core.models import Cible
    try:
        qs = Cible.objects.filter(active=True).order_by('ordre', 'libelle')
        if qs.exists():
            return [(c.code, c.libelle) for c in qs]
    except Exception:
        pass
    return Activite.CIBLES  # fallback statique


def _get_niveau_choices():
    """Choix dynamiques des niveaux depuis le référentiel."""
    from apps.core.models import NiveauExecutable
    try:
        qs = NiveauExecutable.objects.filter(active=True).order_by('ordre', 'libelle')
        if qs.exists():
            return [(n.code, n.libelle) for n in qs]
    except Exception:
        pass
    return Activite.NIVEAUX  # fallback statique


def _get_type_source_choices():
    """Choix dynamiques des types de source depuis le référentiel."""
    from apps.core.models import TypeSource
    try:
        qs = TypeSource.objects.filter(active=True).order_by('ordre', 'libelle')
        if qs.exists():
            return [(t.code, t.libelle) for t in qs]
    except Exception:
        pass
    return Activite.TYPES_SOURCE  # fallback statique


class ActiviteForm(forms.ModelForm):
    """
    Formulaire de création/modification d'une activité PAO.

    Paramètre 'user' (optionnel) :
      - ADMIN / DIRECTION : toutes les structures disponibles
      - SERVICE : uniquement sa propre structure (verrouillée)

    Les champs cible, niveau_*, type_source utilisent des ChoiceField dynamiques.
    """

    # Surcharge avec ChoiceField dynamiques — choices injectés dans __init__
    cible = forms.ChoiceField(label='Cible', choices=[])
    niveau_responsabilite = forms.ChoiceField(label='Niveau responsabilité', choices=[])
    niveau_execution = forms.ChoiceField(label="Niveau d'exécution", choices=[])
    type_source = forms.ChoiceField(label='Type de source', choices=[])

    class Meta:
        model = Activite
        fields = [
            'annee', 'code', 'libelle', 'orientation', 'categorie_cout', 'cible',
            'niveau_responsabilite', 'niveau_execution', 'structure',
            'cout_gnf', 'cout_usd',
            'statut_financement', 'type_source', 'partenaires',
            'commentaires',
        ]
        widgets = {
            'libelle': forms.Textarea(attrs={'rows': 3}),
            'commentaires': forms.Textarea(attrs={'rows': 2}),
            'cout_gnf': forms.NumberInput(attrs={'min': 0}),
            'cout_usd': forms.NumberInput(attrs={'min': 0, 'step': '0.01'}),
        }
        labels = {
            'annee': 'Année PAO',
            'code': 'Code activité',
            'libelle': "Libellé de l'activité",
            'orientation': 'Orientation stratégique',
            'categorie_cout': 'Catégorie de coût',
            'cout_gnf': 'Coût estimé (GNF)',
            'cout_usd': 'Coût estimé (USD)',
            'statut_financement': 'Statut de financement',
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        # ── Choices dynamiques ────────────────────────────────────────────────
        self.fields['cible'].choices = _get_cible_choices()
        self.fields['niveau_responsabilite'].choices = _get_niveau_choices()
        self.fields['niveau_execution'].choices = _get_niveau_choices()
        self.fields['type_source'].choices = _get_type_source_choices()

        # ── CSS uniforme ──────────────────────────────────────────────────────
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'finput')

        # ── Filtrage structures selon rôle ────────────────────────────────────
        if user and user.role == user.ROLE_SERVICE and user.structure_id:
            self.fields['structure'].queryset = Structure.objects.filter(
                id=user.structure_id, active=True
            )
            self.fields['structure'].widget.attrs['readonly'] = True
            self.fields['structure'].widget.attrs['title'] = (
                "Vous ne pouvez créer des activités que pour votre structure."
            )
        else:
            self.fields['structure'].queryset = Structure.objects.filter(
                active=True
            ).order_by('nom')

        # ── Aide taux dollar ──────────────────────────────────────────────────
        taux = ParametreGlobal.get_taux_dollar()
        self.fields['cout_usd'].help_text = f"Taux courant : 1 USD = {taux:,.0f} GNF"

    def clean_cible(self):
        val = self.cleaned_data.get('cible')
        if val not in [c[0] for c in _get_cible_choices()]:
            raise forms.ValidationError(f"Cible invalide : '{val}'.")
        return val

    def clean_niveau_responsabilite(self):
        val = self.cleaned_data.get('niveau_responsabilite')
        if val not in [c[0] for c in _get_niveau_choices()]:
            raise forms.ValidationError(f"Niveau invalide : '{val}'.")
        return val

    def clean_niveau_execution(self):
        val = self.cleaned_data.get('niveau_execution')
        if val not in [c[0] for c in _get_niveau_choices()]:
            raise forms.ValidationError(f"Niveau invalide : '{val}'.")
        return val

    def clean_type_source(self):
        val = self.cleaned_data.get('type_source')
        if val not in [c[0] for c in _get_type_source_choices()]:
            raise forms.ValidationError(f"Type source invalide : '{val}'.")
        return val


class AnneePAOForm(forms.ModelForm):
    """Formulaire de création d'une nouvelle année PAO."""

    class Meta:
        model = AnneePAO
        fields = ['annee', 'statut', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'finput')

    def clean_annee(self):
        annee = self.cleaned_data['annee']
        if AnneePAO.objects.filter(annee=annee).exclude(
            pk=self.instance.pk if self.instance else None
        ).exists():
            raise forms.ValidationError(f"Un PAO existe déjà pour l'année {annee}.")
        return annee
