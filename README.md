# Application de Facturation Maroc - Conformité DGI/CNDP

Application de facturation complète respectant strictement la législation marocaine:
- Code Général des Impôts (champs obligatoires, taux TVA)
- Code de Commerce (archivage 10 ans, traçabilité)
- Loi CNDP 09-08 (protection des données personnelles)

## 📋 Fonctionnalités

- ✅ Création et validation de factures conformes
- ✅ Numérotation séquentielle immuable (FAC-YYYY-NNNN)
- ✅ Gestion des avoirs avec référence obligatoire
- ✅ Calculs financiers arrondis à 2 décimales
- ✅ Taux TVA marocains: 0%, 7%, 10%, 14%, 20%
- ✅ Journal d'audit complet
- ✅ Archivage sécurisé (soft delete)
- ✅ Export PDF et JSON/XML (prêt e-facturation)
- ✅ API REST FastAPI
- ✅ Tests unitaires pytest

## 🏗️ Architecture

```
/workspace
├── app/
│   ├── core/           # Configuration, DB
│   ├── models/         # SQLAlchemy + Pydantic
│   ├── services/       # Logique métier
│   ├── routers/        # API endpoints
│   └── utils/          # Helpers (PDF, exports)
├── tests/              # Tests unitaires
├── migrations/         # Alembic
├── data/               # Base de données SQLite
├── requirements.txt
├── Dockerfile
└── README.md
```

## 🚀 Installation

### Prérequis
- Python 3.10+
- pip

### Étapes

```bash
# 1. Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou: venv\Scripts\activate  # Windows

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Configurer l'environnement
cp .env.example .env
# Éditer .env avec vos paramètres

# 4. Initialiser la base de données
python -m app.main --init-db

# 5. Lancer l'application
uvicorn app.main:app --reload
```

## 📖 Utilisation

### Créer une entreprise
```bash
curl -X POST http://localhost:8000/api/companies \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Ma Société SARL",
    "address": "123 Avenue Hassan II, Casablanca",
    "ice": "123456789012345",
    "rc": "12345",
    "if_number": "1234567",
    "patente": "12345678"
  }'
```

### Créer un client
```bash
curl -X POST http://localhost:8000/api/customers \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Client SARL",
    "address": "456 Bd Mohammed V, Rabat",
    "ice": "987654321098765",
    "is_individual": false
  }'
```

### Créer une facture
```bash
curl -X POST http://localhost:8000/api/invoices \
  -H "Content-Type: application/json" \
  -d '{
    "company_id": 1,
    "customer_id": 1,
    "due_date": "2026-02-01",
    "lines": [
      {
        "description": "Prestation de service",
        "quantity": 1,
        "unit_price_ht": 10000,
        "vat_rate": 20
      }
    ]
  }'
```

### Valider une facture
```bash
curl -X POST http://localhost:8000/api/invoices/1/validate
```

## 📜 Conformité Légale

### Champs obligatoires (Code Général des Impôts)
- N° facture séquentiel unique
- Date d'émission & échéance
- Vendeur: Raison sociale, Adresse, ICE, RC, IF, Patente
- Acheteur: Nom, Adresse, ICE (si assujetti)
- Détails lignes: Désignation, Quantité, PU HT, TVA
- Totaux: HT, TVA, TTC en MAD

### Archivage (Code de Commerce)
- Conservation 10 ans minimum
- Aucune suppression/modification après validation
- Journal d'audit complet

### Données personnelles (Loi 09-08 CNDP)
- Traitement sécurisé des données
- Droit d'accès et de rectification
- Mention CNDP dans les factures

## 🧪 Tests

```bash
# Lancer tous les tests
pytest tests/ -v --cov=app --cov-report=html

# Vérifier la couverture (>80%)
coverage report --fail-under=80
```

## 📦 Déploiement Docker

```bash
# Build
docker-compose build

# Lancement
docker-compose up -d

# Logs
docker-compose logs -f
```

## 🔐 Sécurité

- Validation stricte des données (Pydantic)
- Soft delete pour archivage
- Journal d'audit complet
- Pas de modification possible après validation

## 📞 Support

Pour toute question relative à la conformité fiscale, consultez:
- Direction Générale des Impôts: www.tax.gov.ma
- CNDP: www.cndp.ma

## License

MIT License - Voir LICENSE
