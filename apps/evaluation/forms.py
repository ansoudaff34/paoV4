"""apps/evaluation/forms.py"""
from django import forms
from apps.evaluation.models import RealActivite


class RealActiviteForm(forms.ModelForm):
    class Meta:
        model = RealActivite
        fields = [
            'bilan_physique',
            'budget_prevu', 'budget_mobilise', 'budget_execute',
            'source_financement', 'observations',
        ]
        widgets = {
            'observations': forms.Textarea(attrs={'rows': 2}),
            'budget_prevu': forms.NumberInput(attrs={'min': 0}),
            'budget_mobilise': forms.NumberInput(attrs={'min': 0}),
            'budget_execute': forms.NumberInput(attrs={'min': 0}),
        }
        labels = {
            'bilan_physique': 'Bilan physique',
            'budget_prevu': 'Budget prévu (GNF)',
            'budget_mobilise': 'Budget mobilisé (GNF)',
            'budget_execute': 'Budget exécuté (GNF)',
            'source_financement': 'Source de financement',
            'observations': 'Observations',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'finput')
