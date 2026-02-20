"""
Paramètres Django — PAO Multi-Annuel MSHP Guinée
================================================
Configuration principale (développement avec SQLite).
Pour la production, utilisez settings_prod.py ou des variables d'environnement.
"""

import os
import logging.handlers
from pathlib import Path

# ── Répertoire racine ──────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent

# ── Sécurité ──────────────────────────────────────────────────────────────────
# ATTENTION : en production, définir SECRET_KEY via variable d'environnement
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-dev-key-changer-en-production-!!!'
)

# En production : DEBUG=False impérativement
DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'

ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost 127.0.0.1').split()

# ── Applications installées ───────────────────────────────────────────────────
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',  # Filtres : intword, intcomma, naturaltime
]

THIRD_PARTY_APPS = [
    # Ajouter ici : rest_framework, crispy_forms, etc.
]

LOCAL_APPS = [
    'apps.core',            # Authentification, utilisateurs, structures
    'apps.planification',   # Années PAO, activités planifiées
    'apps.evaluation',      # Bilans, réalisations, évaluations
    'apps.administration',  # Journal d'audit, paramètres système
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ── Middleware ────────────────────────────────────────────────────────────────
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',  # i18n
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'apps.administration.middleware.AuditMiddleware',  # Journal d'audit custom
]

ROOT_URLCONF = 'pao_mshp.urls'

# ── Templates ─────────────────────────────────────────────────────────────────
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.core.context_processors.app_context',  # Contexte global
            ],
        },
    },
]

WSGI_APPLICATION = 'pao_mshp.wsgi.application'

# ── Base de données ───────────────────────────────────────────────────────────
# SQLite par défaut (développement).
# Pour PostgreSQL en production, définir DATABASE_URL.
DATABASES = {
    'default': {
        'ENGINE': os.environ.get('DB_ENGINE', 'django.db.backends.sqlite3'),
        'NAME': os.environ.get('DB_NAME', str(BASE_DIR / 'db.sqlite3')),
        'USER': os.environ.get('DB_USER', ''),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': os.environ.get('DB_HOST', ''),
        'PORT': os.environ.get('DB_PORT', ''),
    }
}

# ── Validation des mots de passe ──────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ── Modèle utilisateur personnalisé ──────────────────────────────────────────
AUTH_USER_MODEL = 'core.Utilisateur'

# ── Authentification ──────────────────────────────────────────────────────────
LOGIN_URL = '/connexion/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/connexion/'

# ── Internationalisation ──────────────────────────────────────────────────────
LANGUAGE_CODE = 'fr'
TIME_ZONE = 'Africa/Conakry'
USE_I18N = True
USE_TZ = True

# ── Fichiers statiques ────────────────────────────────────────────────────────
STATIC_URL = '/static/'
# Inclure le dossier static seulement s'il existe (évite le warning W004)
_static_dir = BASE_DIR / 'static'
STATICFILES_DIRS = [_static_dir] if _static_dir.exists() else []
STATIC_ROOT = BASE_DIR / 'staticfiles'  # Pour collectstatic en production

# ── Fichiers media (uploads) ──────────────────────────────────────────────────
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ── Clé primaire par défaut ───────────────────────────────────────────────────
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ── Sessions ──────────────────────────────────────────────────────────────────
SESSION_COOKIE_AGE = 28800  # 8 heures
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# ── Messages ──────────────────────────────────────────────────────────────────
MESSAGE_STORAGE = 'django.contrib.messages.storage.session.SessionStorage'

# ── Logging ───────────────────────────────────────────────────────────────────
_LOG_FILE = BASE_DIR / 'logs' / 'pao_mshp.log'
_log_handlers = ['console', 'file'] if _LOG_FILE.parent.exists() else ['console']

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': str(_LOG_FILE),
            'maxBytes': 5 * 1024 * 1024,  # 5 Mo
            'backupCount': 3,
            'formatter': 'verbose',
            'delay': True,  # N'ouvre le fichier qu'au premier log
        },
    },
    'root': {
        'handlers': _log_handlers,
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': _log_handlers,
            'level': 'INFO',
            'propagate': False,
        },
        'apps': {
            'handlers': _log_handlers,
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}
