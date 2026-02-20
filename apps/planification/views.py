"""
apps/planification/views.py
============================
Vues CRUD pour les activités PAO.

Contrôle d'accès par structure (v2) :
  - Liste : filtré par structure pour les SERVICE, global pour les autres
  - Création : ADMIN ou SERVICE (uniquement pour leur structure)
  - Modification : peut_modifier_activite() vérifié
  - Suppression : ADMIN uniquement
"""

import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST, require_GET

from apps.planification.models import AnneePAO, Activite
from apps.planification.forms import ActiviteForm, AnneePAOForm
from apps.core.models import Structure, OrientationStrategique, ParametreGlobal
from apps.administration.models import JournalAudit


# ── Liste des activités ───────────────────────────────────────────────────────
@login_required
def liste_activites(request):
    """
    Liste paginée et filtrée des activités d'une année PAO.
    Le contenu affiché est filtré selon la structure de l'utilisateur connecté.
    """
    annee_id = request.GET.get('annee') or request.session.get('annee_selectionnee_id')
    annees = AnneePAO.objects.order_by('-annee')

    annee = None
    if annee_id:
        try:
            annee = AnneePAO.objects.get(pk=annee_id)
        except AnneePAO.DoesNotExist:
            pass
    if not annee:
        annee = AnneePAO.objects.filter(statut=AnneePAO.STATUT_EN_COURS).first()
    if not annee and annees.exists():
        annee = annees.first()

    # Appliquer le filtre structure selon le rôle de l'utilisateur
    qs_base = Activite.objects.filter(annee=annee) if annee else Activite.objects.none()
    qs = request.user.filtrer_activites(
        qs_base.select_related('structure', 'orientation', 'annee')
    )

    # Filtres additionnels (interface)
    q = request.GET.get('q', '')
    orient_id = request.GET.get('orient', '')
    struct_id = request.GET.get('struct', '')
    sf = request.GET.get('sf', '')

    if q:
        qs = qs.filter(Q(code__icontains=q) | Q(libelle__icontains=q) | Q(partenaires__icontains=q))
    if orient_id:
        qs = qs.filter(orientation_id=orient_id)
    if struct_id:
        qs = qs.filter(structure_id=struct_id)
    if sf:
        qs = qs.filter(statut_financement=sf)

    paginator = Paginator(qs.order_by('code'), 15)
    page_obj = paginator.get_page(request.GET.get('page', 1))

    # Statistiques (sur les activités visibles uniquement)
    stats_qs = request.user.filtrer_activites(
        Activite.objects.filter(annee=annee) if annee else Activite.objects.none()
    )
    stats = {
        'total': stats_qs.count(),
        'budget': stats_qs.aggregate(s=Sum('cout_gnf'))['s'] or 0,
        'acquis': stats_qs.filter(statut_financement='Acquis').aggregate(s=Sum('cout_gnf'))['s'] or 0,
    }

    # Structures disponibles dans le sélecteur (limitées si SERVICE)
    if request.user.acces_global:
        structures_filtre = Structure.objects.filter(active=True).order_by('nom')
    else:
        structures_filtre = Structure.objects.filter(
            id=request.user.structure_id, active=True
        ) if request.user.structure_id else Structure.objects.none()

    return render(request, 'planification/liste_activites.html', {
        'annee': annee,
        'annees': annees,
        'page_obj': page_obj,
        'orientations': OrientationStrategique.objects.all(),
        'structures': structures_filtre,
        'statuts_sf': Activite.STATUTS_FINANCEMENT,
        'stats': stats,
        'filtres': {'q': q, 'orient': orient_id, 'struct': struct_id, 'sf': sf},
        'taux_dollar': ParametreGlobal.get_taux_dollar(),
    })


# ── Créer une activité ────────────────────────────────────────────────────────
@login_required
def creer_activite(request):
    """
    Formulaire de création d'une nouvelle activité.
    SERVICE : pré-sélectionne et verrouille sur sa structure.
    """
    if not request.user.peut_modifier:
        messages.error(request, "Vous n'avez pas les droits pour créer des activités.")
        return redirect('liste_activites')

    annee_id = request.GET.get('annee') or request.session.get('annee_selectionnee_id')
    annee_initiale = AnneePAO.objects.filter(pk=annee_id).first() if annee_id else None

    if request.method == 'POST':
        form = ActiviteForm(request.POST, user=request.user)
        if form.is_valid():
            activite = form.save(commit=False)
            activite.cree_par = request.user
            activite.mois_execution = _build_mois(request.POST)
            activite.save()
            JournalAudit.enregistrer(
                request, 'CRÉATION', f'Activité {activite.code}',
                f"Création de {activite.code} — structure {activite.structure}"
            )
            messages.success(request, f"Activité {activite.code} créée avec succès.")
            return redirect('liste_activites')
    else:
        initial = {'annee': annee_initiale}
        # SERVICE : pré-sélectionner sa structure
        if request.user.role == request.user.ROLE_SERVICE and request.user.structure:
            initial['structure'] = request.user.structure
        form = ActiviteForm(initial=initial, user=request.user)

    return render(request, 'planification/form_activite.html', {
        'form': form,
        'titre': 'Nouvelle Activité',
        'action': 'Créer',
    })


# ── Modifier une activité ─────────────────────────────────────────────────────
@login_required
def modifier_activite(request, pk):
    """
    Formulaire de modification d'une activité existante.
    Vérifie les droits par structure via peut_modifier_activite().
    """
    activite = get_object_or_404(Activite, pk=pk)

    if not request.user.peut_modifier_activite(activite):
        messages.error(request, "Droits insuffisants pour modifier cette activité.")
        return redirect('liste_activites')

    if request.method == 'POST':
        form = ActiviteForm(request.POST, instance=activite, user=request.user)
        if form.is_valid():
            act = form.save(commit=False)
            act.mois_execution = _build_mois(request.POST)
            act.save()
            JournalAudit.enregistrer(
                request, 'MODIFICATION', f'Activité {activite.code}',
                f"Modification de {activite.code}"
            )
            messages.success(request, f"Activité {activite.code} mise à jour.")
            return redirect('liste_activites')
    else:
        form = ActiviteForm(instance=activite, user=request.user)

    return render(request, 'planification/form_activite.html', {
        'form': form,
        'activite': activite,
        'titre': f'Modifier — {activite.code}',
        'action': 'Enregistrer',
    })


# ── Supprimer une activité ────────────────────────────────────────────────────
@login_required
@require_POST
def supprimer_activite(request, pk):
    """Suppression d'une activité (ADMIN uniquement — inchangé)."""
    if not request.user.est_admin:
        messages.error(request, "Seul un administrateur peut supprimer une activité.")
        return redirect('liste_activites')

    activite = get_object_or_404(Activite, pk=pk)
    code = activite.code
    activite.delete()
    JournalAudit.enregistrer(request, 'SUPPRESSION', f'Activité {code}', f"Suppression de {code}")
    messages.success(request, f"Activité {code} supprimée.")
    return redirect('liste_activites')


# ── Détail d'une activité (JSON pour modal) ───────────────────────────────────
@login_required
@require_GET
def detail_activite_json(request, pk):
    """Retourne le détail d'une activité en JSON. Vérifie la visibilité."""
    act = get_object_or_404(
        Activite.objects.select_related('structure', 'orientation', 'annee'), pk=pk
    )
    if not request.user.peut_voir_activite(act):
        return JsonResponse({'error': 'Accès interdit'}, status=403)

    taux = ParametreGlobal.get_taux_dollar()
    return JsonResponse({
        'id': act.pk,
        'code': act.code,
        'libelle': act.libelle,
        'annee': act.annee.annee,
        'orientation': act.orientation.libelle_court,
        'orientation_long': str(act.orientation),
        'categorie': act.get_categorie_cout_display_full(),
        'structure': act.structure.nom,
        'niveau_responsabilite': act.niveau_responsabilite,
        'niveau_execution': act.niveau_execution,
        'cout_gnf': act.cout_gnf,
        'cout_usd': float(act.cout_usd),
        'taux_dollar': taux,
        'statut_financement': act.statut_financement,
        'type_source': act.get_type_source_display(),
        'partenaires': act.partenaires,
        'mois': act.mois_liste,
        'mois_raw': act.mois_execution,
        'cible': act.get_cible_display(),
        'commentaires': act.commentaires,
        'peut_modifier': request.user.peut_modifier_activite(act),
    })


# ── Page Sous-Réserve ─────────────────────────────────────────────────────────
@login_required
def vue_sous_reserve(request):
    """
    Activités dont le financement n'est pas encore acquis.
    Filtré par structure pour les SERVICE.
    """
    annee_id = request.GET.get('annee') or request.session.get('annee_selectionnee_id')
    annee = AnneePAO.objects.filter(pk=annee_id).first() if annee_id else None
    if not annee:
        annee = AnneePAO.objects.filter(statut=AnneePAO.STATUT_EN_COURS).first()

    qs_base = Activite.objects.filter(
        annee=annee,
        statut_financement__in=['A Confirmer', 'A Rechercher']
    ) if annee else Activite.objects.none()

    qs = request.user.filtrer_activites(
        qs_base.select_related('structure', 'orientation', 'annee')
    )

    stats = qs.aggregate(
        nb=Count('id'),
        total=Sum('cout_gnf'),
        confirmer=Sum('cout_gnf', filter=Q(statut_financement='A Confirmer')),
        rechercher=Sum('cout_gnf', filter=Q(statut_financement='A Rechercher')),
    )

    return render(request, 'planification/sous_reserve.html', {
        'annee': annee,
        'activites': qs,
        'stats': stats,
    })


# ── Export CSV ────────────────────────────────────────────────────────────────
@login_required
def export_csv(request):
    """Exporte les activités visibles en CSV."""
    annee_id = request.GET.get('annee') or request.session.get('annee_selectionnee_id')
    annee = AnneePAO.objects.filter(pk=annee_id).first() if annee_id else None

    qs = request.user.filtrer_activites(
        Activite.objects.filter(annee=annee).select_related('structure', 'orientation', 'annee')
        if annee else Activite.objects.none()
    )

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = (
        f'attachment; filename="PAO_{annee.annee if annee else "export"}.csv"'
    )

    writer = csv.writer(response, delimiter=';')
    writer.writerow([
        'Code', 'Libellé', 'Orientation', 'Catégorie', 'Structure',
        'Niveau Resp.', 'Niveau Exec.', 'Coût GNF', 'Coût USD',
        'Statut Financement', 'Type Source', 'Partenaires',
        'Mois Exécution', 'Cible', 'Commentaires'
    ])
    for a in qs:
        writer.writerow([
            a.code, a.libelle, a.orientation.libelle_court,
            a.get_categorie_cout_display_full(), a.structure.nom,
            a.niveau_responsabilite, a.niveau_execution,
            a.cout_gnf, a.cout_usd, a.statut_financement,
            a.get_type_source_display(), a.partenaires,
            ','.join(a.mois_liste), a.get_cible_display(), a.commentaires
        ])

    return response


# ── Créer une nouvelle année PAO ──────────────────────────────────────────────
@login_required
def creer_annee_pao(request):
    """Wizard de création d'une nouvelle année PAO (ADMIN uniquement)."""
    if not request.user.est_admin:
        messages.error(request, "Droits insuffisants.")
        return redirect('dashboard')

    if request.method == 'POST':
        form = AnneePAOForm(request.POST)
        if form.is_valid():
            annee = form.save(commit=False)
            annee.cree_par = request.user
            annee.save()
            source_id = request.POST.get('copier_depuis')
            if source_id:
                _copier_activites(source_id, annee, request.user)
            JournalAudit.enregistrer(
                request, 'CRÉATION', f'Année PAO {annee.annee}', f"Nouveau PAO {annee.annee}"
            )
            messages.success(request, f"PAO {annee.annee} créé avec succès.")
            request.session['annee_selectionnee_id'] = annee.pk
            return redirect('liste_activites')
    else:
        form = AnneePAOForm()

    return render(request, 'planification/form_annee.html', {
        'form': form,
        'annees_existantes': AnneePAO.objects.order_by('-annee'),
    })


# ── Helpers ───────────────────────────────────────────────────────────────────
def _build_mois(post_data):
    """Construit la chaîne binaire mois_execution depuis les checkboxes POST."""
    return ''.join('1' if post_data.get(f'mois_{i}') else '0' for i in range(1, 13))


def _copier_activites(source_annee_id, nouvelle_annee, user):
    """Copie toutes les activités d'une année source vers la nouvelle année."""
    from django.utils import timezone
    try:
        source = AnneePAO.objects.get(pk=source_annee_id)
        for act in source.activites.all():
            act.pk = None
            act._state.adding = True
            act.annee = nouvelle_annee
            act.cree_par = user
            act.date_creation = timezone.now()
            if not Activite.objects.filter(annee=nouvelle_annee, code=act.code).exists():
                act.save()
    except AnneePAO.DoesNotExist:
        pass
