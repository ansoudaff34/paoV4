"""
apps/core/views.py — Dashboard, Overview, Structures, Auth
"""

import json
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Sum, Q
from django.http import JsonResponse

from apps.core.models import Utilisateur, Structure, OrientationStrategique, ParametreGlobal
from apps.planification.models import AnneePAO, Activite
from apps.evaluation.models import BilanAnnuel, RealActivite
from apps.administration.models import JournalAudit


# ─── Connexion ────────────────────────────────────────────────────────────────
def vue_connexion(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        login_val = request.POST.get('login', '').strip()
        password  = request.POST.get('password', '').strip()
        user = authenticate(request, username=login_val, password=password)
        if user is not None and user.is_active:
            login(request, user)
            user.derniere_connexion_pao = timezone.now()
            user.save(update_fields=['derniere_connexion_pao'])
            JournalAudit.enregistrer(request, 'CONNEXION', 'Système',
                                     f"Connexion réussie de {user.login}")
            return redirect('dashboard')
        messages.error(request, "Identifiants incorrects. Veuillez réessayer.")
    return render(request, 'registration/connexion.html')


# ─── Déconnexion ──────────────────────────────────────────────────────────────
@login_required
def vue_deconnexion(request):
    JournalAudit.enregistrer(request, 'DÉCONNEXION', 'Système',
                             f"Déconnexion de {request.user.login}")
    logout(request)
    return redirect('connexion')


# ─── Dashboard ────────────────────────────────────────────────────────────────
@login_required
def dashboard(request):
    annees = AnneePAO.objects.order_by('annee')

    # Sélection de l'année active
    annee_id = request.GET.get('annee') or request.session.get('annee_selectionnee_id')
    annee_selectionnee = None

    if annee_id:
        try:
            annee_selectionnee = AnneePAO.objects.get(pk=annee_id)
            request.session['annee_selectionnee_id'] = annee_selectionnee.pk
        except AnneePAO.DoesNotExist:
            pass

    if not annee_selectionnee:
        annee_selectionnee = AnneePAO.objects.filter(statut=AnneePAO.STATUT_EN_COURS).first()
    if not annee_selectionnee and annees.exists():
        annee_selectionnee = annees.last()

    context = {'annees': annees, 'annee_selectionnee': annee_selectionnee}

    if annee_selectionnee:
        # Bilan (peut ne pas exister pour les années futures)
        try:
            bilan = annee_selectionnee.bilan_annuel
        except BilanAnnuel.DoesNotExist:
            bilan = None

        activites = request.user.filtrer_activites(Activite.objects.filter(annee=annee_selectionnee))
        total_activites = activites.count()
        budget_total  = int(activites.aggregate(s=Sum('cout_gnf'))['s'] or 0)
        budget_acquis = int(activites.filter(statut_financement='Acquis')
                            .aggregate(s=Sum('cout_gnf'))['s'] or 0)
        gap = budget_total - budget_acquis

        # Par orientation → JSON pour Chart.js
        by_orient_dict = {}
        for os_obj in OrientationStrategique.objects.all():
            qs = activites.filter(orientation=os_obj)
            by_orient_dict[os_obj.libelle_court] = {
                'count':   qs.count(),
                'budget':  int(qs.aggregate(s=Sum('cout_gnf'))['s'] or 0),
                'couleur': os_obj.couleur_hex,
            }

        # Top 10 structures
        top_structures = list(
            activites.values('structure__nom', 'structure__sigle')
            .annotate(total=Sum('cout_gnf'), nb=Count('id'))
            .order_by('-total')[:10]
        )
        for s in top_structures:
            s['total'] = int(s['total'] or 0)

        context.update({
            'total_activites': total_activites,
            'budget_total':    budget_total,
            'budget_acquis':   budget_acquis,
            'gap_financement': gap,
            'taux_financement': round(budget_acquis / budget_total * 100, 1)
                                if budget_total else 0,
            'by_orient_json': json.dumps(by_orient_dict),
            'top_structures': top_structures,
            'bilan': bilan,
            'taux_dollar': ParametreGlobal.get_taux_dollar(),
        })

    return render(request, 'core/dashboard.html', context)


# ─── Vue d'ensemble multi-annuelle ────────────────────────────────────────────
@login_required
def vue_overview(request):
    annees = AnneePAO.objects.order_by('annee')
    data_chart = []
    for a in annees:
        try:
            bilan = a.bilan_annuel
        except BilanAnnuel.DoesNotExist:
            bilan = None
        budget = int(Activite.objects.filter(annee=a)
                     .aggregate(s=Sum('cout_gnf'))['s'] or 0)
        data_chart.append({
            'annee':          a.annee,
            'statut':         a.statut,
            'total_activites': Activite.objects.filter(annee=a).count(),
            'budget_gnf':     budget,
            'taux_physique':  float(bilan.taux_physique * 100) if bilan else None,
            'taux_exec':      float(bilan.taux_execution * 100) if bilan else None,
        })
    return render(request, 'core/overview.html', {
        'annees': annees,
        'data_chart_json': json.dumps(data_chart),
    })


# ─── Référentiel Structures ───────────────────────────────────────────────────
@login_required
def vue_structures(request):
    niveau = request.GET.get('niveau', '')
    type_s = request.GET.get('type', '')
    q      = request.GET.get('q', '')

    structures = Structure.objects.filter(active=True)
    if niveau:
        structures = structures.filter(niveau=niveau)
    if type_s:
        structures = structures.filter(type_structure=type_s)
    if q:
        structures = structures.filter(Q(nom__icontains=q) | Q(sigle__icontains=q))

    stats_niveau = (Structure.objects.filter(active=True)
                    .values('niveau').annotate(count=Count('id')).order_by('niveau'))

    return render(request, 'core/structures.html', {
        'structures':       structures,
        'stats_niveau':     stats_niveau,
        'niveaux':          Structure.NIVEAUX,
        'types':            Structure.TYPES,
        'niveau_selectionne': niveau,
        'type_selectionne': type_s,
        'recherche':        q,
    })


# ─── API JSON dashboard ───────────────────────────────────────────────────────
@login_required
def api_dashboard_data(request, annee_id):
    try:
        annee = AnneePAO.objects.get(pk=annee_id)
    except AnneePAO.DoesNotExist:
        return JsonResponse({'error': 'Année non trouvée'}, status=404)

    activites = Activite.objects.filter(annee=annee)

    by_orient = []
    for os_obj in OrientationStrategique.objects.all():
        qs = activites.filter(orientation=os_obj)
        by_orient.append({
            'label':   os_obj.libelle_court,
            'count':   qs.count(),
            'budget':  int(qs.aggregate(s=Sum('cout_gnf'))['s'] or 0),
            'couleur': os_obj.couleur_hex,
        })

    by_sf = []
    for sf, label in Activite.STATUTS_FINANCEMENT:
        qs = activites.filter(statut_financement=sf)
        by_sf.append({
            'label':  label,
            'count':  qs.count(),
            'budget': int(qs.aggregate(s=Sum('cout_gnf'))['s'] or 0),
        })

    by_source = list(activites.values('type_source')
                     .annotate(count=Count('id')).order_by('-count'))

    return JsonResponse({'by_orient': by_orient, 'by_sf': by_sf, 'by_source': by_source})
