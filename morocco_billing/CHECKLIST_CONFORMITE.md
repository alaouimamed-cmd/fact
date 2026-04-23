# Checklist de Conformité Légale Marocaine

## ✅ AVANT MISE EN PRODUCTION

### 1. Mentions Légales sur Factures (CGI Article 214)

- [ ] **Raison sociale complète** du vendeur
- [ ] **Adresse complète** (siège social)
- [ ] **ICE** (Identifiant Commun de l'Entreprise) - 12 chiffres
- [ ] **IF** (Identifiant Fiscal)
- [ ] **RC** (Registre de Commerce)
- [ ] **CNSS** (Caisse Nationale de Sécurité Sociale)
- [ ] **Patente** (Taxe professionnelle)
- [ ] **Numéro de facture** séquentiel immuable
- [ ] **Date de facture** obligatoire
- [ ] **Date de livraison/prestation** si différente
- [ ] **Nom et adresse du client**
- [ ] **ICE du client** (pour sociétés marocaines)
- [ ] **Détail des produits/services** avec désignation claire
- [ ] **Quantités et prix unitaires HT**
- [ ] **Taux de TVA par ligne** (20%, 10%, 7%, 0%)
- [ ] **Total HT, TVA par taux, TTC**
- [ ] **Conditions de paiement**
- [ ] **Date d'échéance**
- [ ] **Mention légale CGI** en bas de page

### 2. Numérotation Séquentielle (Sans Trou)

- [ ] Séquence automatique par type (FA, DV, AV, BC)
- [ ] Incrément atomique (transaction DB)
- [ ] Impossibilité de supprimer une facture validée
- [ ] Journalisation de chaque numéro généré
- [ ] Verrouillage fin d'exercice

### 3. Calcul TVA Conforme

- [ ] Taux légaux uniquement: 20%, 10%, 7%, 0%
- [ ] Arrondi commercial (ROUND_HALF_UP) à 2 décimales
- [ ] Détail TVA par taux sur facture
- [ ] Cohérence HT + TVA = TTC vérifiée

### 4. Archivage Légal (≥ 10 ans)

- [ ] Logs d'audit JSON structurés
- [ ] Conservation des factures PDF
- [ ] Backup automatique quotidien
- [ ] Traçabilité complète (qui, quoi, quand, IP)

### 5. Sécurité et RBAC

- [ ] Authentification sécurisée
- [ ] Rôles définis (Admin, Stock, Comptable, Vendeur)
- [ ] Permissions granulaires
- [ ] Session timeout configuré
- [ ] HTTPS en production

### 6. Validation des Données

- [ ] Format ICE (12 chiffres)
- [ ] Format IF (6-8 chiffres)
- [ ] Format CNSS (8 chiffres)
- [ ] Montants positifs uniquement
- [ ] Précision 2 décimales (MAD)

---

## 📋 RÉFÉRENCES LÉGALES

### Code Général des Impôts (CGI)
- **Article 214**: Obligations de facturation
- **Articles 91-102**: Régime de la TVA
- **Article 158**: Conservation des documents

### Lois Spécifiques
- **Loi n° 30-85**: Relative à la TVA
- **Loi n° 69-00**: Contrôle fiscal
- **Circulaire DGI n° 717**: Facturation électronique

### Sanctions en Cas de Non-Conformité
- Amende de 5% du montant HT (min 500 MAD) par facture irrégulière
- Pénalités de retard: 10% + 0.5% par mois
- Majoration pour absence de facturation: 25%

---

## 🔒 CONTRAINTES TECHNIQUES IMPOSÉES

```python
# Interdit: Suppression de facture validée
def delete_invoice(invoice):
    if invoice.status != 'draft':
        raise PermissionError("Interdit par CGI Article 214")

# Obligatoire: Numérotation sans trou
@transaction.atomic
def create_invoice():
    sequence = InvoiceSequence.get_next_number('FA')
    # ... création facture

# Obligatoire: Audit trail
logger.info(json.dumps({
    'user': request.user.username,
    'action': 'CREATE_INVOICE',
    'invoice_id': invoice.id,
    'timestamp': datetime.now().isoformat(),
    'ip': get_client_ip(request)
}))
```

---

## ✅ TESTS DE CONFORMITÉ À EXÉCUTER

```bash
# Tests unitaires
pytest tests/test_conformite.py -v

# Vérifier numérotation sans trou
pytest tests/test_sequence.py::test_no_gap_in_sequence

# Vérifier calculs TVA
pytest tests/test_tva.py::test_legal_rates_only

# Vérifier audit logging
pytest tests/test_audit.py::test_all_actions_logged
```

---

*Dernière mise à jour: $(date)*
*Validé par: Responsable Conformité*
