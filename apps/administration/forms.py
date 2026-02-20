"""
apps/administration/forms.py
============================
Formulaires pour l'administration.

v2 — Nouveaux formulaires :
  - StructureForm, OrientationForm
  - CibleForm, NiveauExecutableForm, TypeSourceForm
  - ParametreGlobalForm (taux dollar)
"""
from django import forms
from django.core.validators import MinValueValidator

from apps.core.models import (
    Utilisateur, Structure, OrientationStrategique,
    Cible, NiveauExecutable, TypeSource, ParametreGlobal
)


# ── Utilisateur ───────────────────────────────────────────────────────────────
class UtilisateurForm(forms.ModelForm):
    password = forms.CharField(
        label='Mot de passe', widget=forms.PasswordInput, required=False,
        help_text='Laisser vide pour ne pas modifier.'
    )
    password_confirm = forms.CharField(
        label='Confirmer le mot de passe', widget=forms.PasswordInput, required=False
    )

    class Meta:
        model = Utilisateur
        fields = ['login', 'nom_complet', 'role', 'structure', 'is_active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'finput')
        # Seules les structures actives sont proposées
        self.fields['structure'].queryset = Structure.objects.filter(active=True).order_by('nom')

    def clean(self):
        cd = super().clean()
        p1 = cd.get('password')
        p2 = cd.get('password_confirm')
        if p1 and p1 != p2:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        if not self.instance.pk and not p1:
            raise forms.ValidationError("Le mot de passe est obligatoire pour un nouvel utilisateur.")
        return cd


# ── Structure ─────────────────────────────────────────────────────────────────
class StructureForm(forms.ModelForm):
    class Meta:
        model = Structure
        fields = ['nom', 'sigle', 'niveau', 'type_structure', 'region', 'active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'finput')


# ── Orientation Stratégique ───────────────────────────────────────────────────
class OrientationForm(forms.ModelForm):
    class Meta:
        model = OrientationStrategique
        fields = ['code', 'libelle_court', 'libelle_long', 'couleur_hex', 'ordre']
        widgets = {
            'libelle_long': forms.Textarea(attrs={'rows': 2}),
            'couleur_hex': forms.TextInput(attrs={'type': 'color'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'finput')


# ── Cible ─────────────────────────────────────────────────────────────────────
class CibleForm(forms.ModelForm):
    class Meta:
        model = Cible
        fields = ['code', 'libelle', 'ordre', 'active']
        help_texts = {
            'code': "Code unique interne (ex: Gestionnaires). Ne pas modifier après création.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'finput')

    def clean_code(self):
        """Empêche la modification du code si l'objet existe déjà."""
        code = self.cleaned_data['code']
        if self.instance.pk:
            # Modification : vérifier que le code n'a pas changé
            original = Cible.objects.get(pk=self.instance.pk)
            if original.code != code and original.peut_etre_supprimee is False:
                raise forms.ValidationError(
                    "Ce code ne peut pas être modifié : des activités l'utilisent."
                )
        return code


# ── NiveauExecutable ──────────────────────────────────────────────────────────
class NiveauExecutableForm(forms.ModelForm):
    class Meta:
        model = NiveauExecutable
        fields = ['code', 'libelle', 'ordre', 'active']
        help_texts = {
            'code': "Code unique interne (ex: Central). Ne pas modifier après création si utilisé.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'finput')

    def clean_code(self):
        code = self.cleaned_data['code']
        if self.instance.pk:
            original = NiveauExecutable.objects.get(pk=self.instance.pk)
            if original.code != code and not original.peut_etre_supprime:
                raise forms.ValidationError(
                    "Ce code ne peut pas être modifié : des activités l'utilisent."
                )
        return code


# ── TypeSource ────────────────────────────────────────────────────────────────
class TypeSourceForm(forms.ModelForm):
    class Meta:
        model = TypeSource
        fields = ['code', 'libelle', 'ordre', 'active']
        help_texts = {
            'code': "Code unique interne (ex: Etat). Ne pas modifier après création si utilisé.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'finput')

    def clean_code(self):
        code = self.cleaned_data['code']
        if self.instance.pk:
            original = TypeSource.objects.get(pk=self.instance.pk)
            if original.code != code and not original.peut_etre_supprime:
                raise forms.ValidationError(
                    "Ce code ne peut pas être modifié : des activités l'utilisent."
                )
        return code


# ── Paramètre Global (Taux Dollar) ────────────────────────────────────────────
class ParametreGlobalForm(forms.Form):
    """
    Formulaire de modification du taux dollar.
    Affiché sur la page de gestion des paramètres.
    """
    taux_dollar = forms.FloatField(
        label="Taux de change GNF/USD",
        min_value=1.0,
        max_value=100000.0,
        widget=forms.NumberInput(attrs={
            'class': 'finput',
            'step': '1',
            'min': '1',
            'placeholder': '8756',
        }),
        help_text=(
            "Nombre de Francs Guinéens pour 1 Dollar US. "
            "Ce taux sera utilisé pour toutes les conversions financières de l'application."
        ),
        validators=[MinValueValidator(1.0)],
    )

    def __init__(self, *args, taux_actuel=None, **kwargs):
        super().__init__(*args, **kwargs)
        if taux_actuel is not None and not args and not kwargs.get('data'):
            self.fields['taux_dollar'].initial = taux_actuel

    def clean_taux_dollar(self):
        taux = self.cleaned_data['taux_dollar']
        if taux <= 0:
            raise forms.ValidationError("Le taux doit être strictement positif.")
        return round(taux, 2)
