"""
Tests unitaires pour le service de facturation.

Couverture:
- Création et validation de factures
- Numérotation séquentielle
- Calculs financiers
- Gestion des avoirs
- Conformité légale
"""
import pytest
from datetime import date, datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.invoice_models import Company, Customer, Invoice, DocumentType, DocumentStatus
from app.models.schemas import InvoiceCreate, InvoiceLineCreate
from app.services.invoice_service import InvoiceService, InvoiceNumberGenerator, InvoiceCalculator
from app.services.exceptions import ValidationError, ImmutableInvoiceError


# ==================== FIXTURES ====================

@pytest.fixture
def test_db():
    """Crée une base de données en mémoire pour les tests."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def test_company(test_db):
    """Crée une entreprise de test."""
    company = Company(
        name="Test Société SARL",
        address="123 Avenue Test, Casablanca",
        ice="123456789012345",
        rc="12345",
        if_number="1234567",
        patente="12345678",
        phone="+212 5 22 00 00 00",
        email="test@societe.ma"
    )
    test_db.add(company)
    test_db.commit()
    test_db.refresh(company)
    return company


@pytest.fixture
def test_customer(test_db):
    """Crée un client de test."""
    customer = Customer(
        name="Client Test SARL",
        address="456 Bd Test, Rabat",
        ice="987654321098765",
        is_individual=False
    )
    test_db.add(customer)
    test_db.commit()
    test_db.refresh(customer)
    return customer


@pytest.fixture
def invoice_service(test_db):
    """Crée un service de facturation."""
    return InvoiceService(test_db)


# ==================== TESTS: COMPANY & CUSTOMER ====================

def test_create_company(test_db, test_company):
    """Teste la création d'une entreprise."""
    assert test_company.name == "Test Société SARL"
    assert test_company.ice == "123456789012345"
    assert test_company.id is not None


def test_create_customer(test_db, test_customer):
    """Teste la création d'un client."""
    assert test_customer.name == "Client Test SARL"
    assert test_customer.ice == "987654321098765"
    assert test_customer.id is not None


# ==================== TESTS: INVOICE CREATION ====================

def test_create_invoice(invoice_service, test_company, test_customer):
    """Teste la création d'une facture en brouillon."""
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(),
        due_date=date.today().replace(day=min(28, date.today().day + 30)),  # +30 jours
        lines=[
            InvoiceLineCreate(
                description="Prestation de service",
                quantity=1,
                unit_price_ht=10000.0,
                vat_rate=20.0
            )
        ]
    )
    
    invoice = invoice_service.create_invoice(invoice_data, user="test")
    
    assert invoice.id is not None
    assert invoice.status == DocumentStatus.DRAFT
    assert invoice.document_type == DocumentType.INVOICE
    assert invoice.total_ht == 10000.0
    assert invoice.total_vat == 2000.0
    assert invoice.total_ttc == 12000.0
    assert invoice.invoice_number.startswith("DRAFT-")


def test_create_invoice_multiple_lines(invoice_service, test_company, test_customer):
    """Teste la création d'une facture avec plusieurs lignes et taux TVA."""
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(), due_date=date.today().replace(day=min(28, date.today().day + 30)),
        lines=[
            InvoiceLineCreate(
                description="Produit taux normal",
                quantity=2,
                unit_price_ht=5000.0,
                vat_rate=20.0
            ),
            InvoiceLineCreate(
                description="Produit taux réduit",
                quantity=1,
                unit_price_ht=3000.0,
                vat_rate=10.0
            ),
            InvoiceLineCreate(
                description="Produit exempté",
                quantity=1,
                unit_price_ht=1000.0,
                vat_rate=0.0
            )
        ]
    )
    
    invoice = invoice_service.create_invoice(invoice_data, user="test")
    
    # Vérifier les totaux
    assert invoice.total_ht == 14000.0  # 10000 + 3000 + 1000
    assert invoice.total_vat == 2300.0  # 2000 + 300 + 0
    assert invoice.total_ttc == 16300.0


def test_create_invoice_with_discount(invoice_service, test_company, test_customer):
    """Teste la création d'une facture avec remise."""
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(), due_date=date.today().replace(day=min(28, date.today().day + 30)),
        lines=[
            InvoiceLineCreate(
                description="Produit avec remise",
                quantity=1,
                unit_price_ht=10000.0,
                discount_percent=10.0,
                vat_rate=20.0
            )
        ]
    )
    
    invoice = invoice_service.create_invoice(invoice_data, user="test")
    
    assert invoice.total_ht == 9000.0  # 10000 - 10%
    assert invoice.total_vat == 1800.0  # 9000 * 20%
    assert invoice.total_ttc == 10800.0


# ==================== TESTS: INVOICE VALIDATION ====================

def test_validate_invoice(invoice_service, test_company, test_customer):
    """Teste la validation d'une facture."""
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(), due_date=date.today().replace(day=min(28, date.today().day + 30)),
        lines=[
            InvoiceLineCreate(
                description="Prestation",
                quantity=1,
                unit_price_ht=5000.0,
                vat_rate=20.0
            )
        ]
    )
    
    invoice = invoice_service.create_invoice(invoice_data, user="test")
    validated = invoice_service.validate_invoice(invoice.id, user="test")
    
    assert validated.status == DocumentStatus.VALIDATED
    assert validated.invoice_number.startswith("FAC-")
    assert validated.validated_at is not None


def test_validate_invoice_immutable(invoice_service, test_company, test_customer):
    """Teste qu'une facture validée ne peut être modifiée."""
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(), due_date=date.today().replace(day=min(28, date.today().day + 30)),
        lines=[
            InvoiceLineCreate(
                description="Prestation",
                quantity=1,
                unit_price_ht=5000.0,
                vat_rate=20.0
            )
        ]
    )
    
    invoice = invoice_service.create_invoice(invoice_data, user="test")
    invoice_service.validate_invoice(invoice.id, user="test")
    
    # Tenter de valider à nouveau devrait échouer
    with pytest.raises(ImmutableInvoiceError):
        invoice_service.validate_invoice(invoice.id, user="test")


def test_invoice_sequence_unique(invoice_service, test_company, test_customer):
    """Teste que la numérotation est séquentielle et unique."""
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(), due_date=date.today().replace(day=min(28, date.today().day + 30)),
        lines=[
            InvoiceLineCreate(
                description="Prestation",
                quantity=1,
                unit_price_ht=1000.0,
                vat_rate=20.0
            )
        ]
    )
    
    # Créer et valider deux factures
    invoice1 = invoice_service.create_invoice(invoice_data, user="test")
    invoice_service.validate_invoice(invoice1.id, user="test")
    
    invoice2 = invoice_service.create_invoice(invoice_data, user="test")
    invoice_service.validate_invoice(invoice2.id, user="test")
    
    # Vérifier la séquence
    assert invoice1.invoice_number == "FAC-2026-0001"
    assert invoice2.invoice_number == "FAC-2026-0002"


# ==================== TESTS: CREDIT NOTES ====================

def test_create_credit_note(invoice_service, test_company, test_customer):
    """Teste la création d'un avoir."""
    # Créer et valider une facture
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(), due_date=date.today().replace(day=min(28, date.today().day + 30)),
        lines=[
            InvoiceLineCreate(
                description="Produit",
                quantity=1,
                unit_price_ht=5000.0,
                vat_rate=20.0
            )
        ]
    )
    
    invoice = invoice_service.create_invoice(invoice_data, user="test")
    invoice_service.validate_invoice(invoice.id, user="test")
    
    # Créer un avoir
    credit_note = invoice_service.create_credit_note(
        invoice.id,
        reason="Retour marchandises",
        user="test"
    )
    
    # Valider l'avoir pour obtenir la numérotation définitive
    credit_note = invoice_service.validate_invoice(credit_note.id, user="test")
    
    assert credit_note.document_type == DocumentType.CREDIT_NOTE
    assert credit_note.original_invoice_id == invoice.id
    assert credit_note.invoice_number.startswith("AVO-")
    assert credit_note.total_ht == -5000.0  # Négatif pour l'avoir
    assert credit_note.total_vat == -1000.0
    assert credit_note.total_ttc == -6000.0


def test_credit_note_requires_validated_invoice(invoice_service, test_company, test_customer):
    """Teste qu'un avoir nécessite une facture validée."""
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(), due_date=date.today().replace(day=min(28, date.today().day + 30)),
        lines=[
            InvoiceLineCreate(
                description="Produit",
                quantity=1,
                unit_price_ht=5000.0,
                vat_rate=20.0
            )
        ]
    )
    
    invoice = invoice_service.create_invoice(invoice_data, user="test")
    
    # Tenter de créer un avoir sur une facture non validée
    with pytest.raises(ValidationError):
        invoice_service.create_credit_note(invoice.id, reason="Test", user="test")


# ==================== TESTS: CALCULATOR ====================

def test_calculate_line_totals():
    """Teste le calcul des totaux d'une ligne."""
    line_data = InvoiceLineCreate(
        description="Test",
        quantity=2,
        unit_price_ht=1000.0,
        discount_percent=10.0,
        vat_rate=20.0
    )
    
    total_ht, total_vat, total_ttc = InvoiceCalculator.calculate_line_totals(line_data)
    
    assert total_ht == 1800.0  # 2000 - 10%
    assert total_vat == 360.0  # 1800 * 20%
    assert total_ttc == 2160.0


def test_calculate_rounding():
    """Teste l'arrondi à 2 décimales."""
    line_data = InvoiceLineCreate(
        description="Test",
        quantity=3,
        unit_price_ht=333.33,
        vat_rate=20.0
    )
    
    total_ht, total_vat, total_ttc = InvoiceCalculator.calculate_line_totals(line_data)
    
    assert total_ht == 999.99
    assert total_vat == 200.0  # Arrondi
    assert total_ttc == 1199.99


# ==================== TESTS: AUDIT LOG ====================

def test_audit_log_created(invoice_service, test_company, test_customer):
    """Teste que le journal d'audit est créé."""
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(), due_date=date.today().replace(day=min(28, date.today().day + 30)),
        lines=[
            InvoiceLineCreate(
                description="Prestation",
                quantity=1,
                unit_price_ht=1000.0,
                vat_rate=20.0
            )
        ]
    )
    
    invoice = invoice_service.create_invoice(invoice_data, user="test")
    
    assert len(invoice.audit_logs) >= 1
    assert invoice.audit_logs[0].action == "CREATE"


def test_audit_log_on_validation(invoice_service, test_company, test_customer):
    """Teste que la validation est enregistrée dans l'audit."""
    invoice_data = InvoiceCreate(
        company_id=test_company.id,
        customer_id=test_customer.id,
        issue_date=date.today(), due_date=date.today().replace(day=min(28, date.today().day + 30)),
        lines=[
            InvoiceLineCreate(
                description="Prestation",
                quantity=1,
                unit_price_ht=1000.0,
                vat_rate=20.0
            )
        ]
    )
    
    invoice = invoice_service.create_invoice(invoice_data, user="test")
    invoice_service.validate_invoice(invoice.id, user="test")
    
    # Recharger pour avoir les logs à jour
    test_db_session = invoice_service.db
    test_db_session.refresh(invoice)
    
    actions = [log.action for log in invoice.audit_logs]
    assert "CREATE" in actions
    assert "VALIDATE" in actions


# ==================== TESTS: VAT RATES ====================

def test_invalid_vat_rate():
    """Teste qu'un taux TVA invalide est rejeté."""
    with pytest.raises(ValueError):
        InvoiceLineCreate(
            description="Test",
            quantity=1,
            unit_price_ht=1000.0,
            vat_rate=15.0  # Taux non autorisé au Maroc
        )


def test_allowed_vat_rates():
    """Teste les taux TVA autorisés au Maroc."""
    allowed_rates = [0.0, 7.0, 10.0, 14.0, 20.0]
    
    for rate in allowed_rates:
        line = InvoiceLineCreate(
            description="Test",
            quantity=1,
            unit_price_ht=1000.0,
            vat_rate=rate
        )
        assert line.vat_rate == rate
