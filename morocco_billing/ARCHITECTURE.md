# Architecture Technique - Système de Facturation Conforme Maroc

```mermaid
graph TB
    subgraph "Couche Présentation"
        A[Navigateur Web] --> B[Django Templates + HTMX]
        B --> C[Tailwind CSS]
    end
    
    subgraph "Couche Application Django"
        D[Views/Controllers] --> E[Forms & Validators]
        D --> F[Permissions & RBAC]
        D --> G[Audit Middleware]
    end
    
    subgraph "Couche Métier"
        H[Services Facturation] --> I[Générateur PDF]
        J[Services Stock] --> K[Gestion Mouvements]
        L[Services Comptabilité] --> M[Calcul TVA CGI]
    end
    
    subgraph "Couche Données"
        N[Django ORM] --> O[PostgreSQL Production]
        N --> P[SQLite Développement]
    end
    
    subgraph "Services Externes"
        Q[WeasyPrint PDF] 
        R[Logging Structuré]
        S[Backup Automatique]
    end
    
    B --> D
    D --> H
    D --> J
    D --> L
    E --> N
    F --> N
    G --> R
    I --> Q
    K --> N
    M --> N
    O --> S
```

## Flux de Facturation Conforme

```mermaid
sequenceDiagram
    participant U as Utilisateur
    participant V as View Django
    participant S as Service Facturation
    participant DB as Base de Données
    participant PDF as Générateur PDF
    participant A as Audit Log

    U->>V: Créer Devis
    V->>S: Validation métier
    S->>DB: Sauvegarde Devis
    S-->>A: Log création
    
    U->>V: Convertir en Facture
    V->>S: Vérifier séquence
    S->>DB: Transaction atomique
    Note over S,DB: Numérotation immuable<br/>Sans trou de séquence
    S->>M: Calcul TVA (20%/10%/7%/0%)
    M-->>S: Totaux conformes CGI
    S->>PDF: Générer PDF verrouillé
    PDF-->>S: PDF signé
    S-->>A: Log complet (qui,quoi,quand,IP)
    S-->>U: Facture PDF
```

## Structure des Rôles (RBAC)

```mermaid
graph LR
    A[Administrateur] -->|Tous droits| B(Système)
    C[Gestionnaire Stock] -->|Produits, Mouvements| D(Inventory)
    E[Comptable] -->|Factures, Paiements, Rapports| F(Finance)
    G[Vendeur] -->|Devis, Factures clients| H(Sales)
    
    style A fill:#ff6b6b
    style C fill:#4ecdc4
    style E fill:#45b7d1
    style G fill:#ffe66d
```
