"""
Schémas Pydantic pour la validation et sérialisation des données.

Conforme aux exigences:
- Pydantic v2 avec validation stricte
- Contraintes métier marocaines (ICE, formats, etc.)
"""
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from typing import Optional, List
from datetime import date, datetime
from enum import Enum


class DocumentType(str, Enum):
    """Type de document commercial."""
    INVOICE = "FACTURE"
    CREDIT_NOTE = "AVOIR"


class DocumentStatus(str, Enum):
    """Statut du document."""
    DRAFT = "BROUILLON"
    VALIDATED = "VALIDE"
    CANCELLED = "ANNULE"


# ==================== COMPANY ====================

class CompanyBase(BaseModel):
    """Schéma de base pour une entreprise."""
    name: str = Field(..., min_length=1, max_length=255, description="Raison sociale")
    address: str = Field(..., min_length=1, description="Adresse complète")
    ice: str = Field(..., pattern=r"^\d{15}$", description="ICE (15 chiffres)")
    rc: str = Field(..., min_length=1, description="Registre de Commerce")
    if_number: str = Field(..., min_length=1, description="Identifiant Fiscal")
    patente: str = Field(..., min_length=1, description="Numéro de patente")
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    bank_details: Optional[str] = Field(None, description="Coordonnées bancaires (RIB/IBAN)")

    @field_validator('ice')
    @classmethod
    def validate_ice(cls, v: str) -> str:
        """Valide le format de l'ICE (15 chiffres)."""
        if not v.isdigit():
            raise ValueError("L'ICE doit contenir exactement 15 chiffres")
        return v


class CompanyCreate(CompanyBase):
    """Schéma pour créer une entreprise."""
    pass


class CompanyResponse(CompanyBase):
    """Schéma de réponse pour une entreprise."""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== CUSTOMER ====================

class CustomerBase(BaseModel):
    """Schéma de base pour un client."""
    name: str = Field(..., min_length=1, max_length=255, description="Nom ou raison sociale")
    address: str = Field(..., min_length=1, description="Adresse complète")
    ice: Optional[str] = Field(None, pattern=r"^\d{15}$", description="ICE si assujetti TVA")
    rc: Optional[str] = Field(None, description="RC si entreprise")
    if_number: Optional[str] = Field(None, description="IF si entreprise")
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    is_individual: bool = Field(default=False, description="Particulier vs Entreprise")

    @field_validator('ice')
    @classmethod
    def validate_ice_optional(cls, v: Optional[str]) -> Optional[str]:
        """Valide le format de l'ICE si fourni."""
        if v is not None and (not v.isdigit() or len(v) != 15):
            raise ValueError("L'ICE doit contenir exactement 15 chiffres")
        return v


class CustomerCreate(CustomerBase):
    """Schéma pour créer un client."""
    pass


class CustomerResponse(CustomerBase):
    """Schéma de réponse pour un client."""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== INVOICE LINE ====================

class InvoiceLineBase(BaseModel):
    """Schéma de base pour une ligne de facture."""
    description: str = Field(..., min_length=1, description="Désignation du produit/service")
    quantity: float = Field(..., gt=-999999, le=999999, description="Quantité (négatif pour avoir)")
    unit_price_ht: float = Field(..., ge=-999999999, le=999999999, description="Prix unitaire HT en MAD (négatif pour avoir)")
    discount_percent: float = Field(default=0.0, ge=-100, le=100, description="Remise en %")
    vat_rate: float = Field(default=20.0, ge=0, le=100, description="Taux TVA en %")

    @field_validator('vat_rate')
    @classmethod
    def validate_vat_rate(cls, v: float) -> float:
        """Valide que le taux TVA est conforme aux taux marocains."""
        allowed_rates = [0.0, 7.0, 10.0, 14.0, 20.0]
        if v not in allowed_rates:
            raise ValueError(f"Taux TVA non autorisé. Taux autorisés: {allowed_rates}%")
        return v


class InvoiceLineCreate(InvoiceLineBase):
    """Schéma pour créer une ligne de facture."""
    pass


class InvoiceLineResponse(InvoiceLineBase):
    """Schéma de réponse pour une ligne de facture."""
    id: int
    invoice_id: int
    total_ht: float
    total_vat: float
    total_ttc: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================== INVOICE ====================

class InvoiceLineCalculate(BaseModel):
    """Schéma intermédiaire pour calculer les totaux d'une ligne."""
    description: str
    quantity: float
    unit_price_ht: float
    discount_percent: float = 0.0
    vat_rate: float = 20.0

    @property
    def total_ht(self) -> float:
        """Calcule le total HT de la ligne."""
        base = self.quantity * self.unit_price_ht
        discount = base * (self.discount_percent / 100)
        return round(base - discount, 2)

    @property
    def total_vat(self) -> float:
        """Calcule le montant TVA de la ligne."""
        return round(self.total_ht * (self.vat_rate / 100), 2)

    @property
    def total_ttc(self) -> float:
        """Calcule le total TTC de la ligne."""
        return round(self.total_ht + self.total_vat, 2)


class InvoiceBase(BaseModel):
    """Schéma de base pour une facture."""
    document_type: DocumentType = Field(default=DocumentType.INVOICE)
    issue_date: date = Field(default_factory=date.today, description="Date d'émission")
    due_date: date = Field(..., description="Date d'échéance")
    payment_terms: Optional[str] = Field(None, description="Conditions de paiement")
    payment_mode: Optional[str] = Field(None, description="Mode de paiement")
    notes: Optional[str] = Field(None, description="Notes additionnelles")

    @model_validator(mode='after')
    def check_dates(self) -> 'InvoiceBase':
        """Vérifie que la date d'échéance est postérieure à la date d'émission."""
        if self.due_date < self.issue_date:
            raise ValueError("La date d'échéance doit être postérieure à la date d'émission")
        return self


class InvoiceCreate(InvoiceBase):
    """Schéma pour créer une facture."""
    customer_id: int
    company_id: int
    lines: List[InvoiceLineCreate] = Field(..., min_length=1, description="Lignes de facture")


class InvoiceValidate(BaseModel):
    """Schéma pour valider une facture."""
    pass


class InvoiceResponse(InvoiceBase):
    """Schéma de réponse pour une facture."""
    id: int
    invoice_number: str
    status: DocumentStatus
    company_id: int
    customer_id: int
    total_ht: float
    total_vat: float
    total_ttc: float
    validated_at: Optional[datetime] = None
    original_invoice_id: Optional[int] = None
    is_deleted: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    lines: List[InvoiceLineResponse] = []

    model_config = ConfigDict(from_attributes=True)


class InvoiceSummary(BaseModel):
    """Résumé d'une facture pour les listes."""
    id: int
    invoice_number: str
    document_type: DocumentType
    status: DocumentStatus
    customer_name: str
    total_ttc: float
    issue_date: date
    due_date: date
    created_at: datetime


# ==================== AUDIT LOG ====================

class AuditLogResponse(BaseModel):
    """Schéma de réponse pour un journal d'audit."""
    id: int
    invoice_id: int
    action: str
    timestamp: datetime
    user: Optional[str] = None
    details: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== EXPORT ====================

class InvoiceExportJSON(BaseModel):
    """Schéma pour l'export JSON (prêt e-facturation DGI)."""
    invoice_number: str
    document_type: str
    status: str
    issue_date: str
    due_date: str
    company: CompanyResponse
    customer: CustomerResponse
    lines: List[InvoiceLineResponse]
    totals: dict
    payment_terms: Optional[str]
    payment_mode: Optional[str]
    legal_mentions: List[str]
    generated_at: datetime
