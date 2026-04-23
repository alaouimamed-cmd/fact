# 🇲🇦 Morocco Billing - Système de Facturation Conforme CGI/DGI

Application web complète de gestion de stock et facturation, conforme à la réglementation fiscale marocaine.

## 🎯 Fonctionnalités Principales

### ✅ Conformité Légale Marocaine
- Mentions obligatoires CGI (ICE, IF, RC, CNSS, Patente)
- Numérotation séquentielle immuable (sans trou)
- Calcul TVA automatique (20%, 10%, 7%, 0%)
- Archivage légal ≥ 10 ans avec audit trail
- PDF verrouillés non-modifiables

### 📦 Gestion des Stocks
- Produits multi-catégories avec codes-barres
- Mouvements tracés (entrées, sorties, ajustements)
- Alertes de seuil critique
- Historique complet ≥ 10 ans

### 💰 Facturation Complète
- Cycle: Devis → Bon de commande → Facture → Avoir
- Multi-devises (MAD par défaut)
- Conditions de paiement personnalisables
- Génération PDF automatique

### 👥 Multi-utilisateurs & RBAC
- Administrateur (accès complet)
- Gestionnaire de stock
- Comptable
- Vendeur/Caissier

### 📊 Tableau de Bord Décisionnel
- Ventes mensuelles
- État des stocks
- Impayés et échéances
- Top produits

## 🛠️ Stack Technique

| Couche | Technologie |
|--------|-------------|
| Backend | Django 5+ |
| Base de données | PostgreSQL (prod) / SQLite (dev) |
| Frontend | Templates Django + HTMX + Tailwind CSS |
| PDF | WeasyPrint |
| Auth | Sessions Django + RBAC |
| Déploiement | Docker + Gunicorn |

## 🚀 Installation Rapide

### Prérequis
```bash
- Python 3.10+
- PostgreSQL 14+ (production)
- Docker & docker-compose (optionnel)
```

### Développement Local
```bash
# Cloner le projet
cd /workspace/morocco_billing

# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt

# Copier les variables d'environnement
cp .env.example .env

# Appliquer les migrations
python manage.py migrate

# Créer un superutilisateur
python manage.py createsuperuser

# Lancer le serveur de développement
python manage.py runserver
```

### Avec Docker (Recommandé)
```bash
# Build et lancement
docker-compose up --build

# L'application est accessible sur http://localhost:8000
```

## 📁 Structure du Projet

```
morocco_billing/
├── apps/
│   ├── core/           # Modèles abstraits, middleware audit, validateurs
│   ├── users/          # Utilisateurs & RBAC
│   ├── stock/          # Gestion des stocks
│   ├── invoicing/      # Facturation (cœur métier)
│   ├── accounting/     # Comptabilité & paiements
│   └── dashboard/      # Tableau de bord
├── morocco_billing/    # Configuration Django
├── templates/          # Templates HTML
├── static/             # CSS, JS, images
└── tests/              # Tests pytest
```

## 🔐 Variables d'Environnement (.env)

```ini
# Django
DJANGO_SECRET_KEY=votre-cle-secrete-ici
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=votre-domaine.com

# Database (Production)
POSTGRES_DB=morocco_billing
POSTGRES_USER=postgres
POSTGRES_PASSWORD=votre-mot-de-passe
POSTGRES_HOST=db
POSTGRES_PORT=5432

# Entreprise (Mentions légales)
COMPANY_NAME="Votre Société SARL"
COMPANY_ICE="00123456789012"
COMPANY_IF="1234567"
COMPANY_RC="12345"
COMPANY_CNSS="12345678"
COMPANY_PATENTE="123456789"
COMPANY_ADDRESS="123 Avenue Mohammed V, Casablanca"
```

## 📋 Checklist de Conformité

Voir [CHECKLIST_CONFORMITE.md](./CHECKLIST_CONFORMITE.md) pour la liste complète des exigences légales à valider avant mise en production.

## 🧪 Tests

```bash
# Lancer tous les tests
pytest

# Tests de conformité légale
pytest tests/test_conformite.py -v

# Couverture de code
pytest --cov=apps --cov-report=html
```

## 📄 Licence

Propriétaire - Tous droits réservés.

## 📞 Support

Pour toute question concernant la conformité légale, consultez:
- Code Général des Impôts marocain
- Site de la DGI: www.tax.gov.ma
- Circulaires DGI sur la facturation électronique

---

**Développé conformément au CGI et aux circulaires DGI marocaines.**
