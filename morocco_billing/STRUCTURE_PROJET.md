morocco_billing/
├── manage.py                          # Point d'entrée Django
├── requirements.txt                   # Dépendances Python
├── requirements-dev.txt              # Dépendances développement
├── Dockerfile                        # Containerisation
├── docker-compose.yml               # Orchestration dev/prod
├── .env.example                     # Variables d'environnement
├── .gitignore
├── README.md                        # Documentation projet
├── ARCHITECTURE.md                  # Ce document
├── CHECKLIST_CONFORMITE.md          # Checklist légale Maroc
│
├── morocco_billing/                 # Package principal Django
│   ├── __init__.py
│   ├── asgi.py                      # ASGI config
│   ├── wsgi.py                      # WSGI config (Gunicorn)
│   └── config/
│       ├── __init__.py
│       ├── settings/
│       │   ├── __init__.py
│       │   ├── base.py             # Configuration commune
│       │   ├── development.py      # Settings dev (SQLite, DEBUG=True)
│       │   ├── production.py       # Settings prod (PostgreSQL, sécurité)
│       │   └── testing.py          # Settings tests
│       └── urls/
│           ├── __init__.py
│           └── main.py             # URL routing principal
│
├── apps/                            # Applications métier modulaires
│   ├── __init__.py
│   │
│   ├── core/                       # Application centrale (modèles abstraits)
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── base.py            # Modèles abstraits (TimeStampedModel)
│   │   │   └── mixins.py          # Mixins réutilisables
│   │   ├── middleware/
│   │   │   ├── __init__.py
│   │   │   └── audit.py           # Middleware journalisation audit
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── validators.py      # Validateurs CGI/DGI
│   │       └── formatters.py      # Formatage MAD, dates
│   │
│   ├── users/                      # Gestion utilisateurs & RBAC
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── models.py              # Custom User + Profiles
│   │   ├── admin.py
│   │   ├── forms.py
│   │   ├── views.py
│   │   ├── permissions.py         # Permissions customisées
│   │   └── tests/
│   │       ├── __init__.py
│   │       └── test_models.py
│   │
│   ├── stock/                      # Gestion des stocks
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── product.py         # Produit, Catégorie, Fournisseur
│   │   │   ├── movement.py        # Mouvements de stock
│   │   │   └── warehouse.py       # Entrepôts/Magasins
│   │   ├── admin.py
│   │   ├── forms.py
│   │   ├── views.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── inventory.py       # Logique métier stock
│   │   │   └── alerts.py          # Alertes seuil critique
│   │   └── tests/
│   │
│   ├── invoicing/                  # Facturation & Devis (COEUR MÉTIER)
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── client.py          # Clients (ICE, IF, RC, CNSS)
│   │   │   ├── invoice.py         # Factures, Avoirs
│   │   │   ├── quote.py           # Devis, Bons de commande
│   │   │   └── sequence.py        # Séquences immuables
│   │   ├── admin.py
│   │   ├── forms.py
│   │   ├── views.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── invoice_generator.py  # Génération factures
│   │   │   ├── tva_calculator.py     # Calcul TVA conforme CGI
│   │   │   └── pdf_generator.py      # PDF WeasyPrint
│   │   ├── templates/
│   │   │   └── invoices/
│   │   │       └── pdf_template.html  # Template PDF facture
│   │   └── tests/
│   │
│   ├── accounting/                 # Comptabilité & Paiements
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── payment.py         # Paiements, Échéances
│   │   │   └── journal.py         # Journal comptable
│   │   ├── admin.py
│   │   ├── forms.py
│   │   ├── views.py
│   │   └── services/
│   │       ├── __init__.py
│   │       └── reconciliation.py
│   │
│   └── dashboard/                  # Tableau de bord décisionnel
│       ├── __init__.py
│       ├── apps.py
│       ├── views.py
│       ├── urls.py
│       └── templates/
│           └── dashboard/
│               └── index.html
│
├── templates/                       # Templates globaux
│   ├── base/
│   │   ├── base.html              # Template de base
│   │   ├── navbar.html
│   │   └── sidebar.html
│   ├── registration/
│   │   ├── login.html
│   │   └── password_change.html
│   └── includes/
│       ├── messages.html
│       └── pagination.html
│
├── static/
│   ├── css/
│   │   └── tailwind.css           # Tailwind compilé
│   ├── js/
│   │   └── htmx-config.js
│   └── images/
│
├── locale/                          # Internationalisation FR/AR
│   ├── fr/
│   │   └── LC_MESSAGES/
│   │       └── django.po
│   └── ar/
│       └── LC_MESSAGES/
│           └── django.po
│
├── logs/                            # Logs applicatifs
│   ├── app.log
│   ├── audit.log
│   └── errors.log
│
├── scripts/                         # Scripts utilitaires
│   ├── backup_db.sh               # Sauvegarde PostgreSQL
│   ├── restore_db.sh
│   └── seed_data.py               # Données de démo
│
└── tests/                           # Tests integration
    ├── __init__.py
    ├── conftest.py                # Fixtures pytest
    ├── test_facturation.py
    ├── test_conformite.py
    └── test_stock.py

```

## Justification du Choix Django

**Pourquoi Django 5+ plutôt que FastAPI ?**

1. **Admin Interface native** : Gain de temps considérable pour la gestion CRUD
2. **Système d'authentification mature** : Sessions sécurisées, gestion des groupes/permissions
3. **ORM puissant** : Requêtes complexes simplifiées, migrations automatiques
4. **Écosystème complet** : Forms, validation, templates, i18n intégrés
5. **Conformité légale** : Transactions atomiques, audit trail facilité
6. **Rapidité de développement** : "Batteries included" parfait pour applications métier

**FastAPI serait préféré si :** Architecture microservices pure, API-first sans UI, besoins temps réel WebSocket.
