"""
Application principale FastAPI.

Points d'entrée API pour la gestion des factures conformes.
"""
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import engine, get_db, Base
from app.core.config import get_settings
from app.models.invoice_models import Company, Customer, Invoice, DocumentType, DocumentStatus
from app.models.schemas import (
    CompanyCreate, CompanyResponse,
    CustomerCreate, CustomerResponse,
    InvoiceCreate, InvoiceResponse, InvoiceValidate, InvoiceSummary,
    AuditLogResponse
)
from app.services.invoice_service import InvoiceService
from app.services.exceptions import BusinessError, ValidationError, ImmutableInvoiceError, InvoiceSequenceError

# Création des tables
Base.metadata.create_all(bind=engine)

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API de facturation conforme à la législation marocaine (DGI/CNDP)",
)


# ==================== COMPANIES ====================

@app.post("/api/companies", response_model=CompanyResponse, status_code=status.HTTP_201_CREATED)
def create_company(company: CompanyCreate, db: Session = Depends(get_db)):
    """Crée une nouvelle entreprise (vendeur)."""
    db_company = Company(**company.model_dump())
    db.add(db_company)
    db.commit()
    db.refresh(db_company)
    return db_company


@app.get("/api/companies", response_model=List[CompanyResponse])
def list_companies(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Liste toutes les entreprises."""
    return db.query(Company).offset(skip).limit(limit).all()


@app.get("/api/companies/{company_id}", response_model=CompanyResponse)
def get_company(company_id: int, db: Session = Depends(get_db)):
    """Récupère une entreprise par son ID."""
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Entreprise non trouvée")
    return company


# ==================== CUSTOMERS ====================

@app.post("/api/customers", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(customer: CustomerCreate, db: Session = Depends(get_db)):
    """Crée un nouveau client (acheteur)."""
    db_customer = Customer(**customer.model_dump())
    db.add(db_customer)
    db.commit()
    db.refresh(db_customer)
    return db_customer


@app.get("/api/customers", response_model=List[CustomerResponse])
def list_customers(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Liste tous les clients."""
    return db.query(Customer).offset(skip).limit(limit).all()


@app.get("/api/customers/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    """Récupère un client par son ID."""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Client non trouvé")
    return customer


# ==================== INVOICES ====================

@app.post("/api/invoices", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
def create_invoice(invoice: InvoiceCreate, db: Session = Depends(get_db)):
    """
    Crée une nouvelle facture en mode brouillon.
    
    La numérotation définitive sera attribuée lors de la validation.
    """
    service = InvoiceService(db)
    try:
        db_invoice = service.create_invoice(invoice, user="api")
        return db_invoice
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/invoices", response_model=List[InvoiceSummary])
def list_invoices(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[DocumentStatus] = None,
    doc_type: Optional[DocumentType] = None,
    db: Session = Depends(get_db)
):
    """Liste les factures avec filtres optionnels."""
    service = InvoiceService(db)
    invoices = service.get_invoices(
        skip=skip,
        limit=limit,
        status=status_filter,
        doc_type=doc_type
    )
    
    # Convertir en résumé
    results = []
    for inv in invoices:
        results.append(InvoiceSummary(
            id=inv.id,
            invoice_number=inv.invoice_number,
            document_type=inv.document_type,
            status=inv.status,
            customer_name=inv.customer.name,
            total_ttc=inv.total_ttc,
            issue_date=inv.issue_date,
            due_date=inv.due_date,
            created_at=inv.created_at,
        ))
    return results


@app.get("/api/invoices/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """Récupère une facture détaillée par son ID."""
    service = InvoiceService(db)
    invoice = service.get_invoice(invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture non trouvée")
    return invoice


@app.post("/api/invoices/{invoice_id}/validate", response_model=InvoiceResponse)
def validate_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """
    Valide une facture (numérotation définitive, immuable).
    
    Après validation, la facture ne peut plus être modifiée.
    """
    service = InvoiceService(db)
    try:
        db_invoice = service.validate_invoice(invoice_id, user="api")
        return db_invoice
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ImmutableInvoiceError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except InvoiceSequenceError as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/invoices/{invoice_id}/cancel", response_model=InvoiceResponse)
def cancel_invoice(invoice_id: int, db: Session = Depends(get_db)):
    """
    Annule une facture (soft delete).
    
    La facture reste dans l'historique pour conformité légale.
    """
    service = InvoiceService(db)
    try:
        db_invoice = service.cancel_invoice(invoice_id, user="api")
        return db_invoice
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/invoices/{invoice_id}/credit-note", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
def create_credit_note(
    invoice_id: int,
    reason: str = "Retour marchandises",
    db: Session = Depends(get_db)
):
    """
    Crée un avoir (note de crédit) pour une facture existante.
    
    L'avoir référence obligatoirement la facture originale.
    """
    service = InvoiceService(db)
    try:
        credit_note = service.create_credit_note(invoice_id, reason, user="api")
        return credit_note
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/invoices/{invoice_id}/audit", response_model=List[AuditLogResponse])
def get_invoice_audit(invoice_id: int, db: Session = Depends(get_db)):
    """Récupère le journal d'audit d'une facture."""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture non trouvée")
    return invoice.audit_logs


# ==================== HEALTH CHECK ====================

@app.get("/health")
def health_check():
    """Vérifie que l'application fonctionne correctement."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


@app.get("/")
def root():
    """Point d'entrée principal avec documentation."""
    return {
        "message": "API de Facturation Maroc - Conformité DGI/CNDP",
        "docs": "/docs",
        "health": "/health"
    }
