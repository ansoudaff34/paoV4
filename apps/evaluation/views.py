"""
apps/evaluation/views.py
=========================
Vues d'évaluation.

Contrôle d'accès v2 :
  - liste_evaluation : filtré par structure pour les SERVICE
  - saisir_realisation : peut_modifier_activite() vérifié
  - api_realisation : peut_voir_activite() vérifié
"""

import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST

from apps.planification.models import AnneePAO, Activite
from apps.evaluation.models import BilanAnnuel, RealActivite
from apps.evaluation.forms import RealActiviteForm
from apps.core.models import Structure, OrientationStrategique
from apps.administration.models import JournalAudit


# ── Liste évaluation ──────────────────────────────────────────────────────────
@login_required
def liste_evaluation(request):
    """
    Liste des activités à évaluer.
    Filtrée par structure pour les SERVICE.
    """
    annee_id = request.GET.get('annee') or request.session.get('annee_selectionnee_id')
    annee = AnneePAO.objects.filter(pk=annee_id).first() if annee_id else None
    if not annee:
        annee = AnneePAO.objects.filter(statut=AnneePAO.STATUT_EN_COURS).first()

    qs_base = Activite.objects.filter(annee=annee) if annee else Activite.objects.none()
    qs = request.user.filtrer_activites(
        qs_base.select_related('structure', 'orientation').prefetch_related('realisation')
    )

    q = request.GET.get('q', '')
    orient_id = request.GET.get('orient', '')
    struct_id = request.GET.get('struct', '')
    bilan_f = request.GET.get('bilan', '')

    if q:
        qs = qs.filter(Q(code__icontains=q) | Q(libelle__icontains=q))
    if orient_id:
        qs = qs.filter(orientation_id=orient_id)
    if struct_id:
        qs = qs.filter(structure_id=struct_id)
    if bilan_f:
        qs = qs.filter(realisation__bilan_physique=bilan_f)

    paginator = Paginator(qs.order_by('code'), 15)
    page_obj = paginator.get_page(request.GET.get('page', 1))

    # Structures disponibles dans le sélecteur
    if request.user.acces_global:
        structures_filtre = Structure.objects.filter(active=True)
    else:
        structures_filtre = Structure.objects.filter(
            id=request.user.structure_id
        ) if request.user.structure_id else Structure.objects.none()

    return render(request, 'evaluation/liste_evaluation.html', {
        'annee': annee,
        'page_obj': page_obj,
        'orientations': OrientationStrategique.objects.all(),
        'structures': structures_filtre,
        'bilans_choices': RealActivite.BILANS,
        'filtres': {'q': q, 'orient': orient_id, 'struct': struct_id, 'bilan': bilan_f},
    })


# ── Saisir/modifier une réalisation ──────────────────────────────────────────
@login_required
def saisir_realisation(request, activite_pk):
    """
    Saisie de réalisation d'une activité.
    Droits : peut_evaluer (global) ET peut_modifier_activite (par structure).
    """
    activite = get_object_or_404(
        Activite.objects.select_related('annee', 'structure'), pk=activite_pk
    )

    if not request.user.peut_evaluer:
        msg = "Droits insuffisants pour saisir des évaluations."
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': msg}, status=403)
        messages.error(request, msg)
        return redirect('liste_evaluation')

    if not request.user.peut_modifier_activite(activite):
        msg = "Vous ne pouvez évaluer que les activités de votre structure."
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'error': msg}, status=403)
        messages.error(request, msg)
        return redirect('liste_evaluation')

    real, created = RealActivite.objects.get_or_create(
        activite=activite,
        defaults={'budget_prevu': activite.cout_gnf}
    )

    if request.method == 'POST':
        form = RealActiviteForm(request.POST, instance=real)
        if form.is_valid():
            r = form.save(commit=False)
            r.saisi_par = request.user
            r.save()
            _mettre_a_jour_bilan(activite.annee)
            action = 'CRÉATION' if created else 'MODIFICATION'
            JournalAudit.enregistrer(
                request, action, f'Réalisation {activite.code}',
                f"Saisie réalisation {activite.code}"
            )
            messages.success(request, f"Réalisation de {activite.code} enregistrée.")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True})
            return redirect('liste_evaluation')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = RealActiviteForm(instance=real)

    return render(request, 'evaluation/form_realisation.html', {
        'activite': activite,
        'form': form,
        'real': real,
    })


# ── Bilan de synthèse ─────────────────────────────────────────────────────────
@login_required
def bilan_annuel(request):
    """Bilan de synthèse — données filtrées selon la structure de l'utilisateur."""
    annee_id = request.GET.get('annee') or request.session.get('annee_selectionnee_id')
    annee = AnneePAO.objects.filter(pk=annee_id).first() if annee_id else None
    if not annee:
        annee = AnneePAO.objects.exclude(statut=AnneePAO.STATUT_FUTUR).order_by('-annee').first()

    bilan = None
    by_orient = []
    by_niveau = []

    if annee:
        bilan = getattr(annee, 'bilan_annuel', None)
        reals_qs = RealActivite.objects.filter(activite__annee=annee).select_related(
            'activite__orientation', 'activite__structure'
        )
        # Filtrer les réalisations visibles
        if not request.user.acces_global and request.user.structure_id:
            reals_qs = reals_qs.filter(activite__structure_id=request.user.structure_id)

        for os in OrientationStrategique.objects.all():
            r_qs = reals_qs.filter(activite__orientation=os)
            total = r_qs.count()
            real_count = r_qs.filter(bilan_physique='Realisee').count()
            by_orient.append({
                'label': os.libelle_court,
                'planifie': total,
                'realise': real_count,
                'taux': round(real_count / total * 100, 1) if total else 0,
                'couleur': os.couleur_hex,
            })

        for niveau, label in [
            ('Central', 'Central'), ('Regional', 'Régional'),
            ('Prefectoral', 'Préfectoral'), ('Communautaire', 'Communautaire')
        ]:
            r_qs = reals_qs.filter(activite__niveau_responsabilite=niveau)
            total = r_qs.count()
            real_count = r_qs.filter(bilan_physique='Realisee').count()
            by_niveau.append({
                'label': label,
                'planifie': total,
                'realise': real_count,
                'taux': round(real_count / total * 100, 1) if total else 0,
            })

    return render(request, 'evaluation/bilan_annuel.html', {
        'annee': annee,
        'bilan': bilan,
        'by_orient': by_orient,
        'by_niveau': by_niveau,
        'by_orient_json': json.dumps(by_orient),
        'by_niveau_json': json.dumps(by_niveau),
    })


# ── API JSON réalisation (pour modal AJAX) ────────────────────────────────────
@login_required
def api_realisation(request, activite_pk):
    """Retourne les données de réalisation en JSON. Vérifie la visibilité."""
    activite = get_object_or_404(Activite, pk=activite_pk)

    if not request.user.peut_voir_activite(activite):
        return JsonResponse({'error': 'Accès interdit'}, status=403)

    try:
        r = activite.realisation
        data = {
            'id': r.pk,
            'bilan_physique': r.bilan_physique,
            'budget_prevu': r.budget_prevu,
            'budget_mobilise': r.budget_mobilise,
            'budget_execute': r.budget_execute,
            'taux_mobilisation': float(r.taux_mobilisation),
            'taux_execution': float(r.taux_execution),
            'performance_mobilisation': r.performance_mobilisation,
            'performance_execution': r.performance_execution,
            'source_financement': r.source_financement,
            'observations': r.observations,
        }
    except RealActivite.DoesNotExist:
        data = {'budget_prevu': activite.cout_gnf}

    return JsonResponse(data)


# ── Helpers ───────────────────────────────────────────────────────────────────
def _mettre_a_jour_bilan(annee):
    """Met à jour (ou crée) le bilan annuel pour une année PAO."""
    bilan, _ = BilanAnnuel.objects.get_or_create(annee=annee)
    bilan.recalculer()
