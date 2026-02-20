# PAO Multi-Annuel MSHP — Documentation Complète

**Ministère de la Santé et de l'Hygiène Publique — République de Guinée**  
Système de Gestion des Plans Opérationnels Annuels — Django 4.2

---

## Table des matières

1. [Architecture du projet](#architecture)
2. [Documentation d'installation](#installation)
3. [Documentation d'utilisation](#utilisation)
4. [Préparation à la production](#production)

---

## 1. Architecture du projet {#architecture}

### Structure des dossiers

```
pao_mshp/
├── manage.py                     # Point d'entrée Django CLI
├── requirements.txt              # Dépendances Python
├── .env.example                  # Template variables d'environnement
│
├── pao_mshp/                     # Configuration principale Django
│   ├── settings.py               # Paramètres (SQLite par défaut)
│   ├── urls.py                   # Routeur URL principal
│   └── wsgi.py                   # Point d'entrée WSGI (production)
│
├── apps/                         # Applications métier
│   ├── core/                     # Authentification & référentiels
│   │   ├── models.py             # Utilisateur, Structure, OrientationStrategique
│   │   ├── views.py              # Dashboard, Overview, Structures
│   │   ├── urls.py               # Routes core
│   │   ├── context_processors.py # Contexte global (années PAO)
│   │   ├── admin.py              # Enregistrement admin Django
│   │   └── management/commands/
│   │       └── init_data.py      # Commande d'initialisation données
│   │
│   ├── planification/            # Gestion des activités PAO
│   │   ├── models.py             # AnneePAO, Activite
│   │   ├── views.py              # CRUD activités, export CSV
│   │   ├── forms.py              # ActiviteForm, AnneePAOForm
│   │   ├── urls.py               # Routes planification
│   │   └── admin.py
│   │
│   ├── evaluation/               # Bilans et réalisations
│   │   ├── models.py             # BilanAnnuel, RealActivite
│   │   ├── views.py              # Saisie réalisations, bilan synthèse
│   │   ├── forms.py              # RealActiviteForm
│   │   ├── urls.py               # Routes évaluation
│   │   └── admin.py
│   │
│   └── administration/           # Utilisateurs & audit
│       ├── models.py             # JournalAudit
│       ├── middleware.py         # Middleware d'audit
│       ├── views.py              # Gestion utilisateurs, journal
│       ├── forms.py              # UtilisateurForm
│       ├── urls.py               # Routes administration
│       └── admin.py
│
├── templates/                    # Templates HTML
│   ├── base.html                 # Layout commun (sidebar + topbar)
│   ├── registration/
│   │   └── connexion.html        # Page de login
│   ├── core/
│   │   ├── dashboard.html        # Tableau de bord principal
│   │   ├── overview.html         # Vue multi-annuelle
│   │   └── structures.html       # Référentiel structures
│   ├── planification/
│   │   ├── liste_activites.html  # Table paginée des activités
│   │   ├── form_activite.html    # Formulaire création/modification
│   │   ├── sous_reserve.html     # Activités gap financement
│   │   └── form_annee.html       # Création nouveau PAO
│   ├── evaluation/
│   │   ├── liste_evaluation.html # Saisie des réalisations
│   │   └── bilan_annuel.html     # Synthèse et graphiques bilan
│   └── administration/
│       ├── utilisateurs.html     # Gestion comptes
│       ├── form_utilisateur.html # Formulaire utilisateur
│       └── audit.html            # Journal d'audit
│
└── static/                       # Fichiers statiques (CSS, JS, images)
```

### Modèle de données

```
OrientationStrategique (4 enregistrements)
    ↑
    Activite ── AnneePAO
    ↑            ↑
    Structure    BilanAnnuel (OneToOne)
    
RealActivite ──→ Activite (OneToOne)

Utilisateur ──→ Structure
JournalAudit ──→ Utilisateur
```

---

## 2. Documentation d'installation {#installation}

### Prérequis

- **Python 3.10+** (recommandé Python 3.11 ou 3.12)
- **pip** (gestionnaire de paquets Python)
- **Git** (optionnel, pour cloner le dépôt)

---

### Étape 1 — Installer Python

#### Windows
1. Télécharger Python depuis https://www.python.org/downloads/
2. Lors de l'installation, cocher **"Add Python to PATH"**
3. Vérifier : ouvrir un terminal (`cmd` ou PowerShell) et taper :
   ```bash
   python --version
   # Résultat attendu : Python 3.11.x
   ```

#### Linux / macOS
```bash
# Ubuntu/Debian
sudo apt update && sudo apt install python3 python3-pip python3-venv

# macOS (avec Homebrew)
brew install python

# Vérification
python3 --version
```

---

### Étape 2 — Obtenir le code source

```bash
# Option A : décompresser l'archive reçue
unzip pao_mshp_django.zip
cd pao_mshp

# Option B : cloner depuis un dépôt Git
git clone https://github.com/mshp-guinee/pao-multiannuel.git
cd pao-multiannuel
```

---

### Étape 3 — Créer l'environnement virtuel

L'environnement virtuel isole les dépendances du projet du reste de votre système Python.

```bash
# Créer l'environnement virtuel
python -m venv venv          # Windows
python3 -m venv venv         # Linux/macOS

# Activer l'environnement virtuel
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
# Windows (cmd)
venv\Scripts\activate.bat
# Linux/macOS
source venv/bin/activate

# Vérification : vous devez voir (venv) au début du prompt
(venv) $
```

---

### Étape 4 — Installer les dépendances

```bash
pip install -r requirements.txt
```

Ce qui sera installé :
- `Django 4.2` — Framework web
- `python-decouple` — Gestion des variables d'environnement
- `Pillow` — Traitement d'images
- `whitenoise` — Serveur de fichiers statiques

---

### Étape 5 — Configurer l'environnement

Pour le développement, les paramètres par défaut fonctionnent sans configuration supplémentaire.

Pour une configuration personnalisée (optionnel) :
```bash
# Copier le template
cp .env.example .env

# Éditer .env avec votre éditeur préféré
# (les valeurs par défaut sont suffisantes pour le développement)
```

---

### Étape 6 — Créer la base de données et appliquer les migrations

```bash
# Créer les tables dans la base de données SQLite
python manage.py makemigrations
python manage.py migrate
```

Résultat attendu :
```
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, core, planification, evaluation, administration, sessions
Running migrations:
  Applying core.0001_initial... OK
  Applying planification.0001_initial... OK
  Applying evaluation.0001_initial... OK
  Applying administration.0001_initial... OK
  ...
```

---

### Étape 7 — Charger les données initiales

```bash
python manage.py init_data
```

Résultat attendu :
```
📦 Initialisation des données...
  ✔ Orientations : 4
  ✔ Structures : 51
  ✔ Utilisateurs : 3
  ✔ Années PAO : 4
  ✔ Activités PAO 2026 : 20 créées
  ✔ Bilan 2025 chargé
✅ OK — Connexion : admin/mshp2026 · direction/dir2026 · lecture/readonly
```

> **Note :** Pour réinitialiser toutes les données : `python manage.py init_data --reset`

---

### Étape 8 — Démarrer le serveur de développement

```bash
python manage.py runserver
```

Résultat attendu :
```
Watching for file changes with StatReloader
Performing system checks...

System check identified no issues (0 silenced).
Django version 4.2.11, using settings 'pao_mshp.settings'
Starting development server at http://127.0.0.1:8000/
Quit the server with CTRL-BREAK.
```

---

### Étape 9 — Vérifier le fonctionnement

1. Ouvrir votre navigateur à l'adresse : **http://127.0.0.1:8000/**
2. Vous devriez voir la page de connexion
3. Se connecter avec : **admin / mshp2026**
4. Le tableau de bord s'affiche avec les données PAO 2026

#### Vérification rapide des fonctionnalités

| URL | Description |
|-----|-------------|
| http://127.0.0.1:8000/ | Tableau de bord |
| http://127.0.0.1:8000/planification/ | Liste des activités |
| http://127.0.0.1:8000/evaluation/ | Saisie réalisations |
| http://127.0.0.1:8000/evaluation/bilan/ | Bilan annuel |
| http://127.0.0.1:8000/administration/utilisateurs/ | Gestion utilisateurs |
| http://127.0.0.1:8000/django-admin/ | Admin Django avancé |

---

## 3. Documentation d'utilisation {#utilisation}

### Comptes utilisateurs et rôles

| Login | Mot de passe | Rôle | Capacités |
|-------|-------------|------|-----------|
| `admin` | `mshp2026` | Administrateur | Accès complet : CRUD activités, gestion utilisateurs, audit |
| `direction` | `dir2026` | Direction | Lecture + saisie d'évaluations (pas de création/suppression) |
| `lecture` | `readonly` | Lecture seule | Consultation uniquement, aucune modification |

---

### Navigation — Sidebar

La barre latérale gauche est toujours visible et contient :

1. **Sélecteur d'année PAO** (en haut) : cliquer sur une année pour basculer entre les PAO 2023, 2024, 2025, 2026. Les onglets dorés indiquent l'année active.

2. **Tableau de bord** : KPIs de l'année sélectionnée + graphiques

3. **Vue d'ensemble** : Comparaison multi-annuelle, timeline, évolution des taux

4. **Activités PAO** : Liste et gestion des activités planifiées

5. **Sous Réserve** : Activités dont le financement est à confirmer ou rechercher

6. **Saisir Réalisations** : Saisie des bilans d'évaluation par activité

7. **Bilan Annuel** : Synthèse graphique et tabulaire de l'évaluation

8. **Structures** : Référentiel des 51+ structures sanitaires et administratives

9. **Utilisateurs / Audit / Nouveau PAO** : Administration (ADMIN uniquement)

---

### Module 1 — Tableau de bord

**Accès :** Menu > Tableau de bord

Affiche pour l'année sélectionnée :
- **4 KPIs** : Total activités, Budget total, Financement acquis, Gap de financement
- **Bandeau contextuel** : Statut de l'année (En cours / Clôturé / À venir) avec taux de réalisation si disponible
- **Graphique orientations** : Répartition budgétaire par OS-1, OS-2, OS-3, OS-4
- **Graphique statut financement** : Donut Acquis/À Confirmer/À Rechercher
- **Top 10 structures** : Classement des structures par budget alloué
- **Bilan physique** : Si des réalisations sont saisies, graphique + compteurs Réalisées/En cours/Non réalisées

---

### Module 2 — Vue d'ensemble Multi-Annuelle

**Accès :** Menu > Vue d'ensemble

Permet de comparer l'évolution du PAO sur toutes les années :
- **Timeline horizontale** : Chaque année affiche son taux de réalisation et une barre de progression
- **4 graphiques** :
  - Évolution du budget (barres)
  - Taux physique et budgétaire comparatifs (courbes)
  - Activités planifiées vs réalisées
  - Taux mobilisation et exécution
- **Tableau récapitulatif** : Une ligne par année avec tous les indicateurs clés

---

### Module 3 — Activités PAO (Planification)

**Accès :** Menu > Activités PAO

#### Consulter les activités
- La liste est paginée (15 activités par page)
- Cliquer sur 👁 pour voir le **détail complet** dans une modale (popup)
- Les **points de couleur** dans la colonne "Mois" indiquent les mois d'exécution (vert = actif)

#### Filtrer les activités
4 filtres combinables :
- **Recherche textuelle** : sur le code et le libellé
- **Orientation stratégique** : OS-1, OS-2, OS-3, OS-4
- **Structure** : filtrer par structure d'exécution
- **Statut financement** : Acquis / À Confirmer / À Rechercher

#### Créer une activité (ADMIN/SERVICE)
1. Cliquer sur **"+ Nouvelle activité"** en haut à droite
2. Remplir le formulaire :
   - **Code** : identifiant unique (ex: `ANSS_06`)
   - **Libellé** : description complète de l'activité
   - **Orientation** : choisir parmi OS-1 à OS-4
   - **Catégorie de coût** : parmi les 28 catégories C1–C28
   - **Structure** : structure d'exécution responsable
   - **Budget** : coût en GNF (et USD optionnel)
   - **Financement** : statut (Acquis/À Confirmer/À Rechercher) + source + partenaires
   - **Mois** : cocher les mois d'exécution prévus
3. Cliquer sur **"💾 Enregistrer"**

#### Modifier / Supprimer
- ✏️ **Modifier** : disponible pour ADMIN et SERVICE
- 🗑 **Supprimer** : ADMIN uniquement, avec confirmation

#### Exporter en CSV
Cliquer sur **"📥 Export CSV"** pour télécharger toutes les activités de l'année au format CSV (séparateur `;`, encodage UTF-8-BOM compatible Excel).

---

### Module 4 — Sous Réserve

**Accès :** Menu > Sous Réserve

Affiche uniquement les activités dont le financement n'est pas encore garanti :
- **3 KPIs** : Nombre total d'activités concernées, montant "À Confirmer", montant "À Rechercher"
- **Table** : Liste avec code, libellé, coût, statut, structure et partenaires potentiels

Utile pour les réunions de mobilisation des ressources et le suivi du gap de financement.

---

### Module 5 — Saisir les Réalisations (Évaluation)

**Accès :** Menu > Saisir Réalisations  
**Requis :** Rôle ADMIN, DIRECTION ou SERVICE

C'est la principale interface de saisie des bilans de revue trimestrielle/annuelle.

#### Saisir une réalisation
1. Dans la liste, cliquer sur **"+ Saisir"** ou **"✏️"** pour une activité
2. Une **modale s'ouvre** avec le formulaire :
   - **Bilan physique** : ✅ Réalisée / 🔄 En cours / ❌ Non réalisée
   - **Budget prévu** : pré-rempli avec le coût planifié (modifiable)
   - **Budget mobilisé** : montant effectivement mobilisé
   - **Budget exécuté** : montant réellement dépensé
   - Les **taux de mobilisation et d'exécution** sont calculés automatiquement
   - **Source de financement** : qui a financé (État, PTF, etc.)
   - **Observations** : commentaires libres
3. Cliquer **"💾 Enregistrer"** — la liste se met à jour automatiquement

#### Performances automatiques
Le système calcule automatiquement :
- **Taux de mobilisation** = Budget mobilisé / Budget prévu
- **Taux d'exécution** = Budget exécuté / Budget prévu
- **Performance** A/B/C/D : A (≥95%), B (75-94%), C (50-74%), D (<50%)

---

### Module 6 — Bilan Annuel

**Accès :** Menu > Bilan Annuel

Synthèse automatique calculée à partir des réalisations saisies :

- **4 KPIs** : Taux physique, Taux mobilisation, Taux exécution, Nb non réalisées
- **3 compteurs visuels** : Réalisées / En cours / Non réalisées avec codes couleur
- **Graphiques** : Bilan par orientation stratégique + par niveau d'exécution
- **Tables détaillées** : Par OS et par niveau, avec barres de progression et lettre de performance

---

### Module 7 — Référentiel Structures

**Accès :** Menu > Structures

Consulter les 51+ structures sanitaires et administratives avec filtres par niveau et type.

---

### Module 8 — Administration (ADMIN uniquement)

#### Gestion des utilisateurs
- Consulter, créer, modifier les comptes utilisateurs
- Attribuer les rôles et structures d'appartenance
- Activer/désactiver des comptes

#### Journal d'Audit
- Historique complet de toutes les actions (connexions, créations, modifications, suppressions)
- Filtrable par type d'action
- **Immuable** : impossible de modifier ou supprimer les entrées d'audit

#### Créer un nouveau PAO
- Renseigner l'année et le statut initial
- Option de **copie d'un PAO existant** : toutes les activités d'une année source sont dupliquées dans le nouveau PAO (gain de temps pour les années successives)

---

### Ajouter de nouvelles fonctionnalités

L'architecture Django facilite les évolutions. Exemples :

#### Ajouter un nouveau champ à Activite
1. Éditer `apps/planification/models.py` : ajouter le champ
2. Exécuter : `python manage.py makemigrations && python manage.py migrate`
3. Mettre à jour `forms.py` (ajouter le champ dans `fields`)
4. Mettre à jour le template `form_activite.html`

#### Ajouter une nouvelle page
1. Créer la vue dans `views.py` de l'app concernée
2. Ajouter l'URL dans `urls.py`
3. Créer le template HTML dans `templates/`
4. Ajouter le lien dans `templates/base.html` (sidebar)

#### Créer une nouvelle app Django
```bash
cd pao_mshp
python manage.py startapp mon_nouveau_module apps/mon_nouveau_module
# Puis l'enregistrer dans INSTALLED_APPS dans settings.py
```

#### Ajouter une API REST
1. Installer : `pip install djangorestframework`
2. Ajouter `'rest_framework'` dans `INSTALLED_APPS`
3. Créer des `serializers.py` et des `APIView` dans votre app
4. Brancher les URLs

---

## 4. Préparation à la production {#production}

### Variables d'environnement

En production, **ne jamais** coder les secrets en dur. Utiliser un fichier `.env` :

```bash
# .env (fichier à créer sur le serveur de production)
DJANGO_SECRET_KEY=une-cle-de-64-caracteres-aleatoires-generee
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=pao.mshp.gov.gn www.pao.mshp.gov.gn

DB_ENGINE=django.db.backends.postgresql
DB_NAME=pao_mshp_prod
DB_USER=pao_user
DB_PASSWORD=mot_de_passe_tres_securise_et_long
DB_HOST=localhost
DB_PORT=5432
```

Générer une clé secrète sécurisée :
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

---

### Migration SQLite → PostgreSQL

#### 1. Installer psycopg2
```bash
pip install psycopg2-binary
```

#### 2. Créer la base PostgreSQL
```sql
-- Sur le serveur PostgreSQL
CREATE USER pao_user WITH PASSWORD 'mot_de_passe_securise';
CREATE DATABASE pao_mshp_prod OWNER pao_user;
GRANT ALL PRIVILEGES ON DATABASE pao_mshp_prod TO pao_user;
```

#### 3. Mettre à jour .env
Modifier les variables `DB_*` dans le fichier `.env`.

#### 4. Migrer les données existantes (si SQLite en production temporaire)
```bash
# Exporter les données SQLite
python manage.py dumpdata --natural-foreign --natural-primary \
    --exclude auth.permission --exclude contenttypes \
    > backup_sqlite.json

# Configurer PostgreSQL dans .env, puis :
python manage.py migrate  # Créer les tables PostgreSQL
python manage.py loaddata backup_sqlite.json  # Importer les données
```

---

### Checklist de sécurité production

```python
# Dans settings.py, vérifier/activer en production :

DEBUG = False  # OBLIGATOIRE

# Headers de sécurité
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# HTTPS (si certificat SSL installé)
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# Collecte des fichiers statiques
STATIC_ROOT = '/var/www/pao_mshp/staticfiles'
```

Puis exécuter :
```bash
python manage.py collectstatic --no-input
```

---

### Déploiement recommandé (Ubuntu Server + Nginx + Gunicorn)

#### Architecture recommandée
```
Internet → Nginx (port 80/443) → Gunicorn (socket Unix) → Django
                    ↓
              Fichiers statiques (servis directement par Nginx)
```

#### Étapes de déploiement

**1. Installer Gunicorn**
```bash
pip install gunicorn
```

**2. Créer le service systemd** `/etc/systemd/system/pao_mshp.service`
```ini
[Unit]
Description=PAO MSHP Django Application
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/pao_mshp
ExecStart=/var/www/pao_mshp/venv/bin/gunicorn \
    --workers 3 \
    --bind unix:/run/pao_mshp.sock \
    pao_mshp.wsgi:application
Restart=on-failure
EnvironmentFile=/var/www/pao_mshp/.env

[Install]
WantedBy=multi-user.target
```

**3. Configuration Nginx** `/etc/nginx/sites-available/pao_mshp`
```nginx
server {
    listen 80;
    server_name pao.mshp.gov.gn;

    location = /favicon.ico { access_log off; log_not_found off; }
    
    location /static/ {
        root /var/www/pao_mshp;
    }
    
    location /media/ {
        root /var/www/pao_mshp;
    }

    location / {
        include proxy_params;
        proxy_pass http://unix:/run/pao_mshp.sock;
    }
}
```

**4. Activer et démarrer**
```bash
sudo systemctl enable pao_mshp
sudo systemctl start pao_mshp
sudo ln -s /etc/nginx/sites-available/pao_mshp /etc/nginx/sites-enabled
sudo systemctl restart nginx
```

**5. Certificat SSL (Let's Encrypt)**
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d pao.mshp.gov.gn
```

---

### Sauvegarde régulière

```bash
#!/bin/bash
# /etc/cron.daily/pao_mshp_backup
DATE=$(date +%Y%m%d_%H%M)
cd /var/www/pao_mshp
source venv/bin/activate

# Sauvegarde données
python manage.py dumpdata --natural-foreign --natural-primary \
    --exclude auth.permission --exclude contenttypes \
    > /backups/pao_mshp_$DATE.json

# Comprimer
gzip /backups/pao_mshp_$DATE.json

# Supprimer les sauvegardes de plus de 30 jours
find /backups -name "pao_mshp_*.json.gz" -mtime +30 -delete
```

---

### Mises à jour de l'application

```bash
cd /var/www/pao_mshp

# 1. Récupérer les nouvelles sources
git pull  # ou décompresser la nouvelle archive

# 2. Activer l'environnement virtuel
source venv/bin/activate

# 3. Installer les nouvelles dépendances si nécessaire
pip install -r requirements.txt

# 4. Appliquer les nouvelles migrations
python manage.py migrate

# 5. Mettre à jour les fichiers statiques
python manage.py collectstatic --no-input

# 6. Redémarrer l'application
sudo systemctl restart pao_mshp
```

---

## Résumé des commandes utiles

```bash
# Développement
python manage.py runserver          # Démarrer le serveur local
python manage.py init_data          # Charger les données initiales
python manage.py init_data --reset  # Réinitialiser + recharger
python manage.py makemigrations     # Créer les migrations
python manage.py migrate            # Appliquer les migrations
python manage.py createsuperuser    # Créer un super-utilisateur

# Maintenance
python manage.py dumpdata > backup.json    # Exporter les données
python manage.py loaddata backup.json     # Importer les données
python manage.py collectstatic            # Collecter les statiques
python manage.py check --deploy           # Vérifier la config production
python manage.py shell                    # Console Python interactive
```

---

*Documentation générée pour le projet PAO Multi-Annuel MSHP Guinée — Version 1.0 — Février 2026*
