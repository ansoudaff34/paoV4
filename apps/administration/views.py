"""
apps/administration/views.py
=============================
Vues d'administration :
  - Gestion des utilisateurs
  - Journal d'audit
  - CRUD des référentiels dynamiques (v2)
  - Gestion du taux dollar (v2)
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import ProtectedError
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from apps.core.models import (
    Utilisateur, Structure, OrientationStrategique,
    Cible, NiveauExecutable, TypeSource, ParametreGlobal
)
from apps.administration.models import JournalAudit
from apps.administration.forms import (
    UtilisateurForm, StructureForm, OrientationForm,
    CibleForm, NiveauExecutableForm, TypeSourceForm, ParametreGlobalForm
)


# ─────────────────────────────────────────────────────────────────────────────
# Décorateur utilitaire : réserve la vue aux administrateurs
# ─────────────────────────────────────────────────────────────────────────────
def admin_required(view_func):
    """Décorateur : redirige si l'utilisateur n'est pas admin."""
    from functools import wraps

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.est_admin:
            messages.error(request, "Accès réservé aux administrateurs.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)

    return wrapper


# ── Gestion utilisateurs ──────────────────────────────────────────────────────
@login_required
def liste_utilisateurs(request):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('dashboard')

    users = Utilisateur.objects.select_related('structure').order_by('nom_complet')
    return render(request, 'administration/utilisateurs.html', {'users': users})


@login_required
def creer_utilisateur(request):
    if not request.user.est_admin:
        return redirect('dashboard')

    if request.method == 'POST':
        form = UtilisateurForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            JournalAudit.enregistrer(
                request, 'CRÉATION', f'Utilisateur {user.login}',
                f"Création de {user.nom_complet}"
            )
            messages.success(request, f"Utilisateur {user.login} créé.")
            return redirect('liste_utilisateurs')
    else:
        form = UtilisateurForm()

    return render(request, 'administration/form_utilisateur.html', {
        'form': form, 'titre': 'Nouvel Utilisateur'
    })


@login_required
def modifier_utilisateur(request, pk):
    if not request.user.est_admin:
        return redirect('dashboard')

    user = get_object_or_404(Utilisateur, pk=pk)
    if request.method == 'POST':
        form = UtilisateurForm(request.POST, instance=user)
        if form.is_valid():
            u = form.save(commit=False)
            pwd = form.cleaned_data.get('password')
            if pwd:
                u.set_password(pwd)
            u.save()
            JournalAudit.enregistrer(
                request, 'MODIFICATION', f'Utilisateur {user.login}', ''
            )
            messages.success(request, "Utilisateur mis à jour.")
            return redirect('liste_utilisateurs')
    else:
        form = UtilisateurForm(instance=user)

    return render(request, 'administration/form_utilisateur.html', {
        'form': form, 'titre': f'Modifier — {user.login}'
    })


# ── Journal d'audit ───────────────────────────────────────────────────────────
@login_required
def journal_audit(request):
    if not request.user.est_admin:
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect('dashboard')

    qs = JournalAudit.objects.select_related('utilisateur').order_by('-horodatage')
    action_f = request.GET.get('action', '')
    if action_f:
        qs = qs.filter(action__icontains=action_f)

    paginator = Paginator(qs, 50)
    page_obj = paginator.get_page(request.GET.get('page', 1))
    actions_distinctes = JournalAudit.objects.values_list('action', flat=True).distinct()

    return render(request, 'administration/audit.html', {
        'page_obj': page_obj,
        'actions': actions_distinctes,
        'action_filtre': action_f,
    })


# ─────────────────────────────────────────────────────────────────────────────
# TAUX DOLLAR
# ─────────────────────────────────────────────────────────────────────────────
@login_required
@admin_required
def gestion_parametres(request):
    """
    Page de gestion des paramètres système.
    Affiche et permet de modifier le taux dollar et les autres paramètres.
    """
    taux_actuel = ParametreGlobal.get_taux_dollar()

    if request.method == 'POST':
        form = ParametreGlobalForm(request.POST, taux_actuel=taux_actuel)
        if form.is_valid():
            nouveau_taux = form.cleaned_data['taux_dollar']
            ParametreGlobal.set(
                cle=ParametreGlobal.CLE_TAUX_DOLLAR,
                valeur=nouveau_taux,
                description='Taux de change GNF/USD',
                user=request.user,
            )
            JournalAudit.enregistrer(
                request, 'MODIFICATION', 'Paramètre taux_dollar',
                f"Nouveau taux : {nouveau_taux} GNF/USD"
            )
            messages.success(
                request,
                f"Taux dollar mis à jour : 1 USD = {nouveau_taux:,.0f} GNF. "
                f"Les conversions seront recalculées automatiquement."
            )
            return redirect('gestion_parametres')
    else:
        form = ParametreGlobalForm(taux_actuel=taux_actuel)

    # Récupérer tous les paramètres en base pour affichage
    all_params = ParametreGlobal.objects.all()

    return render(request, 'administration/parametres.html', {
        'form': form,
        'taux_actuel': taux_actuel,
        'all_params': all_params,
    })


# ─────────────────────────────────────────────────────────────────────────────
# CRUD ORIENTATIONS STRATÉGIQUES
# ─────────────────────────────────────────────────────────────────────────────
@login_required
@admin_required
def liste_orientations(request):
    orientations = OrientationStrategique.objects.all()
    return render(request, 'administration/referentiels/orientations.html', {
        'orientations': orientations,
        'titre': 'Orientations Stratégiques',
    })


@login_required
@admin_required
def creer_orientation(request):
    if request.method == 'POST':
        form = OrientationForm(request.POST)
        if form.is_valid():
            obj = form.save()
            JournalAudit.enregistrer(request, 'CRÉATION', f'Orientation {obj.code}', '')
            messages.success(request, f"Orientation {obj.code} créée.")
            return redirect('liste_orientations')
    else:
        form = OrientationForm()
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': 'Nouvelle Orientation', 'back_url': 'liste_orientations'
    })


@login_required
@admin_required
def modifier_orientation(request, pk):
    obj = get_object_or_404(OrientationStrategique, pk=pk)
    if request.method == 'POST':
        form = OrientationForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            JournalAudit.enregistrer(request, 'MODIFICATION', f'Orientation {obj.code}', '')
            messages.success(request, "Orientation mise à jour.")
            return redirect('liste_orientations')
    else:
        form = OrientationForm(instance=obj)
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': f'Modifier — {obj.code}', 'back_url': 'liste_orientations'
    })


@login_required
@admin_required
@require_POST
def supprimer_orientation(request, pk):
    obj = get_object_or_404(OrientationStrategique, pk=pk)
    if not obj.peut_etre_supprimee:
        messages.error(request, f"Impossible : {obj.code} est utilisée par des activités.")
        return redirect('liste_orientations')
    code = obj.code
    obj.delete()
    JournalAudit.enregistrer(request, 'SUPPRESSION', f'Orientation {code}', '')
    messages.success(request, f"Orientation {code} supprimée.")
    return redirect('liste_orientations')


# ─────────────────────────────────────────────────────────────────────────────
# CRUD STRUCTURES
# ─────────────────────────────────────────────────────────────────────────────
@login_required
@admin_required
def liste_structures_admin(request):
    structures = Structure.objects.order_by('niveau', 'nom')
    return render(request, 'administration/referentiels/structures.html', {
        'structures': structures,
        'titre': 'Structures',
    })


@login_required
@admin_required
def creer_structure(request):
    if request.method == 'POST':
        form = StructureForm(request.POST)
        if form.is_valid():
            obj = form.save()
            JournalAudit.enregistrer(request, 'CRÉATION', f'Structure {obj.nom}', '')
            messages.success(request, f"Structure {obj.nom} créée.")
            return redirect('liste_structures_admin')
    else:
        form = StructureForm()
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': 'Nouvelle Structure', 'back_url': 'liste_structures_admin'
    })


@login_required
@admin_required
def modifier_structure(request, pk):
    obj = get_object_or_404(Structure, pk=pk)
    if request.method == 'POST':
        form = StructureForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            JournalAudit.enregistrer(request, 'MODIFICATION', f'Structure {obj.nom}', '')
            messages.success(request, "Structure mise à jour.")
            return redirect('liste_structures_admin')
    else:
        form = StructureForm(instance=obj)
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': f'Modifier — {obj.nom}', 'back_url': 'liste_structures_admin'
    })


@login_required
@admin_required
@require_POST
def supprimer_structure(request, pk):
    obj = get_object_or_404(Structure, pk=pk)
    if not obj.peut_etre_supprimee:
        nb_act = obj.activites.count()
        nb_usr = obj.utilisateur_set.count()
        messages.error(
            request,
            f"Impossible de supprimer '{obj}' : "
            f"{nb_act} activité(s) et {nb_usr} utilisateur(s) y sont rattachés."
        )
        return redirect('liste_structures_admin')
    nom = str(obj)
    obj.delete()
    JournalAudit.enregistrer(request, 'SUPPRESSION', f'Structure {nom}', '')
    messages.success(request, f"Structure '{nom}' supprimée.")
    return redirect('liste_structures_admin')


# ─────────────────────────────────────────────────────────────────────────────
# CRUD CIBLES
# ─────────────────────────────────────────────────────────────────────────────
@login_required
@admin_required
def liste_cibles(request):
    cibles = Cible.objects.all()
    return render(request, 'administration/referentiels/cibles.html', {
        'items': cibles, 'titre': 'Cibles'
    })


@login_required
@admin_required
def creer_cible(request):
    if request.method == 'POST':
        form = CibleForm(request.POST)
        if form.is_valid():
            obj = form.save()
            JournalAudit.enregistrer(request, 'CRÉATION', f'Cible {obj.code}', '')
            messages.success(request, f"Cible '{obj.libelle}' créée.")
            return redirect('liste_cibles')
    else:
        form = CibleForm()
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': 'Nouvelle Cible', 'back_url': 'liste_cibles'
    })


@login_required
@admin_required
def modifier_cible(request, pk):
    obj = get_object_or_404(Cible, pk=pk)
    if request.method == 'POST':
        form = CibleForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Cible mise à jour.")
            return redirect('liste_cibles')
    else:
        form = CibleForm(instance=obj)
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': f'Modifier — {obj.libelle}', 'back_url': 'liste_cibles'
    })


@login_required
@admin_required
@require_POST
def supprimer_cible(request, pk):
    obj = get_object_or_404(Cible, pk=pk)
    if not obj.peut_etre_supprimee:
        messages.error(request, f"Impossible : la cible '{obj.libelle}' est utilisée par des activités.")
        return redirect('liste_cibles')
    libelle = obj.libelle
    obj.delete()
    messages.success(request, f"Cible '{libelle}' supprimée.")
    return redirect('liste_cibles')


# ─────────────────────────────────────────────────────────────────────────────
# CRUD NIVEAUX
# ─────────────────────────────────────────────────────────────────────────────
@login_required
@admin_required
def liste_niveaux(request):
    niveaux = NiveauExecutable.objects.all()
    return render(request, 'administration/referentiels/niveaux.html', {
        'items': niveaux, 'titre': 'Niveaux'
    })


@login_required
@admin_required
def creer_niveau(request):
    if request.method == 'POST':
        form = NiveauExecutableForm(request.POST)
        if form.is_valid():
            obj = form.save()
            JournalAudit.enregistrer(request, 'CRÉATION', f'Niveau {obj.code}', '')
            messages.success(request, f"Niveau '{obj.libelle}' créé.")
            return redirect('liste_niveaux')
    else:
        form = NiveauExecutableForm()
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': 'Nouveau Niveau', 'back_url': 'liste_niveaux'
    })


@login_required
@admin_required
def modifier_niveau(request, pk):
    obj = get_object_or_404(NiveauExecutable, pk=pk)
    if request.method == 'POST':
        form = NiveauExecutableForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Niveau mis à jour.")
            return redirect('liste_niveaux')
    else:
        form = NiveauExecutableForm(instance=obj)
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': f'Modifier — {obj.libelle}', 'back_url': 'liste_niveaux'
    })


@login_required
@admin_required
@require_POST
def supprimer_niveau(request, pk):
    obj = get_object_or_404(NiveauExecutable, pk=pk)
    if not obj.peut_etre_supprime:
        messages.error(
            request,
            f"Impossible : le niveau '{obj.libelle}' est utilisé par des activités."
        )
        return redirect('liste_niveaux')
    libelle = obj.libelle
    obj.delete()
    messages.success(request, f"Niveau '{libelle}' supprimé.")
    return redirect('liste_niveaux')


# ─────────────────────────────────────────────────────────────────────────────
# CRUD TYPES DE SOURCE
# ─────────────────────────────────────────────────────────────────────────────
@login_required
@admin_required
def liste_types_source(request):
    types = TypeSource.objects.all()
    return render(request, 'administration/referentiels/types_source.html', {
        'items': types, 'titre': 'Types de Sources'
    })


@login_required
@admin_required
def creer_type_source(request):
    if request.method == 'POST':
        form = TypeSourceForm(request.POST)
        if form.is_valid():
            obj = form.save()
            JournalAudit.enregistrer(request, 'CRÉATION', f'TypeSource {obj.code}', '')
            messages.success(request, f"Type source '{obj.libelle}' créé.")
            return redirect('liste_types_source')
    else:
        form = TypeSourceForm()
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': 'Nouveau Type de Source', 'back_url': 'liste_types_source'
    })


@login_required
@admin_required
def modifier_type_source(request, pk):
    obj = get_object_or_404(TypeSource, pk=pk)
    if request.method == 'POST':
        form = TypeSourceForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Type source mis à jour.")
            return redirect('liste_types_source')
    else:
        form = TypeSourceForm(instance=obj)
    return render(request, 'administration/referentiels/form_referentiel.html', {
        'form': form, 'titre': f'Modifier — {obj.libelle}', 'back_url': 'liste_types_source'
    })


@login_required
@admin_required
@require_POST
def supprimer_type_source(request, pk):
    obj = get_object_or_404(TypeSource, pk=pk)
    if not obj.peut_etre_supprime:
        messages.error(
            request,
            f"Impossible : le type source '{obj.libelle}' est utilisé par des activités."
        )
        return redirect('liste_types_source')
    libelle = obj.libelle
    obj.delete()
    messages.success(request, f"Type source '{libelle}' supprimé.")
    return redirect('liste_types_source')
